"""Generate a Fabric ready copy of the Sapphire AI Power BI project for workspace Git integration.

Output: fabric/SapphireAI.SemanticModel/ and fabric/SapphireAI.Report/ (no .pbip, no .pbi/ cache).

Differences from src/build_pbip.py (which stays untouched and is reused for tables, measures,
relationships and the seven report pages):
* Every imported table embeds its rows in the partition with an "Enter data" style M expression,
  Table.FromRows(Json.Document(Binary.Decompress(Binary.FromText(..., BinaryEncoding.Base64),
  Compression.Deflate))), typed with the same Table.TransformColumnTypes step as the CSV version.
  No file paths, gateways or data source credentials are needed, so a refresh in the Fabric
  service rebuilds the model from the definition alone.
* The DataFolder parameter (expressions.tmdl) is removed.
* .platform files carry displayName "Sapphire AI" and their own stable logicalIds.
"""
import base64
import csv
import json
import shutil
import uuid
import zlib
from pathlib import Path

import build_pbip as bp
from config import POWERBI_DIR, ROOT

OUT = ROOT / "fabric"
DISPLAY_NAME = "Sapphire AI"
FABRIC_NS = uuid.UUID("3d0c8a41-7e52-4b9a-a6f1-5c2e9b8d7f10")  # stable, so re running keeps logicalIds
CHUNK = 8000  # characters per base64 string literal
TAB = "\t"
EXPR_START = "\t\tsource =\n"


def read_csv(name):
    with open(POWERBI_DIR / f"{name}.csv", newline="", encoding="utf-8") as fh:
        rows = list(csv.reader(fh))
    return rows[0], [[None if v == "" else v for v in r] for r in rows[1:]]


def encode_rows(rows):
    raw = json.dumps(rows, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    co = zlib.compressobj(9, zlib.DEFLATED, -15)  # raw deflate, what Compression.Deflate expects
    return base64.b64encode(co.compress(raw) + co.flush()).decode("ascii")


def decode_rows(b64):
    return json.loads(zlib.decompress(base64.b64decode(b64), -15).decode("utf-8"))


def m_ident(c):
    return '#"' + c.replace('"', '""') + '"'


def embedded_m(cols, b64):
    chunks = [b64[i:i + CHUNK] for i in range(0, len(b64), CHUNK)] or [""]
    lit = (" &\n" + " " * 12).join(f'"{c}"' for c in chunks)
    tt = ", ".join(f"{m_ident(c)} = _t" for c, _ in cols)
    types = ",\n        ".join(f'{{"{c}", {t}}}' for c, t in cols)
    return f"""let
    Source = Table.FromRows(
        Json.Document(Binary.Decompress(Binary.FromText(
            {lit},
            BinaryEncoding.Base64), Compression.Deflate)),
        let _t = ((type nullable text) meta [Serialized.Text = true]) in type table [{tt}]
    ),
    Typed = Table.TransformColumnTypes(Source, {{
        {types}
    }}, "en-US")
in
    Typed
"""


def replace_partition(path, name, mcode):
    text = path.read_text()
    head = f"{TAB}partition {bp.q(name)} = m\n{TAB*2}mode: import\n"
    i = text.index(head) + len(head)
    j = text.index(f"\n\n{TAB}annotation PBI_ResultType", i)
    assert text[i:i + len(EXPR_START)] == EXPR_START, path
    body = "\n".join(TAB * 4 + l if l.strip() else "" for l in mcode.rstrip("\n").splitlines())
    path.write_text(text[:i] + EXPR_START + body + text[j:])


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    bp.SM = OUT / f"{bp.NAME}.SemanticModel"
    bp.RP = OUT / f"{bp.NAME}.Report"
    schemas, measures = bp.build_model()
    pages = bp.build_report()
    d = bp.SM / "definition"

    sizes = {}
    for name, cols in schemas.items():
        header, rows = read_csv(name)
        if header != [c for c, _ in cols]:
            raise SystemExit(f"{name}: CSV header {header} does not match model columns")
        b64 = encode_rows(rows)
        assert decode_rows(b64) == rows
        replace_partition(d / "tables" / f"{name}.tmdl", name, embedded_m(cols, b64))
        sizes[name] = (len(rows), len(b64))

    (d / "expressions.tmdl").unlink()
    model = (d / "model.tmdl").read_text()
    model = model.replace('annotation PBI_QueryOrder = ["DataFolder", ', "annotation PBI_QueryOrder = [")
    assert "DataFolder" not in model
    (d / "model.tmdl").write_text(model)

    for folder, typ in ((bp.SM, "SemanticModel"), (bp.RP, "Report")):
        bp.dump(folder / ".platform", {
            "$schema": f"{bp.SCHEMA}/gitIntegration/platformProperties/2.0.0/schema.json",
            "metadata": {"type": typ, "displayName": DISPLAY_NAME},
            "config": {"version": "2.0", "logicalId": str(uuid.uuid5(FABRIC_NS, f"{bp.NAME}|{typ}"))}})
    for junk in OUT.rglob(".pbi"):
        shutil.rmtree(junk)

    print(f"Semantic model: {len(schemas) + 4} tables, {len(measures) + 2} measures, {len(bp.RELATIONSHIPS)} relationships")
    print(f"Report: {len(pages)} pages, {sum(len(p.visuals) for p in pages)} visuals")
    for name, (n, size) in sizes.items():
        print(f"  {name:22s} {n:>7,} rows embedded, {size:>9,} base64 chars")


if __name__ == "__main__":
    main()
