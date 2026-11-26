"""Validate the generated Power BI Project without Power BI Desktop.

Checks
1. JSON files against Microsoft's published JSON schemas ($schema URLs; local clone of
   github.com/microsoft/json-schemas used when available, otherwise downloaded).
2. TMDL with Microsoft's own TmdlSerializer (TOM, NuGet Microsoft.AnalysisServices) when the
   tools/tmdlcheck helper and dotnet are available.
3. DAX measure syntax (pbi_parsers) and every Table[Column] / [Measure] reference.
4. Power Query M syntax for every partition (pbi_parsers).
5. Every field used by report visuals and filters exists in the model with the right kind.
6. Relative paths: .pbip -> report, definition.pbir -> semantic model, theme resources, page names.
"""
import json
import os
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

import jsonschema
import pbi_parsers.dax as dax
import pbi_parsers.pq as pq
from referencing import Registry, Resource

ROOT = Path(__file__).resolve().parents[1]
PBI = Path(os.getenv("PBI_DIR", ROOT / "powerbi"))
NAME = "SapphireAI"
LOCAL_SCHEMAS = Path(os.getenv("MS_JSON_SCHEMAS", "/tmp/ms-json-schemas"))
PREFIX = "https://developer.microsoft.com/json-schemas/"
errors, notes = [], []


def err(msg):
    errors.append(msg)
    print("  ERROR", msg)


def fetch_schema(uri):
    local = LOCAL_SCHEMAS / uri.replace(PREFIX, "")
    if local.exists():
        return json.loads(local.read_text())
    with urllib.request.urlopen(uri, timeout=30) as r:
        return json.loads(r.read())


def retrieve(uri):
    return Resource.from_contents(fetch_schema(uri))


def check_json():
    registry = Registry(retrieve=retrieve)
    files = [p for p in PBI.glob(f"{NAME}*/**/*.json") if "StaticResources" not in p.parts]
    files += [PBI / f"{NAME}.pbip", PBI / f"{NAME}.Report/definition.pbir", PBI / f"{NAME}.SemanticModel/definition.pbism",
              PBI / f"{NAME}.Report/.platform", PBI / f"{NAME}.SemanticModel/.platform"]
    ok = 0
    for f in files:
        doc = json.loads(f.read_text())
        uri = doc.get("$schema")
        if not uri:
            err(f"{f.relative_to(PBI)} has no $schema")
            continue
        try:
            sch = fetch_schema(uri)
            cls = jsonschema.validators.validator_for(sch)
            v = cls(sch, registry=registry)
            problems = sorted(v.iter_errors(doc), key=lambda e: list(e.path))
            for p in problems[:5]:
                err(f"{f.relative_to(PBI)}: {'/'.join(map(str, p.path))}: {p.message[:200]}")
            ok += not problems
        except Exception as e:  # noqa: BLE001
            err(f"{f.relative_to(PBI)}: schema check failed: {e}")
    print(f"  JSON schema: {ok}/{len(files)} files valid")


def load_model():
    tables = {}
    for f in (PBI / f"{NAME}.SemanticModel/definition/tables").glob("*.tmdl"):
        text = f.read_text()
        tname = re.search(r"^table (.+)$", text, re.M).group(1).strip("'")
        cols = {c.strip("'") for c in re.findall(r"^\tcolumn (.+)$", text, re.M)}
        meas = {}
        for m in re.finditer(r"^\tmeasure (.+?) =(.*?)(?=^\t\t(?:formatString|displayFolder|lineageTag))", text, re.M | re.S):
            meas[m.group(1).strip("'").replace("''", "'")] = m.group(2).strip()
        parts = re.findall(r"^\tpartition .+? = (m|calculated)\n\t\tmode: import\n\t\tsource =\s*(.*?)(?=\n\n|\Z)", text, re.M | re.S)
        tables[tname] = {"columns": cols, "measures": meas, "partitions": parts, "file": f.name}
    return tables


def check_dax_and_m(tables):
    all_measures = {m for t in tables.values() for m in t["measures"]}
    n_dax = n_m = 0
    for tname, t in tables.items():
        for mname, expr in t["measures"].items():
            n_dax += 1
            try:
                dax.to_ast(expr)
            except Exception as e:  # noqa: BLE001
                err(f"DAX syntax in [{mname}]: {str(e)[:160]}")
            clean = re.sub(r"//[^\n]*", "", expr)
            clean = re.sub(r'"[^"]*"', '""', clean)
            for tbl, col in re.findall(r"(?:'([^']+)'|\b([A-Za-z_][A-Za-z0-9_]*))\[([^\]]+)\]", clean) and \
                    [((a or b), c) for a, b, c in re.findall(r"(?:'([^']+)'|\b([A-Za-z_][A-Za-z0-9_]*))\[([^\]]+)\]", clean)]:
                if tbl not in tables:
                    err(f"[{mname}] references unknown table {tbl}")
                elif col not in tables[tbl]["columns"] and col not in tables[tbl]["measures"]:
                    err(f"[{mname}] references unknown column {tbl}[{col}]")
            for ref in re.findall(r"(?<![\w'\]])\[([^\]]+)\]", clean):
                if ref.startswith("@") or ref == "Value":
                    continue
                if ref not in all_measures:
                    err(f"[{mname}] references unknown measure [{ref}]")
        for kind, src in t["partitions"]:
            body = "\n".join(l.strip("\t") if kind == "calculated" else l[4:] if l.startswith("\t\t\t\t") else l
                             for l in src.splitlines())
            if kind == "m":
                n_m += 1
                try:
                    pq.to_ast(body)
                except Exception as e:  # noqa: BLE001
                    err(f"M syntax in {tname}: {str(e)[:160]}")
                for c in re.findall(r'\{"([^"]+)", (?:Int64\.Type|type \w+)\}', body):
                    if c not in t["columns"]:
                        err(f"M column {c} in {tname} has no model column")
            else:
                n_dax += 1
                try:
                    dax.to_ast(body)
                except Exception as e:  # noqa: BLE001
                    err(f"DAX syntax in calculated table {tname}: {str(e)[:160]}")
    print(f"  DAX: {n_dax} expressions parsed; M: {n_m} partitions parsed")


def walk_fields(obj, out):
    if isinstance(obj, dict):
        for kind in ("Column", "Measure"):
            if kind in obj and isinstance(obj[kind], dict) and "Property" in obj[kind]:
                ent = obj[kind]["Expression"].get("SourceRef", {}).get("Entity")
                if ent:
                    out.append((kind, ent, obj[kind]["Property"]))
        for v in obj.values():
            walk_fields(v, out)
    elif isinstance(obj, list):
        for v in obj:
            walk_fields(v, out)


def check_report(tables):
    rp = PBI / f"{NAME}.Report"
    refs, n = [], 0
    for f in (rp / "definition/pages").glob("*/visuals/*/visual.json"):
        n += 1
        walk_fields(json.loads(f.read_text()), refs)
    for kind, ent, prop in refs:
        t = tables.get(ent)
        if t is None:
            err(f"visual references unknown table {ent}")
        elif kind == "Column" and prop not in t["columns"]:
            err(f"visual references unknown column {ent}[{prop}]")
        elif kind == "Measure" and prop not in t["measures"]:
            err(f"visual references unknown measure {ent}[{prop}]")
    pages = json.loads((rp / "definition/pages/pages.json").read_text())
    for p in pages["pageOrder"]:
        if not re.fullmatch(r"[\w-]+", p) or not (rp / "definition/pages" / p / "page.json").exists():
            err(f"page {p} missing or badly named")
    for f in (rp / "definition/pages").glob("*/visuals/*"):
        if not re.fullmatch(r"[\w-]+", f.name):
            err(f"visual folder name {f.name} not allowed")
    print(f"  Report: {len(pages['pageOrder'])} pages, {n} visuals, {len(refs)} field references checked")


def check_paths():
    pbip = json.loads((PBI / f"{NAME}.pbip").read_text())
    for a in pbip["artifacts"]:
        if not (PBI / a["report"]["path"] / "definition.pbir").exists():
            err("pbip artifact path does not resolve")
    pbir = json.loads((PBI / f"{NAME}.Report/definition.pbir").read_text())
    target = (PBI / f"{NAME}.Report" / pbir["datasetReference"]["byPath"]["path"]).resolve()
    if not (target / "definition.pbism").exists():
        err("definition.pbir byPath does not resolve to a semantic model")
    rep = json.loads((PBI / f"{NAME}.Report/definition/report.json").read_text())
    for pkg in rep.get("resourcePackages", []):
        for it in pkg["items"]:
            p = PBI / f"{NAME}.Report/StaticResources" / pkg["name"] / it["path"]
            if not p.exists():
                err(f"resource {p} missing")
            elif p.suffix == ".json":
                json.loads(p.read_text())
    print("  Paths: pbip -> report -> semantic model and theme resources resolve")


def check_theme():
    theme_schema = Path(os.getenv("THEME_SCHEMA", "/tmp/pbisamples/Report Theme JSON Schema/reportThemeSchema-2.159.json"))
    theme = PBI / f"{NAME}.Report/StaticResources/RegisteredResources/SapphireTheme.json"
    if not theme_schema.exists():
        notes.append("theme schema not found, theme check skipped")
        return
    sch = json.loads(theme_schema.read_text())
    problems = list(jsonschema.validators.validator_for(sch)(sch).iter_errors(json.loads(theme.read_text())))
    for p in problems[:5]:
        err(f"theme: {'/'.join(map(str, p.path))}: {p.message[:160]}")
    print(f"  Theme: valid against {theme_schema.name}" if not problems else "  Theme: invalid")


def check_tom():
    exe = ROOT.parent / "tools/tmdlcheck/bin/Release/net8.0/tmdlcheck.dll"
    dotnet = Path.home() / ".dotnet/dotnet"
    if not (exe.exists() and dotnet.exists()):
        notes.append("TOM check skipped (dotnet helper not found)")
        print("  TOM: skipped")
        return
    r = subprocess.run([str(dotnet), str(exe), str(PBI / f"{NAME}.SemanticModel/definition")],
                       capture_output=True, text=True, env={**os.environ, "DOTNET_CLI_TELEMETRY_OPTOUT": "1"})
    first = r.stdout.splitlines()[0] if r.stdout else r.stderr
    print("  TOM TmdlSerializer:", first)
    if r.returncode:
        err("TOM could not load the TMDL: " + first)


if __name__ == "__main__":
    print("Validating", PBI / f"{NAME}.pbip")
    check_paths()
    check_json()
    check_theme()
    check_tom()
    model = load_model()
    check_dax_and_m(model)
    check_report(model)
    print(f"\n{len(errors)} errors" + (f"; notes: {notes}" if notes else ""))
    sys.exit(1 if errors else 0)
