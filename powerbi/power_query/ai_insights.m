// Power Query (M) for table ai_insights
// Paste into Power BI Desktop: Home > Transform data > New Source > Blank Query > Advanced Editor.
// Requires the text parameter DataFolder (see 00_DataFolder_parameter.m), ending with a backslash.
// Source file: data/powerbi/ai_insights.csv  (SIMULATED data, not real Sapphire Magazine results)
let
    Source = Csv.Document(
        File.Contents(DataFolder & "ai_insights.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]
    ),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    // empty cells become null before typing
    NoBlanks = Table.ReplaceValue(Promoted, "", null, Replacer.ReplaceValue, Table.ColumnNames(Promoted)),
    Typed = Table.TransformColumnTypes(NoBlanks, {
        {"insight_id", Int64.Type},
        {"category", type text},
        {"headline", type text},
        {"detail", type text}
    }, "en-US")
in
    Typed
