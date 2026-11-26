"""Generate a Power BI Project (PBIP) with a TMDL semantic model and a PBIR report.

Output: powerbi/SapphireAI.pbip, powerbi/SapphireAI.SemanticModel/, powerbi/SapphireAI.Report/
Sources: data/powerbi/*.csv (schema read from DuckDB), powerbi/measures.dax, powerbi/sapphire_theme.json.
Formats follow Microsoft's published PBIP / TMDL / PBIR documentation and JSON schemas.
"""
import json
import re
import shutil
import uuid
from pathlib import Path

import duckdb

from config import DB_PATH, ROOT
from export_powerbi import TABLES
from gen_powerquery import TYPE_MAP, m_script

PBI = ROOT / "powerbi"
NAME = "SapphireAI"
SM = PBI / f"{NAME}.SemanticModel"
RP = PBI / f"{NAME}.Report"
DEFAULT_FOLDER = "C:\\SapphireAI\\data\\powerbi\\"
NS = uuid.UUID("6b1f3c2e-5a4d-4e8f-9c7b-2d1e0f3a4b5c")
SCHEMA = "https://developer.microsoft.com/json-schemas/fabric"
V = dict(pbip="pbip/pbipProperties/1.0.0", pbism="item/semanticModel/definitionProperties/1.0.0",
         pbir="item/report/definitionProperties/2.0.0", version="item/report/definition/versionMetadata/1.0.0",
         report="item/report/definition/report/3.0.0", pages="item/report/definition/pagesMetadata/1.0.0",
         page="item/report/definition/page/2.0.0", visual="item/report/definition/visualContainer/2.2.0")
TAB = "\t"


def tag(*parts):
    return str(uuid.uuid5(NS, "|".join(parts)))


def q(name):
    """Quote a TMDL object name when needed."""
    return name if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name) else "'" + name.replace("'", "''") + "'"


def schema(key):
    return f"{SCHEMA}/{V[key]}/schema.json"


def dump(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


# ----------------------------------------------------------------------------------------------
# Semantic model
# ----------------------------------------------------------------------------------------------
TMDL_TYPE = {"Int64.Type": "int64", "type number": "double", "type text": "string",
             "type date": "dateTime", "type logical": "boolean", "type datetime": "dateTime"}

MEASURE_FORMATS = {
    "$#,0": ["Ad Spend", "Gross Revenue", "Refunds", "Net Revenue", "COGS", "Shipping Cost", "Gross Profit",
             "Contribution Profit", "Net Revenue LM", "Net Revenue PY", "Net Revenue Rolling 3M",
             "Recommended Monthly Budget", "Recommended Total Investment", "MC Profit P50",
             "Budget Curve Profit P50", "Budget Curve Profit P10", "Budget Curve Profit P90", "Allocated Budget",
             "Allocation Expected Profit", "WhatIf Revenue", "WhatIf Investment", "WhatIf Profit",
             "Next 6M Forecast", "Last 6M Actual", "Actual Value", "Fitted Value", "Forecast Value",
             "Forecast Lower 80", "Forecast Upper 80", "Forecast Lower 95", "Forecast Upper 95",
             "Actual or Forecast"],
    "$#,0.00": ["CPC", "CPM", "CAC", "AOV"],
    "#,0": ["Impressions", "Clicks", "Conversions", "Returns", "Alert Count", "High Alerts", "Alerts Latest Week",
            "High Alerts Latest Week", "Alerts Last 12 Weeks", "Insight Count", "Product Rank by ROI",
            "Campaign Rank by ROI"],
    "#,0.00": ["ROAS", "Break Even ROAS", "ROAS vs Break Even", "WhatIf Marginal ROAS"],
    "0.00%": ["CTR", "Conversion Rate"],
    "0.0%": ["ROI", "Return Rate", "Contribution Margin %", "Net Revenue MoM %", "Net Revenue YoY %",
             "ROI Rolling 3M", "MC ROI P10", "MC ROI P50", "MC ROI P90", "MC Probability of Profit",
             "WhatIf ROI", "Forecast Growth %", "Forecast MAPE", "Forecast Trend per Month",
             "Avg Drop vs Baseline"],
    "yyyy-mm-dd": ["Latest Alert Week", "Last Data Date"],
}
FMT = {m: f for f, ms in MEASURE_FORMATS.items() for m in ms}


def parse_measures(path):
    """Parse powerbi/measures.dax into (folder, name, expression) tuples."""
    out, folder, cur = [], "Measures", None
    for line in path.read_text().splitlines():
        mf = re.match(r"^// -+ Folder: (.+?) -+$", line)
        if mf:
            folder = mf.group(1).split(" (")[0]
            continue
        if line.startswith("//") or not line.strip():
            if cur and line.strip().startswith("//") and line.startswith(" "):
                cur[2].append(line)
            continue
        m = re.match(r"^([A-Za-z][^=]*?) =\s?(.*)$", line)
        if m and not line.startswith((" ", "\t")):
            cur = [folder, m.group(1).strip(), [m.group(2)] if m.group(2).strip() else []]
            out.append(cur)
        elif cur:
            cur[2].append(line)
    return [(f, n, "\n".join(x for x in e).strip("\n")) for f, n, e in out]


def measure_tmdl(table, folder, name, expr, indent=1):
    t = TAB * indent
    lines = [l for l in expr.splitlines()]
    body = [l.strip() for l in lines]
    if len(lines) == 1:
        head = f"{t}measure {q(name)} = {lines[0].strip()}"
        rest = []
    else:
        head = f"{t}measure {q(name)} ="
        import textwrap
        ded = textwrap.dedent("\n".join(lines)).splitlines()
        rest = [TAB * (indent + 2) + l if l.strip() else "" for l in ded]
    props = []
    if name in FMT:
        props.append(f"{t}{TAB}formatString: {FMT[name]}")
    props.append(f"{t}{TAB}displayFolder: {folder}")
    props.append(f"{t}{TAB}lineageTag: {tag(table, 'measure', name)}")
    return "\n".join([head] + rest + props) + "\n"


def import_table(name, cols, measures=None, extra_props=None, col_overrides=None):
    col_overrides = col_overrides or {}
    out = [f"table {q(name)}", f"{TAB}lineageTag: {tag(name)}"]
    out += [f"{TAB}{p}" for p in (extra_props or [])]
    out.append("")
    for folder, mname, expr in measures or []:
        out.append(measure_tmdl(name, folder, mname, expr))
    for c, mtype in cols:
        dt = TMDL_TYPE[mtype]
        ov = col_overrides.get(c, {})
        is_key = c.endswith("_key") or c in ("insight_id", "alert_id")
        lines = [f"{TAB}column {q(c)}", f"{TAB*2}dataType: {dt}"]
        if ov.get("isKey"):
            lines.append(f"{TAB*2}isKey")
        if is_key and not ov.get("visible"):
            lines.append(f"{TAB*2}isHidden")
        if dt == "dateTime":
            lines.append(f"{TAB*2}formatString: Short Date")
        elif dt == "double":
            lines.append(f"{TAB*2}formatString: #,0.00")
        elif dt == "int64":
            lines.append(f"{TAB*2}formatString: 0")
        lines.append(f"{TAB*2}lineageTag: {tag(name, c)}")
        summ = "sum" if dt in ("double",) and not is_key else "none"
        lines.append(f"{TAB*2}summarizeBy: {summ}")
        lines.append(f"{TAB*2}sourceColumn: {c}")
        if "sortBy" in ov:
            lines.append(f"{TAB*2}sortByColumn: {q(ov['sortBy'])}")
        lines.append("")
        lines.append(f"{TAB*2}annotation SummarizationSetBy = Automatic")
        if dt == "dateTime":
            lines.append("")
            lines.append(f"{TAB*2}annotation UnderlyingDateTimeDataType = Date")
        out += lines + [""]
    m = m_script(name, [(c, None) for c, _ in []])  # placeholder, replaced below
    return out


def m_partition(name, mcode):
    body = [l for l in mcode.splitlines() if not l.startswith("//")]
    out = [f"{TAB}partition {q(name)} = m", f"{TAB*2}mode: import", f"{TAB*2}source ="]
    out += [TAB * 4 + l if l.strip() else "" for l in body]
    out += ["", f"{TAB}annotation PBI_ResultType = Table", "", f"{TAB}annotation PBI_NavigationStepName = Navigation", ""]
    return out


def calc_table(name, columns, source, measures=None, param=False):
    """columns: list of (name, dataType, formatString)."""
    out = [f"table {q(name)}", f"{TAB}lineageTag: {tag(name)}", ""]
    for folder, mname, expr in measures or []:
        out.append(measure_tmdl(name, folder, mname, expr))
    for c, dt, fmt in columns:
        out += [f"{TAB}column {q(c)}", f"{TAB*2}dataType: {dt}"]
        if fmt:
            out.append(f"{TAB*2}formatString: {fmt}")
        out += [f"{TAB*2}lineageTag: {tag(name, c)}", f"{TAB*2}summarizeBy: none", f"{TAB*2}sourceColumn: [{c}]"]
        if param:
            out += ["", f"{TAB*2}extendedProperty ParameterMetadata =", f"{TAB*4}{{", f'{TAB*4}  "version": 0',
                    f"{TAB*4}}}"]
        out += ["", f"{TAB*2}annotation SummarizationSetBy = User", ""]
    out += [f"{TAB}partition {q(name)} = calculated", f"{TAB*2}mode: import", f"{TAB*2}source ="]
    out += [TAB * 4 + l for l in source.strip().splitlines()]
    out.append("")
    return "\n".join(out)


RELATIONSHIPS = [
    ("fact_campaign_daily", "date_key", "dim_date", "date_key"),
    ("fact_campaign_daily", "product_key", "dim_product", "product_key"),
    ("fact_campaign_daily", "channel_key", "dim_channel", "channel_key"),
    ("fact_campaign_daily", "campaign_key", "dim_campaign", "campaign_key"),
    ("sim_response_curves", "product_name", "dim_product", "product_name"),
    ("sim_scenarios", "product_name", "dim_product", "product_name"),
    ("sim_budget_curve", "product_name", "dim_product", "product_name"),
    ("forecast_monthly", "month_start", "dim_date", "date"),
    ("forecast_monthly", "product_name", "dim_product", "product_name"),
    ("forecast_accuracy", "product_name", "dim_product", "product_name"),
    ("fact_alerts", "week_start", "dim_date", "date"),
    ("fact_alerts", "product_name", "dim_product", "product_name"),
]


def build_model():
    if SM.exists():
        shutil.rmtree(SM)
    d = SM / "definition"
    (d / "tables").mkdir(parents=True)
    con = duckdb.connect(str(DB_PATH), read_only=True)
    schemas = {}
    for name, sql in TABLES.items():
        cols = [(r[0], TYPE_MAP.get(r[1].split("(")[0], "type text")) for r in con.execute(f"DESCRIBE {sql}").fetchall()]
        schemas[name] = cols
    con.close()

    measures = parse_measures(PBI / "measures.dax")
    model_measures = [m for m in measures]
    overrides = {"dim_date": {"date": {"isKey": True}, "month_name": {"sortBy": "month"}}}
    for name, cols in schemas.items():
        props = ["dataCategory: Time"] if name == "dim_date" else []
        lines = import_table(name, cols, extra_props=props, col_overrides=overrides.get(name))
        mcode = m_script(name, [(c, {"Int64.Type": "BIGINT", "type number": "DOUBLE", "type text": "VARCHAR",
                                     "type date": "DATE", "type logical": "BOOLEAN"}[t]) for c, t in cols])
        lines += m_partition(name, mcode)
        (d / "tables" / f"{name}.tmdl").write_text("\n".join(lines).rstrip("\n") + "\n")

    # measure table
    mt = ["table _Measures", f"{TAB}lineageTag: {tag('_Measures')}", ""]
    for folder, n, e in model_measures:
        mt.append(measure_tmdl("_Measures", folder, n, e))
    mt += [f"{TAB}column Value", f"{TAB*2}dataType: int64", f"{TAB*2}isHidden", f"{TAB*2}formatString: 0",
           f"{TAB*2}lineageTag: {tag('_Measures', 'Value')}", f"{TAB*2}summarizeBy: none",
           f"{TAB*2}sourceColumn: [Value]", "", f"{TAB*2}annotation SummarizationSetBy = User", "",
           f"{TAB}partition _Measures = calculated", f"{TAB*2}mode: import", f"{TAB*2}source = {{ 1 }}", ""]
    (d / "tables" / "_Measures.tmdl").write_text("\n".join(mt))

    (d / "tables" / "Scenario.tmdl").write_text(calc_table(
        "Scenario", [("Scenario", "string", None), ("Level", "double", "0.00"), ("Beta Shift", "double", "0.00"),
                     ("Sort", "int64", "0")],
        'DATATABLE (\n    "Scenario", STRING, "Level", DOUBLE, "Beta Shift", DOUBLE, "Sort", INTEGER,\n'
        '    { { "Conservative", 0.85, -0.05, 1 }, { "Base", 1.00, 0.00, 2 }, { "Optimistic", 1.10, 0.03, 3 } }\n)')
        .replace(f"{TAB}column Scenario\n{TAB*2}dataType: string\n",
                 f"{TAB}column Scenario\n{TAB*2}dataType: string\n{TAB*2}sortByColumn: Sort\n"))
    (d / "tables" / "Monthly Budget.tmdl").write_text(calc_table(
        "Monthly Budget", [("Monthly Budget", "int64", "$#,0")],
        'SELECTCOLUMNS ( GENERATESERIES ( 0, 150000, 1000 ), "Monthly Budget", [Value] )',
        measures=[("What If", "Monthly Budget Value", "SELECTEDVALUE ( 'Monthly Budget'[Monthly Budget], 56000 )")],
        param=True))
    (d / "tables" / "Horizon Months.tmdl").write_text(calc_table(
        "Horizon Months", [("Horizon Months", "int64", "0")],
        'SELECTCOLUMNS ( GENERATESERIES ( 3, 12, 1 ), "Horizon Months", [Value] )',
        measures=[("What If", "Horizon Months Value", "SELECTEDVALUE ( 'Horizon Months'[Horizon Months], 6 )")],
        param=True))
    for fn in ("Monthly Budget.tmdl", "Horizon Months.tmdl"):  # what if value measures: plain number formats
        p = d / "tables" / fn
        p.write_text(p.read_text().replace(f"{TAB*2}displayFolder: What If\n", f"{TAB*2}formatString: #,0\n{TAB*2}displayFolder: What If\n"))

    all_tables = list(schemas) + ["_Measures", "Scenario", "Monthly Budget", "Horizon Months"]
    (d / "database.tmdl").write_text(f"database {NAME}\n{TAB}compatibilityLevel: 1600\n")
    order = json.dumps(["DataFolder"] + list(schemas))
    (d / "model.tmdl").write_text("\n".join([
        "model Model", f"{TAB}culture: en-US", f"{TAB}defaultPowerBIDataSourceVersion: powerBI_V3",
        f"{TAB}sourceQueryCulture: en-US", f"{TAB}dataAccessOptions", f"{TAB*2}legacyRedirects",
        f"{TAB*2}returnErrorValuesAsNull", "", "annotation __PBI_TimeIntelligenceEnabled = 0", "",
        f"annotation PBI_QueryOrder = {order}", "",
        'annotation PBI_ProTooling = ["DevMode"]', ""] + [f"ref table {q(t)}" for t in all_tables]
        + ["", "ref cultureInfo en-US", ""]))
    (d / "cultures").mkdir()
    (d / "cultures" / "en-US.tmdl").write_text("cultureInfo en-US\n")
    (d / "expressions.tmdl").write_text(
        f'expression DataFolder = "{DEFAULT_FOLDER}" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]\n'
        f"{TAB}lineageTag: {tag('DataFolder')}\n\n{TAB}annotation PBI_ResultType = Text\n\n"
        f"{TAB}annotation PBI_NavigationStepName = Navigation\n")
    rel = []
    for ft, fc, tt, tc in RELATIONSHIPS:
        rel += [f"relationship {tag('rel', ft, fc, tt, tc)}", f"{TAB}fromColumn: {q(ft)}.{q(fc)}",
                f"{TAB}toColumn: {q(tt)}.{q(tc)}", ""]
    (d / "relationships.tmdl").write_text("\n".join(rel))
    dump(SM / "definition.pbism", {"$schema": schema("pbism"), "version": "4.2", "settings": {}})
    return schemas, measures


# ----------------------------------------------------------------------------------------------
# Report (PBIR)
# ----------------------------------------------------------------------------------------------
NAVY, GOLD, WINE, IVORY = "#0F2A5C", "#B8935A", "#7A1F3D", "#F7F3EC"


def lit(v):
    if isinstance(v, bool):
        return {"expr": {"Literal": {"Value": "true" if v else "false"}}}
    if isinstance(v, (int, float)):
        return {"expr": {"Literal": {"Value": f"{v}D"}}}
    return {"expr": {"Literal": {"Value": "'" + str(v).replace("'", "''") + "'"}}}


def color(hexv):
    return {"solid": {"color": lit(hexv)}}


def M(table, prop):
    return ("Measure", table, prop)


def C(table, prop):
    return ("Column", table, prop)


def field(f):
    kind, table, prop = f
    return {kind: {"Expression": {"SourceRef": {"Entity": table}}, "Property": prop}}


def proj(f, display=None, active=None):
    p = {"field": field(f), "queryRef": f"{f[1]}.{f[2]}", "nativeQueryRef": f[2]}
    if display:
        p["displayName"] = display
    if active:
        p["active"] = True
    return p


class Page:
    def __init__(self, key, title, subtitle):
        self.key, self.title, self.subtitle, self.visuals, self.n = key, title, subtitle, [], 0
        self.header()

    def add(self, vtype, x, y, w, h, roles=None, title=None, objects=None, filters=None, sort=None, vco=None):
        self.n += 1
        name = f"{self.key[:12]}_{self.n:02d}_{vtype}"[:40]
        visual = {"visualType": vtype}
        if roles:
            qs = {}
            for role, fields in roles.items():
                qs[role] = {"projections": [proj(f, active=(role in ("Category", "Rows", "Values") and vtype == "slicer") or (role in ("Category", "Rows") and f[0] == "Column")) for f in fields]}
            visual["query"] = {"queryState": qs}
            if sort:
                f, direction = sort
                visual["query"]["sortDefinition"] = {"sort": [{"field": field(f), "direction": direction}], "isDefaultSort": True}
        if objects:
            visual["objects"] = objects
        cont = {}
        if title:
            cont["title"] = [{"properties": {"show": lit(True), "text": lit(title), "fontColor": color(NAVY),
                                              "fontSize": lit(12)}}]
        cont["background"] = [{"properties": {"show": lit(True), "color": color("#FFFFFF"), "transparency": lit(0)}}]
        if vco:
            cont.update(vco)
        visual["visualContainerObjects"] = cont
        if vtype != "textbox":
            visual["drillFilterOtherVisuals"] = True
        v = {"$schema": schema("visual"), "name": name,
             "position": {"x": x, "y": y, "z": self.n * 1000, "height": h, "width": w, "tabOrder": self.n * 1000},
             "visual": visual}
        if filters:
            v["filterConfig"] = {"filters": filters}
        self.visuals.append(v)
        return v

    def text(self, x, y, w, h, runs, bg=None):
        paras = [{"textRuns": [{"value": t, "textStyle": s} for t, s in line]} for line in runs]
        vco = {"background": [{"properties": {"show": lit(bg is not None), "color": color(bg or "#FFFFFF"),
                                              "transparency": lit(0)}}]}
        return self.add("textbox", x, y, w, h, objects={"general": [{"properties": {"paragraphs": paras}}]}, vco=vco)

    def header(self):
        self.text(0, 0, 1280, 64, [
            [("SAPPHIRE AI  ", {"fontSize": "11pt", "fontWeight": "bold", "color": GOLD, "fontFamily": "Georgia"}),
             (self.title, {"fontSize": "20pt", "color": "#FFFFFF", "fontFamily": "Georgia"})],
            [(self.subtitle, {"fontSize": "9pt", "color": "#C9D3E6"})]], bg=NAVY)
        self.text(16, 692, 900, 26, [[("All figures are SIMULATED from a seeded synthetic dataset. "
                                       "They are not real Sapphire Magazine results.",
                                       {"fontSize": "8pt", "fontStyle": "italic", "color": WINE})]], bg=IVORY)

    def card(self, x, y, w, h, measure, title):
        return self.add("card", x, y, w, h, roles={"Values": [M("_Measures", measure)]}, title=title,
                        objects={"categoryLabels": [{"properties": {"show": lit(False)}}],
                                 "labels": [{"properties": {"color": color(NAVY), "fontSize": lit(22)}}]},
                        vco={"title": [{"properties": {"show": lit(True), "text": lit(title), "fontColor": color("#6B6B6B"),
                                                       "fontSize": lit(10)}}]})

    def slicer(self, x, y, w, h, f, title, mode="Dropdown", single=False):
        objs = {"data": [{"properties": {"mode": lit(mode)}}]}
        if single:
            objs["selection"] = [{"properties": {"singleSelect": lit(True)}}]
        return self.add("slicer", x, y, w, h, roles={"Values": [f]}, title=title, objects=objs)


def cat_filter(fname, table, col, value):
    return {"name": fname, "field": field(C(table, col)), "type": "Categorical",
            "filter": {"Version": 2, "From": [{"Name": "t", "Entity": table, "Type": 0}],
                       "Where": [{"Condition": {"In": {"Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "t"}},
                                                                                   "Property": col}}],
                                                       "Values": [[{"Literal": {"Value": value}}]]}}}]},
            "howCreated": "User"}


def build_pages():
    P = []
    prod, chan, month = C("dim_product", "product_name"), C("dim_channel", "channel_name"), C("dim_date", "month_start")
    # 1 Executive overview
    p = Page("ExecutiveOverview", "Executive Overview",
             "Which product should Sapphire Magazine invest in, how much, and what return to expect")
    for i, (m, t) in enumerate([("Net Revenue", "Net revenue"), ("Ad Spend", "Ad spend"), ("ROAS", "Blended ROAS (x)"),
                                ("ROI", "ROI on ad spend"), ("Recommended Product", "Recommended product"),
                                ("Recommended Monthly Budget", "Recommended budget / month")]):
        p.card(16 + i * 208, 76, 200, 92, m, t)
    p.add("lineChart", 16, 180, 760, 400, roles={"Category": [month], "Series": [prod], "Y": [M("_Measures", "Net Revenue")]},
          title="Monthly net revenue by product")
    p.add("clusteredBarChart", 788, 180, 476, 400, roles={"Category": [prod], "Y": [M("_Measures", "ROI")]},
          title="ROI on ad spend by product", sort=(M("_Measures", "ROI"), "Descending"),
          objects={"labels": [{"properties": {"show": lit(True)}}]})
    p.card(16, 592, 500, 92, "Recommendation Headline", "Recommendation")
    p.card(528, 592, 360, 92, "Scenario Summary", "Monte Carlo, recommended product (6 months)")
    p.slicer(900, 592, 364, 92, chan, "Channel")
    P.append(p)

    # 2 Product comparison
    p = Page("ProductComparison", "Product Comparison", "Coffee vs jewelry vs luxury replacement lenses")
    metrics = [("ROAS", "ROAS (x)"), ("CAC", "Customer acquisition cost"), ("Conversion Rate", "Conversion rate"),
               ("AOV", "Net average order value"), ("ROI", "ROI on ad spend"), ("Return Rate", "Return rate")]
    for i, (m, t) in enumerate(metrics):
        p.add("clusteredColumnChart", 16 + (i % 3) * 420, 76 + (i // 3) * 216, 408, 204,
              roles={"Category": [prod], "Y": [M("_Measures", m)]}, title=t,
              objects={"labels": [{"properties": {"show": lit(True)}}]})
    p.add("pivotTable", 16, 508, 1248, 176, roles={"Rows": [prod], "Values": [M("_Measures", x) for x in
          ["Net Revenue", "Ad Spend", "Contribution Profit", "Contribution Margin %", "Break Even ROAS", "ROAS",
           "ROAS vs Break Even"]]}, title="Unit economics")
    P.append(p)

    # 3 Campaign performance
    p = Page("CampaignPerformance", "Campaign Performance", "Channel efficiency and campaign ranking")
    p.add("pivotTable", 16, 76, 520, 300, roles={"Rows": [chan], "Columns": [prod], "Values": [M("_Measures", "ROAS")]},
          title="ROAS by channel and product")
    p.add("clusteredBarChart", 548, 76, 716, 300, roles={"Category": [C("dim_campaign", "campaign_name")],
                                                         "Y": [M("_Measures", "ROI")]},
          title="Campaigns by ROI", sort=(M("_Measures", "ROI"), "Descending"))
    p.add("tableEx", 16, 388, 1248, 296, roles={"Values": [C("dim_campaign", "campaign_name"), C("dim_campaign", "campaign_type")]
          + [M("_Measures", x) for x in ["Ad Spend", "CTR", "CPC", "Conversion Rate", "CAC", "ROAS", "ROI", "Campaign Rank by ROI"]]},
          title="Campaign detail", sort=(M("_Measures", "ROI"), "Descending"))
    P.append(p)

    # 4 Investment simulator
    p = Page("InvestmentSimulator", "Investment Simulator",
             "What if budget and scenario (live) plus Monte Carlo results from Python (10,000 draws)")
    p.slicer(16, 76, 300, 70, C("Scenario", "Scenario"), "Scenario", mode="Basic", single=True)
    p.slicer(328, 76, 300, 70, prod, "Product (blank = recommended)", single=True)
    p.slicer(640, 76, 300, 70, C("Monthly Budget", "Monthly Budget"), "Monthly budget", mode="Single")
    p.slicer(952, 76, 312, 70, C("Horizon Months", "Horizon Months"), "Horizon (months)", mode="Single")
    for i, (m, t) in enumerate([("WhatIf Investment", "What if investment"), ("WhatIf Revenue", "What if revenue"),
                                ("WhatIf Profit", "What if contribution profit"), ("WhatIf ROI", "What if ROI"),
                                ("WhatIf Marginal ROAS", "Marginal return per $1")]):
        p.card(16 + i * 250, 156, 242, 84, m, t)
    for i, (m, t) in enumerate([("MC ROI P10", "Monte Carlo ROI P10"), ("MC ROI P50", "Monte Carlo ROI P50"),
                                ("MC ROI P90", "Monte Carlo ROI P90"), ("MC Profit P50", "Profit P50 (6 months)"),
                                ("MC Probability of Profit", "Chance of profit")]):
        p.card(16 + i * 250, 248, 242, 84, m, t)
    p.add("lineChart", 16, 344, 760, 340, roles={"Category": [C("sim_budget_curve", "monthly_budget")],
                                                  "Series": [C("sim_budget_curve", "scenario")],
                                                  "Y": [M("_Measures", "Budget Curve Profit P50")]},
          title="6 month profit (P50) vs monthly budget by scenario (selected or recommended product)")
    p.add("columnChart", 788, 344, 476, 340, roles={"Category": [C("sim_allocation", "total_monthly_budget")],
                                                     "Series": [C("sim_allocation", "product_name")],
                                                     "Y": [M("_Measures", "Allocated Budget")]},
          title="Optimal split of a total monthly budget")
    P.append(p)

    # 5 Forecast
    p = Page("Forecast", "Sales and Engagement Forecast",
             "Trend plus annual seasonality, 6 months ahead with 80% and 95% bands")
    sales = cat_filter("fSalesMetric", "forecast_monthly", "metric", "'Sales (net revenue)'")
    eng = cat_filter("fEngMetric", "forecast_monthly", "metric", "'Engagement (clicks)'")
    sales_acc = cat_filter("fSalesAcc", "forecast_accuracy", "metric", "'Sales (net revenue)'")
    ys = [M("_Measures", x) for x in ["Actual Value", "Forecast Value", "Forecast Lower 80", "Forecast Upper 80",
                                      "Forecast Lower 95", "Forecast Upper 95"]]
    p.slicer(16, 76, 300, 64, prod, "Product")
    for i, (m, t) in enumerate([("Next 6M Forecast", "Next 6 months sales"), ("Forecast Growth %", "Growth vs last 6 months"),
                                ("Forecast Trend per Month", "Trend per month"), ("Forecast MAPE", "Holdout error (MAPE)")]):
        p.add("card", 328 + i * 236, 76, 228, 64, roles={"Values": [M("_Measures", m)]}, filters=[dict(sales_acc, name=f"fAcc{i}")],
              objects={"categoryLabels": [{"properties": {"show": lit(False)}}],
                       "labels": [{"properties": {"color": color(NAVY), "fontSize": lit(18)}}]},
              vco={"title": [{"properties": {"show": lit(True), "text": lit(t), "fontColor": color("#6B6B6B"), "fontSize": lit(10)}}]})
    p.add("lineChart", 16, 152, 1248, 268, roles={"Category": [C("forecast_monthly", "month_start")], "Y": ys},
          title="Sales (net revenue): actual, forecast and bands", filters=[sales])
    p.add("lineChart", 16, 428, 760, 256, roles={"Category": [C("forecast_monthly", "month_start")], "Y": ys[:4]},
          title="Engagement (clicks): actual, forecast and 80% band", filters=[eng])
    p.add("tableEx", 788, 428, 476, 256, roles={"Values": [C("forecast_accuracy", c) for c in
          ["product_name", "metric", "mape", "growth_vs_last_6m", "monthly_trend_pct"]]}, title="Forecast accuracy")
    P.append(p)

    # 6 Alerts
    p = Page("Alerts", "Automatic Alerts", "Weekly drops vs the 8 week baseline (25% or more and z score of -2 or lower)")
    for i, (m, t) in enumerate([("Alert Status", "Status"), ("Alerts Latest Week", "Alerts this week"),
                                ("High Alerts Latest Week", "High severity this week"), ("Alerts Last 12 Weeks", "Alerts, last 12 weeks"),
                                ("Latest Alert Week", "Latest week")]):
        p.card(16 + i * 250, 76, 242, 84, m, t)
    latest = cat_filter("fLatestWeek", "fact_alerts", "is_latest_week", "true")
    p.add("tableEx", 16, 172, 1248, 240, roles={"Values": [C("fact_alerts", c) for c in
          ["severity", "product_name", "channel_name", "metric", "value", "baseline", "pct_vs_baseline", "z_score", "likely_driver"]]},
          title="This week's alerts", filters=[latest], sort=(C("fact_alerts", "pct_vs_baseline"), "Ascending"))
    p.add("columnChart", 16, 424, 760, 260, roles={"Category": [C("fact_alerts", "week_start")],
                                                    "Series": [C("fact_alerts", "severity")], "Y": [M("_Measures", "Alert Count")]},
          title="Alerts per week by severity")
    p.add("clusteredBarChart", 788, 424, 476, 260, roles={"Category": [C("fact_alerts", "likely_driver")],
                                                           "Y": [M("_Measures", "Alert Count")]},
          title="Alerts by likely driver (all weeks)", sort=(M("_Measures", "Alert Count"), "Descending"))
    P.append(p)

    # 7 AI insights
    p = Page("AIInsights", "AI Insights", "Generated from the data by the Sapphire AI assistant")
    p.card(16, 76, 1248, 80, "Recommendation Headline", "Recommendation")
    p.add("tableEx", 16, 168, 1248, 440, roles={"Values": [C("ai_insights", c) for c in ["category", "headline", "detail"]]},
          title="Key insights", sort=(C("ai_insights", "insight_id"), "Ascending"))
    p.text(16, 620, 1248, 64, [[("Ask follow up questions in the Sapphire AI assistant: run ", {"fontSize": "11pt"}),
                                ("streamlit run app/streamlit_app.py", {"fontSize": "11pt", "fontWeight": "bold"}),
                                (" and open http://localhost:8501. It uses OpenAI when OPENAI_API_KEY is set and an offline rules engine otherwise.",
                                 {"fontSize": "11pt"})]], bg="#FFFFFF")
    P.append(p)
    return P


def build_report():
    if RP.exists():
        shutil.rmtree(RP)
    d = RP / "definition"
    pages = build_pages()
    for pg in pages:
        pd_ = d / "pages" / pg.key
        dump(pd_ / "page.json", {"$schema": schema("page"), "name": pg.key, "displayName": pg.title,
                                 "displayOption": "FitToPage", "height": 720, "width": 1280,
                                 "objects": {"background": [{"properties": {"color": color(IVORY), "transparency": lit(0)}}],
                                             "outspace": [{"properties": {"color": color(IVORY)}}]}})
        for v in pg.visuals:
            dump(pd_ / "visuals" / v["name"] / "visual.json", v)
    dump(d / "pages" / "pages.json", {"$schema": schema("pages"), "pageOrder": [p.key for p in pages],
                                       "activePageName": pages[0].key})
    dump(d / "version.json", {"$schema": schema("version"), "version": "2.0.0"})
    ver = {"visual": "2.2.0", "report": "3.0.0", "page": "2.0.0"}
    dump(d / "report.json", {
        "$schema": schema("report"),
        "themeCollection": {
            "baseTheme": {"name": "CY24SU10", "reportVersionAtImport": {"visual": "1.8.95", "report": "2.0.95", "page": "1.3.95"},
                          "type": "SharedResources"},
            "customTheme": {"name": "SapphireTheme.json", "reportVersionAtImport": ver, "type": "RegisteredResources"}},
        "resourcePackages": [
            {"name": "SharedResources", "type": "SharedResources",
             "items": [{"name": "CY24SU10", "path": "BaseThemes/CY24SU10.json", "type": "BaseTheme"}]},
            {"name": "RegisteredResources", "type": "RegisteredResources",
             "items": [{"name": "SapphireTheme.json", "path": "SapphireTheme.json", "type": "CustomTheme"}]}],
        "settings": {"useStylableVisualContainerHeader": True, "exportDataMode": "AllowSummarized",
                     "defaultDrillFilterOtherVisuals": True, "allowChangeFilterTypes": True,
                     "useEnhancedTooltips": True, "useDefaultAggregateDisplayName": True}})
    sr = RP / "StaticResources"
    (sr / "SharedResources" / "BaseThemes").mkdir(parents=True)
    shutil.copy(PBI / "pbip_assets" / "CY24SU10.json", sr / "SharedResources" / "BaseThemes" / "CY24SU10.json")
    (sr / "RegisteredResources").mkdir(parents=True)
    shutil.copy(PBI / "sapphire_theme.json", sr / "RegisteredResources" / "SapphireTheme.json")
    dump(RP / "definition.pbir", {"$schema": schema("pbir"), "version": "4.0",
                                   "datasetReference": {"byPath": {"path": f"../{NAME}.SemanticModel"}}})
    return pages


def main():
    schemas, measures = build_model()
    pages = build_report()
    dump(PBI / f"{NAME}.pbip", {"$schema": schema("pbip"), "version": "1.0",
                                 "artifacts": [{"report": {"path": f"{NAME}.Report"}}],
                                 "settings": {"enableAutoRecovery": True}})
    for folder, typ in ((SM, "SemanticModel"), (RP, "Report")):
        dump(folder / ".platform", {"$schema": f"{SCHEMA}/gitIntegration/platformProperties/2.0.0/schema.json",
                                    "metadata": {"type": typ, "displayName": NAME},
                                    "config": {"version": "2.0", "logicalId": tag("platform", typ)}})
    (PBI / ".gitignore").write_text("**/.pbi/localSettings.json\n**/.pbi/cache.abf\n")
    print(f"Semantic model: {len(schemas) + 4} tables, {len(measures) + 2} measures, {len(RELATIONSHIPS)} relationships")
    print(f"Report: {len(pages)} pages, {sum(len(p.visuals) for p in pages)} visuals")


if __name__ == "__main__":
    main()
