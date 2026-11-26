# Sapphire AI en Power BI: cómo abrirlo

Datos simulados con fines de demostración. No son resultados reales de Sapphire Magazine.

1. Descomprime el zip en `C:\` para que quede `C:\SapphireAI\` (con `SapphireAI.pbip` y la carpeta `data\powerbi\` adentro).
2. Abre `SapphireAI.pbip` con Power BI Desktop actualizado (Microsoft Store o versión reciente). Si Desktop pide activar la vista previa "Power BI Project (.pbip)", actívala en Archivo > Opciones > Características en versión preliminar y vuelve a abrir.
3. Si lo descomprimiste en otra carpeta: Inicio > Transformar datos > Editar parámetros, y pon en `DataFolder` la ruta de tu carpeta `data\powerbi\` terminada en `\` (ejemplo `D:\Proyectos\SapphireAI\data\powerbi\`).
4. Inicio > Actualizar. Se cargan las 14 tablas y se llenan las 7 páginas: Executive Overview, Product Comparison, Campaign Performance, Investment Simulator, Forecast, Alerts y AI Insights.
5. Archivo > Guardar (sigue como .pbip) o Archivo > Guardar como > .pbix si quieres un solo archivo para compartir.

Si alguna página no abre bien, `BUILD_GUIDE.md` explica cómo armarla a mano con `measures.dax`, `power_query\` y `dashboard_spec.md`.
