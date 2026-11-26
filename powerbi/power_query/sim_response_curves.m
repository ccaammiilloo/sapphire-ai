// Power Query (M) for table sim_response_curves
// Paste into Power BI Desktop: Home > Transform data > New Source > Blank Query > Advanced Editor.
// Requires the text parameter DataFolder (see 00_DataFolder_parameter.m), ending with a backslash.
// Source file: data/powerbi/sim_response_curves.csv  (SIMULATED data, not real Sapphire Magazine results)
let
    Source = Csv.Document(
        File.Contents(DataFolder & "sim_response_curves.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]
    ),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    // empty cells become null before typing
    NoBlanks = Table.ReplaceValue(Promoted, "", null, Replacer.ReplaceValue, Table.ColumnNames(Promoted)),
    Typed = Table.TransformColumnTypes(NoBlanks, {
        {"product_name", type text},
        {"beta", type number},
        {"beta_se", type number},
        {"a", type number},
        {"contribution_margin", type number},
        {"monthly_sigma", type number},
        {"current_monthly_spend", type number},
        {"current_monthly_revenue", type number},
        {"optimal_monthly_budget", type number}
    }, "en-US")
in
    Typed
