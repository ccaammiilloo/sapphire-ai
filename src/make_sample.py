"""Create the small committed sample of the data (data/sample/).

The full synthetic dataset is rebuilt by src/run_pipeline.py and is not committed.
This script copies every small table as is and takes a seeded random sample of 500 rows
from the two large daily tables (data/raw/campaign_daily.csv and
data/powerbi/fact_campaign_daily.csv). Run it after the pipeline:

    python src/make_sample.py
"""
import shutil

import pandas as pd

from config import DATA_DIR, POWERBI_DIR, RAW_DIR, SEED

SAMPLE_DIR = DATA_DIR / "sample"
SAMPLE_ROWS = 500
SAMPLED = {"campaign_daily.csv": ["date", "campaign_key"],
           "fact_campaign_daily.csv": ["date_key", "campaign_key"]}


def main():
    for src_dir, name in [(RAW_DIR, "raw"), (POWERBI_DIR, "powerbi")]:
        out = SAMPLE_DIR / name
        out.mkdir(parents=True, exist_ok=True)
        for f in sorted(src_dir.glob("*.csv")):
            if f.name in SAMPLED:
                df = pd.read_csv(f)
                df = df.sample(n=SAMPLE_ROWS, random_state=SEED).sort_values(SAMPLED[f.name])
                df.to_csv(out / f.name, index=False)
                print(f"{name}/{f.name}: {SAMPLE_ROWS} of {len(pd.read_csv(f, usecols=[0])):,} rows (seeded sample)")
            else:
                shutil.copy(f, out / f.name)
                print(f"{name}/{f.name}: copied in full")


if __name__ == "__main__":
    main()
