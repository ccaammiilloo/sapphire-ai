// Power Query (M) for table fact_campaign_daily
// Paste into Power BI Desktop: Home > Transform data > New Source > Blank Query > Advanced Editor.
// Requires the text parameter DataFolder (see 00_DataFolder_parameter.m), ending with a backslash.
// Source file: data/powerbi/fact_campaign_daily.csv  (SIMULATED data, not real Sapphire Magazine results)
let
    Source = Csv.Document(
        File.Contents(DataFolder & "fact_campaign_daily.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]
    ),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    // empty cells become null before typing
    NoBlanks = Table.ReplaceValue(Promoted, "", null, Replacer.ReplaceValue, Table.ColumnNames(Promoted)),
    Typed = Table.TransformColumnTypes(NoBlanks, {
        {"date_key", Int64.Type},
        {"campaign_key", Int64.Type},
        {"product_key", Int64.Type},
        {"channel_key", Int64.Type},
        {"impressions", Int64.Type},
        {"clicks", Int64.Type},
        {"conversions", Int64.Type},
        {"returns", Int64.Type},
        {"ad_spend", type number},
        {"gross_revenue", type number},
        {"refund_amount", type number},
        {"net_revenue", type number},
        {"cogs", type number},
        {"shipping_cost", type number},
        {"gross_profit", type number},
        {"contribution_profit", type number}
    }, "en-US")
in
    Typed
