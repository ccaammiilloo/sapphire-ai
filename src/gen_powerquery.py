"""Generate one Power Query (M) script per exported table, with column types taken
from the DuckDB schema, into powerbi/power_query/. Re-run after schema changes."""
import duckdb

from config import DB_PATH, ROOT
from export_powerbi import TABLES

OUT = ROOT / "powerbi" / "power_query"
TYPE_MAP = {"BIGINT": "Int64.Type", "INTEGER": "Int64.Type", "HUGEINT": "Int64.Type", "SMALLINT": "Int64.Type",
            "TINYINT": "Int64.Type", "UBIGINT": "Int64.Type", "DOUBLE": "type number", "FLOAT": "type number",
            "DECIMAL": "type number", "VARCHAR": "type text", "DATE": "type date", "BOOLEAN": "type logical",
            "TIMESTAMP": "type datetime", "TIMESTAMP_NS": "type datetime"}

HEADER = """// Power Query (M) for table {name}
// Paste into Power BI Desktop: Home > Transform data > New Source > Blank Query > Advanced Editor.
// Requires the text parameter DataFolder (see 00_DataFolder_parameter.m), ending with a backslash.
// Source file: data/powerbi/{name}.csv  (SIMULATED data, not real Sapphire Magazine results)
"""


PARAM_LINE = (r'"C:\Users\Camilo\sapphire-ai\data\powerbi\" '
              'meta [IsParameterQuery = true, Type = "Text", IsParameterQueryRequired = true]\n')


def m_script(name, cols):
    types = ",\n        ".join(f'{{"{c}", {TYPE_MAP.get(t.split("(")[0], "type text")}}}' for c, t in cols)
    return HEADER.format(name=name) + f"""let
    Source = Csv.Document(
        File.Contents(DataFolder & "{name}.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]
    ),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    // empty cells become null before typing
    NoBlanks = Table.ReplaceValue(Promoted, "", null, Replacer.ReplaceValue, Table.ColumnNames(Promoted)),
    Typed = Table.TransformColumnTypes(NoBlanks, {{
        {types}
    }}, "en-US")
in
    Typed
"""


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "00_DataFolder_parameter.m").write_text(
        '// Create as: Home > Manage Parameters > New Parameter\n'
        '// Name: DataFolder   Type: Text   Current value: the full path to data\\powerbi\\ with a trailing backslash\n'
        + PARAM_LINE)
    con = duckdb.connect(str(DB_PATH), read_only=True)
    for name, sql in TABLES.items():
        cols = [(r[0], r[1]) for r in con.execute(f"DESCRIBE {sql}").fetchall()]
        (OUT / f"{name}.m").write_text(m_script(name, cols))
        print(f"  powerbi/power_query/{name}.m ({len(cols)} columns)")
    con.close()


if __name__ == "__main__":
    main()
