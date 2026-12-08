# Sapphire AI in Power BI: how to open it

Simulated data for demonstration purposes. These are not real Sapphire Magazine results.

1. Unzip the file to `C:\` so you have `C:\SapphireAI\` (with `SapphireAI.pbip` and the `data\powerbi\` folder inside).
2. Open `SapphireAI.pbip` with an updated Power BI Desktop (Microsoft Store or a recent version). If Desktop asks you to enable the preview feature "Power BI Project (.pbip)", turn it on under File > Options > Preview features and open the file again.
3. If you unzipped it to a different folder: Home > Transform data > Edit parameters, and set `DataFolder` to the path of your `data\powerbi\` folder, ending in `\` (for example `D:\Projects\SapphireAI\data\powerbi\`).
4. Home > Refresh. The 14 tables load and the 7 pages fill in: Executive Overview, Product Comparison, Campaign Performance, Investment Simulator, Forecast, Alerts, and AI Insights.
5. File > Save (it stays as a .pbip) or File > Save As > .pbix if you want a single file to share.

If a page does not open correctly, `BUILD_GUIDE.md` explains how to build it by hand with `measures.dax`, `power_query\`, and `dashboard_spec.md`.
