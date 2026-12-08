"""Validate the Fabric ready project in fabric/ (built by src/build_fabric_pbip.py).

Reuses the checks in validate_pbip.py (JSON schemas, theme, DAX and M syntax, visual field references)
and adds: embedded data equals data/powerbi/*.csv, typed conversion of every embedded value,
Fabric Git layout rules, and a Python recomputation of the headline DAX measures from the embedded rows.
"""
import base64
import csv
import json
import os
import re
import subprocess
import sys
import zlib
from collections import defaultdict
from datetime import date
from pathlib import Path

import validate_pbip as vp

ROOT = Path(__file__).resolve().parents[1]
FAB = ROOT / "fabric"
NAME = "SapphireAI"
vp.PBI = FAB
SM, RP = FAB / f"{NAME}.SemanticModel", FAB / f"{NAME}.Report"
err = vp.err


def check_layout():
    for p in [FAB / f"{NAME}.pbip", *FAB.rglob(".pbi"), *FAB.rglob("cache.abf"), *FAB.rglob("localSettings.json"),
              SM / "definition/expressions.tmdl"]:
        if p.exists():
            err(f"should not be in the Fabric folder: {p.relative_to(FAB)}")
    for folder, typ in ((SM, "SemanticModel"), (RP, "Report")):
        plat = json.loads((folder / ".platform").read_text())
        if plat["metadata"] != {"type": typ, "displayName": "Sapphire AI"}:
            err(f"{folder.name}/.platform metadata {plat['metadata']}")
        if not re.fullmatch(r"[0-9a-f-]{36}", plat["config"]["logicalId"]):
            err(f"{folder.name}/.platform logicalId")
    ids = {json.loads((f / ".platform").read_text())["config"]["logicalId"] for f in (SM, RP)}
    old = {json.loads((ROOT / "powerbi" / f.name / ".platform").read_text())["config"]["logicalId"] for f in (SM, RP)}
    if len(ids) != 2 or ids & old:
        err("logicalIds must be unique and new")
    pbir = json.loads((RP / "definition.pbir").read_text())
    if pbir["datasetReference"] != {"byPath": {"path": f"../{NAME}.SemanticModel"}} or pbir["version"] != "4.0":
        err(f"definition.pbir {pbir}")
    if not (RP / pbir["datasetReference"]["byPath"]["path"] / "definition.pbism").resolve().exists():
        err("byPath does not resolve")
    if (RP / "report.json").exists():
        err("report.json (PBIR-Legacy) and definition/ (PBIR) both present")
    for t in (SM / "definition").rglob("*.tmdl"):
        if "DataFolder" in t.read_text() or "File.Contents" in t.read_text():
            err(f"{t.name} still refers to local files")
    print("  Layout: .platform x2 (new logicalIds), byPath ../SapphireAI.SemanticModel, no pbip/.pbi/cache/expressions")


def check_json():
    registry = vp.Registry(retrieve=vp.retrieve)
    files = [p for p in FAB.glob(f"{NAME}*/**/*.json") if "StaticResources" not in p.parts]
    files += [RP / "definition.pbir", SM / "definition.pbism", RP / ".platform", SM / ".platform"]
    ok = 0
    for f in files:
        doc = json.loads(f.read_text())
        sch = vp.fetch_schema(doc["$schema"])
        probs = list(vp.jsonschema.validators.validator_for(sch)(sch, registry=registry).iter_errors(doc))
        for p in probs[:5]:
            err(f"{f.relative_to(FAB)}: {p.message[:200]}")
        ok += not probs
    for f in FAB.rglob("*.json"):
        json.loads(f.read_text())
    print(f"  JSON schema: {ok}/{len(files)} files valid; all {len(list(FAB.rglob('*.json')))} JSON files parse")


def check_tom():
    exe = Path("/workspace/tools/tmdlcheck/bin/Release/net8.0/tmdlcheck.dll")
    dotnet = Path.home() / ".dotnet/dotnet"
    r = subprocess.run([str(dotnet), str(exe), str(SM / "definition")], capture_output=True, text=True,
                       env={**os.environ, "DOTNET_CLI_TELEMETRY_OPTOUT": "1"})
    print("  TOM TmdlSerializer:", (r.stdout or r.stderr).strip().replace("\n", " | ")[:400])
    if r.returncode:
        err("TOM could not load the TMDL")


CONVERT = {"Int64.Type": int, "type number": float, "type date": date.fromisoformat,
           "type logical": lambda v: {"true": True, "false": False}[v.lower()], "type text": str}
TMDL_OF = {"Int64.Type": "int64", "type number": "double", "type text": "string", "type date": "dateTime",
           "type logical": "boolean"}


def embedded_tables():
    """Decode every embedded partition and type it the way the M Typed step does."""
    out = {}
    for f in (SM / "definition/tables").glob("*.tmdl"):
        text = f.read_text()
        if "Binary.FromText(" not in text:
            continue
        name = re.search(r"^table (.+)$", text, re.M).group(1).strip("'")
        m = re.search(r"Binary\.FromText\(\s*(.*?),\s*BinaryEncoding\.Base64\)", text, re.S)
        b64 = "".join(re.findall(r'"([A-Za-z0-9+/=]*)"', m.group(1)))
        rows = json.loads(zlib.decompress(base64.b64decode(b64), -15).decode("utf-8"))
        tt = re.findall(r'#"([^"]+)" = _t', text)
        types = re.findall(r'\{"([^"]+)", (Int64\.Type|type \w+)\}', text)
        if tt != [c for c, _ in types]:
            err(f"{name}: type table columns differ from Typed columns")
        dtypes = dict(re.findall(r"^\tcolumn (\S+)\n\t\tdataType: (\w+)", text, re.M))
        for c, t in types:
            if dtypes.get(c) != TMDL_OF[t]:
                err(f"{name}[{c}] M type {t} vs TMDL {dtypes.get(c)}")
        typed = []
        for r in rows:
            try:
                typed.append({c: None if v is None else CONVERT[t](v) for (c, t), v in zip(types, r)})
            except Exception as e:  # noqa: BLE001
                err(f"{name}: value does not convert: {r} ({e})")
                break
        out[name] = {"rows": rows, "cols": [c for c, _ in types], "typed": typed, "b64": len(b64)}
    return out


def check_data(emb):
    for name, t in sorted(emb.items()):
        with open(ROOT / "data/powerbi" / f"{name}.csv", newline="", encoding="utf-8") as fh:
            rows = list(csv.reader(fh))
        if rows[0] != t["cols"]:
            err(f"{name}: columns differ from CSV")
        if [[None if v == "" else v for v in r] for r in rows[1:]] != t["rows"]:
            err(f"{name}: embedded rows differ from CSV")
    print(f"  Data: {len(emb)} embedded tables decoded; each equals its CSV cell for cell "
          f"({sum(len(t['rows']) for t in emb.values()):,} rows) and every value converts to its column type")


def headline(fact, prod, chan):
    pn = {r["product_key"]: r["category"] for r in prod}
    cn = {r["channel_key"]: r["channel_name"] for r in chan}
    tot = defaultdict(float)
    byp = defaultdict(lambda: defaultdict(float))
    el = defaultdict(float)
    for r in fact:
        for k in ("ad_spend", "net_revenue", "contribution_profit"):
            tot[k] += r[k]
            byp[pn[r["product_key"]]][k] += r[k]
            if cn[r["channel_key"]] == "Email" and pn[r["product_key"]] == "Eyewear Lenses":
                el[k] += r[k]
    return {"Ad Spend": tot["ad_spend"], "Net Revenue": tot["net_revenue"],
            "Contribution Profit": tot["contribution_profit"],
            "ROAS": tot["net_revenue"] / tot["ad_spend"], "ROI": tot["contribution_profit"] / tot["ad_spend"],
            "ROAS Email x Lenses": el["net_revenue"] / el["ad_spend"],
            **{f"ROI {p}": v["contribution_profit"] / v["ad_spend"] for p, v in sorted(byp.items())}}


def check_measures(emb):
    model = vp.load_model()
    ms = model["_Measures"]["measures"]
    expect = {"Ad Spend": "SUM ( fact_campaign_daily[ad_spend] )", "Net Revenue": "SUM ( fact_campaign_daily[net_revenue] )",
              "Contribution Profit": "SUM ( fact_campaign_daily[contribution_profit] )",
              "ROAS": "DIVIDE ( [Net Revenue], [Ad Spend] )", "ROI": "DIVIDE ( [Contribution Profit], [Ad Spend] )"}
    for k, v in expect.items():
        if ms.get(k) != v:
            err(f"measure [{k}] is {ms.get(k)!r}, expected {v!r}")
    got = headline(emb["fact_campaign_daily"]["typed"], emb["dim_product"]["typed"], emb["dim_channel"]["typed"])
    num = lambda r: {k: (float(v) if k not in ("product_key", "channel_key", "category", "channel_name") else
                         (int(v) if k.endswith("_key") else v)) for k, v in r.items()}
    rd = lambda n: [num(r) for r in csv.DictReader(open(ROOT / "data/powerbi" / f"{n}.csv", encoding="utf-8"))]
    ref = headline(rd("fact_campaign_daily"), [{"product_key": int(r["product_key"]), "category": r["category"]}
                   for r in csv.DictReader(open(ROOT / "data/powerbi/dim_product.csv"))],
                   [{"channel_key": int(r["channel_key"]), "channel_name": r["channel_name"]}
                    for r in csv.DictReader(open(ROOT / "data/powerbi/dim_channel.csv"))])
    targets = {"Ad Spend": (1540988.33, 0.005), "Net Revenue": (5010113.40, 0.005), "ROAS": (3.25, 0.005),
               "ROI": (0.8667, 0.00005), "ROAS Email x Lenses": (12.83, 0.005), "ROI Eyewear Lenses": (1.75, 0.005),
               "ROI Jewelry": (0.53, 0.005), "ROI Coffee": (0.23, 0.005)}
    print("  Headline measures recomputed in Python from the embedded rows (CSV result in brackets):")
    for k, v in got.items():
        print(f"    {k:22s} {v:>16,.4f}   [{ref[k]:,.4f}]")
        if abs(v - ref[k]) > 1e-6 * max(1, abs(v)):
            err(f"{k}: embedded {v} vs CSV {ref[k]}")
        if k in targets and abs(v - targets[k][0]) > targets[k][1]:
            err(f"{k}: {v} does not match expected {targets[k][0]}")
    return got


if __name__ == "__main__":
    print("Validating", FAB)
    check_layout()
    check_json()
    vp.check_theme()
    check_tom()
    model = vp.load_model()
    vp.check_dax_and_m(model)
    vp.check_report(model)
    emb = embedded_tables()
    check_data(emb)
    check_measures(emb)
    print(f"\n{len(vp.errors)} errors" + (f"; notes: {vp.notes}" if vp.notes else ""))
    sys.exit(1 if vp.errors else 0)
