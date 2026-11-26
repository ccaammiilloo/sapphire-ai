// Power Query (M) for table forecast_monthly
// Paste into Power BI Desktop: Home > Transform data > New Source > Blank Query > Advanced Editor.
// Requires the text parameter DataFolder (see 00_DataFolder_parameter.m), ending with a backslash.
// Source file: data/powerbi/forecast_monthly.csv  (SIMULATED data, not real Sapphire Magazine results)
let
    Source = Csv.Document(
        File.Contents(DataFolder & "forecast_monthly.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]
    ),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    // empty cells become null before typing
    NoBlanks = Table.ReplaceValue(Promoted, "", null, Replacer.ReplaceValue, Table.ColumnNames(Promoted)),
    Typed = Table.TransformColumnTypes(NoBlanks, {
        {"month_start", type date},
        {"product_name", type text},
        {"metric", type text},
        {"actual", type number},
        {"fitted", type number},
        {"forecast", type number},
        {"lower_80", type number},
        {"upper_80", type number},
        {"lower_95", type number},
        {"upper_95", type number},
        {"is_future", type logical}
    }, "en-US")
in
    Typed
