// Power Query (M) for table forecast_accuracy
// Paste into Power BI Desktop: Home > Transform data > New Source > Blank Query > Advanced Editor.
// Requires the text parameter DataFolder (see 00_DataFolder_parameter.m), ending with a backslash.
// Source file: data/powerbi/forecast_accuracy.csv  (SIMULATED data, not real Sapphire Magazine results)
let
    Source = Csv.Document(
        File.Contents(DataFolder & "forecast_accuracy.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]
    ),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    // empty cells become null before typing
    NoBlanks = Table.ReplaceValue(Promoted, "", null, Replacer.ReplaceValue, Table.ColumnNames(Promoted)),
    Typed = Table.TransformColumnTypes(NoBlanks, {
        {"product_name", type text},
        {"metric", type text},
        {"holdout_months", Int64.Type},
        {"mape", type number},
        {"r_squared", type number},
        {"monthly_trend_pct", type number},
        {"next_6m_forecast", type number},
        {"last_6m_actual", type number},
        {"growth_vs_last_6m", type number}
    }, "en-US")
in
    Typed
