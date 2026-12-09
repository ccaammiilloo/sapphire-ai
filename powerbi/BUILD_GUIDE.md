# Building the Power BI dashboard (about 60 to 90 minutes)

> Fast path: open `SapphireAI.pbip` in this folder (see `OPEN_ME.md`). It already contains the model and all seven
> pages. Use this guide only if the project does not open, or to rebuild or customize the report by hand.

You need Windows with Power BI Desktop (free from the Microsoft Store). The repo was built on Linux, where a
.pbix file cannot be authored, so this guide assembles it from the files in this folder.
Look at `docs/mockups/*.png` first to see the target design.

## 1. Prepare the data
1. Clone or copy the repo to Windows, for example `C:\Users\Camilo\sapphire-ai`.
2. The CSVs in `data/powerbi/` are already generated. To regenerate: `pip install -r requirements.txt` then `python src/run_pipeline.py`.

## 2. Theme
View > Themes > Browse for themes > `powerbi/sapphire_theme.json`.
Set the canvas to 16:9 (Format page > Canvas settings).

## 3. Load tables with Power Query
1. Home > Transform data. In Power Query: Home > Manage Parameters > New. Name `DataFolder`, type Text,
   current value `C:\Users\Camilo\sapphire-ai\data\powerbi\` (keep the trailing backslash).
2. For each file in `powerbi/power_query/` (except `00_DataFolder_parameter.m`): New Source > Blank Query >
   Advanced Editor > paste the script > rename the query to the file name without `.m`
   (for example `fact_campaign_daily`). Types are already set in each script.
3. Close & Apply. Fourteen tables should load (fact_campaign_daily has 17,130 rows).

Shortcut: Get data > Text/CSV works too, but you would set types by hand. The M scripts avoid that.

## 4. Model
1. Model view: create the relationships listed in `dashboard_spec.md` (Data model section). Power BI may
   autodetect some; delete any it creates between sim, forecast or alert tables and dim_channel.
2. Select dim_date > Table tools > Mark as date table > column `date`.
3. Sort `dim_date[month_name]` by `dim_date[month]`.
4. Hide key columns (`*_key`) and the raw numeric columns that have measures.

## 5. Parameters and helper tables
1. Modeling > New table: paste the `Scenario` DATATABLE from `dashboard_spec.md`.
2. Modeling > New parameter > Numeric range: `Monthly Budget` (0, 150000, step 1000, default 56000) and
   `Horizon Months` (3, 12, step 1, default 6). Keep "Add slicer to this page" checked when on the simulator page.
   Power BI creates the measures `[Monthly Budget Value]` and `[Horizon Months Value]` used by the WhatIf measures.
3. Home > Enter data: create an empty table named `_Measures` to hold all measures.

## 6. Measures
Open `powerbi/measures.dax`. Create each measure in `_Measures` (Modeling > New measure), one at a time,
and set its Display folder to the folder named in the comment. Set formats as listed in the spec.
Tip: Tabular Editor (free version 2) can paste many measures at once if you prefer.

## 7. Pages
Build the seven pages in `dashboard_spec.md`: Executive Overview, Product Comparison, Campaign Performance,
Investment Simulator, Forecast, Alerts, AI Insights. Match the previews in `docs/mockups/`.

## 8. Check the numbers
With no filters, the cards should show about: Net Revenue $5.01M, Ad Spend $1.54M, ROAS 3.25x, ROI 87%.
Recommended product Luxury Replacement Lenses at $56,000 per month; Base scenario ROI P50 145%.
Latest alert week Nov 16, 2026 with 6 alerts.

## 9. Save and publish
Save as `powerbi/Sapphire_AI_Dashboard.pbix` (or File > Save as > Power BI project `.pbip` for clean Git diffs).
Optional: Publish to Power BI Service and add the link to the README.

Note: a PBIP/TMDL semantic model folder was not generated in this repo because it could not be validated
without Power BI Desktop. Saving as .pbip from Desktop after step 9 gives you that format for GitHub.
