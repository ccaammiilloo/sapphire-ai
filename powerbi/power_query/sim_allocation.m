// Power Query (M) for table sim_allocation
// Paste into Power BI Desktop: Home > Transform data > New Source > Blank Query > Advanced Editor.
// Requires the text parameter DataFolder (see 00_DataFolder_parameter.m), ending with a backslash.
// Source file: data/powerbi/sim_allocation.csv  (SIMULATED data, not real Sapphire Magazine results)
let
    Source = Csv.Document(
        File.Contents(DataFolder & "sim_allocation.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]
    ),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    // empty cells become null before typing
    NoBlanks = Table.ReplaceValue(Promoted, "", null, Replacer.ReplaceValue, Table.ColumnNames(Promoted)),
    Typed = Table.TransformColumnTypes(NoBlanks, {
        {"total_monthly_budget", Int64.Type},
        {"product_name", type text},
        {"allocated_budget", type number},
        {"share", type number},
        {"expected_monthly_revenue", type number},
        {"expected_monthly_profit", type number}
    }, "en-US")
in
    Typed
