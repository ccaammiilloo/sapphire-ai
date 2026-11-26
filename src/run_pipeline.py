"""Run the whole Sapphire AI pipeline in order (alerts in dry run mode)."""
import subprocess
import sys
from pathlib import Path

STEPS = ["generate_data.py", "build_warehouse.py", "simulate.py", "forecast.py",
         "alerts.py", "export_powerbi.py", "gen_powerquery.py", "build_pbip.py",
         "render_previews.py"]

if __name__ == "__main__":
    here = Path(__file__).parent
    for step in STEPS:
        print(f"\n=== {step} ===", flush=True)
        subprocess.run([sys.executable, str(here / step)], check=True, cwd=here)
    print("\nPipeline finished. Launch the app with:  streamlit run app/streamlit_app.py")
