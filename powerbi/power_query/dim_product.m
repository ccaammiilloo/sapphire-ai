// Power Query (M) for table dim_product
// Paste into Power BI Desktop: Home > Transform data > New Source > Blank Query > Advanced Editor.
// Requires the text parameter DataFolder (see 00_DataFolder_parameter.m), ending with a backslash.
// Source file: data/powerbi/dim_product.csv  (SIMULATED data, not real Sapphire Magazine results)
let
    Source = Csv.Document(
        File.Contents(DataFolder & "dim_product.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]
    ),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    // empty cells become null before typing
    NoBlanks = Table.ReplaceValue(Promoted, "", null, Replacer.ReplaceValue, Table.ColumnNames(Promoted)),
    Typed = Table.TransformColumnTypes(NoBlanks, {
        {"product_key", Int64.Type},
        {"product_code", type text},
        {"product_name", type text},
        {"category", type text},
        {"avg_order_value", type number},
        {"cogs_pct", type number},
        {"return_rate", type number},
        {"shipping_cost_per_order", type number},
        {"planned_monthly_budget", Int64.Type}
    }, "en-US")
in
    Typed
