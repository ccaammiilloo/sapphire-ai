// Power Query (M) for table sim_recommendation
// Paste into Power BI Desktop: Home > Transform data > New Source > Blank Query > Advanced Editor.
// Requires the text parameter DataFolder (see 00_DataFolder_parameter.m), ending with a backslash.
// Source file: data/powerbi/sim_recommendation.csv  (SIMULATED data, not real Sapphire Magazine results)
let
    Source = Csv.Document(
        File.Contents(DataFolder & "sim_recommendation.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]
    ),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    // empty cells become null before typing
    NoBlanks = Table.ReplaceValue(Promoted, "", null, Replacer.ReplaceValue, Table.ColumnNames(Promoted)),
    Typed = Table.TransformColumnTypes(NoBlanks, {
        {"recommended_product", type text},
        {"recommended_monthly_budget", type number},
        {"horizon_months", Int64.Type},
        {"total_investment", type number},
        {"roi_p50_conservative", type number},
        {"roi_p50_base", type number},
        {"roi_p50_optimistic", type number},
        {"roi_p10_conservative", type number},
        {"roi_p10_base", type number},
        {"roi_p10_optimistic", type number},
        {"roi_p90_conservative", type number},
        {"roi_p90_base", type number},
        {"roi_p90_optimistic", type number},
        {"expected_profit_base", type number},
        {"runner_up", type text},
        {"runner_up_profit_base", type number}
    }, "en-US")
in
    Typed
