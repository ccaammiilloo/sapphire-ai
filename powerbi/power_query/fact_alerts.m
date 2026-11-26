// Power Query (M) for table fact_alerts
// Paste into Power BI Desktop: Home > Transform data > New Source > Blank Query > Advanced Editor.
// Requires the text parameter DataFolder (see 00_DataFolder_parameter.m), ending with a backslash.
// Source file: data/powerbi/fact_alerts.csv  (SIMULATED data, not real Sapphire Magazine results)
let
    Source = Csv.Document(
        File.Contents(DataFolder & "fact_alerts.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]
    ),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    // empty cells become null before typing
    NoBlanks = Table.ReplaceValue(Promoted, "", null, Replacer.ReplaceValue, Table.ColumnNames(Promoted)),
    Typed = Table.TransformColumnTypes(NoBlanks, {
        {"week_start", type date},
        {"product_name", type text},
        {"channel_name", type text},
        {"metric", type text},
        {"value", type number},
        {"baseline", type number},
        {"previous_week", type number},
        {"pct_vs_baseline", type number},
        {"pct_wow", type number},
        {"z_score", type number},
        {"severity", type text},
        {"likely_driver", type text},
        {"alert_id", Int64.Type},
        {"is_latest_week", type logical}
    }, "en-US")
in
    Typed
