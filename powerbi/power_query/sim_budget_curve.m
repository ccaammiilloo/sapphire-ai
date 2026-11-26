// Power Query (M) for table sim_budget_curve
// Paste into Power BI Desktop: Home > Transform data > New Source > Blank Query > Advanced Editor.
// Requires the text parameter DataFolder (see 00_DataFolder_parameter.m), ending with a backslash.
// Source file: data/powerbi/sim_budget_curve.csv  (SIMULATED data, not real Sapphire Magazine results)
let
    Source = Csv.Document(
        File.Contents(DataFolder & "sim_budget_curve.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]
    ),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    // empty cells become null before typing
    NoBlanks = Table.ReplaceValue(Promoted, "", null, Replacer.ReplaceValue, Table.ColumnNames(Promoted)),
    Typed = Table.TransformColumnTypes(NoBlanks, {
        {"product_name", type text},
        {"scenario", type text},
        {"monthly_budget", type number},
        {"revenue_p50", type number},
        {"profit_p10", type number},
        {"profit_p50", type number},
        {"profit_p90", type number},
        {"roi_p10", type number},
        {"roi_p50", type number},
        {"roi_p90", type number},
        {"prob_profit", type number}
    }, "en-US")
in
    Typed
