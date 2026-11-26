// Power Query (M) for table dim_campaign
// Paste into Power BI Desktop: Home > Transform data > New Source > Blank Query > Advanced Editor.
// Requires the text parameter DataFolder (see 00_DataFolder_parameter.m), ending with a backslash.
// Source file: data/powerbi/dim_campaign.csv  (SIMULATED data, not real Sapphire Magazine results)
let
    Source = Csv.Document(
        File.Contents(DataFolder & "dim_campaign.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]
    ),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    // empty cells become null before typing
    NoBlanks = Table.ReplaceValue(Promoted, "", null, Replacer.ReplaceValue, Table.ColumnNames(Promoted)),
    Typed = Table.TransformColumnTypes(NoBlanks, {
        {"campaign_key", Int64.Type},
        {"campaign_id", type text},
        {"campaign_name", type text},
        {"product_key", Int64.Type},
        {"channel_key", Int64.Type},
        {"campaign_type", type text},
        {"objective", type text},
        {"base_daily_budget", type number},
        {"start_date", type date}
    }, "en-US")
in
    Typed
