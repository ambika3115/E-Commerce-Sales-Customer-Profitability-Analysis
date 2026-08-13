"""
run_pipeline.py
-----------------
Runs the entire project end-to-end in order:
1. Generate synthetic data
2. Clean & merge into master table
3. SQL KPI analysis (SQLite)
4. Python EDA / KPI / trend charts
5. Customer segmentation (RFM + KMeans)
6. Export Power BI-ready files

Usage:
    python run_pipeline.py
"""

import subprocess
import sys
from pathlib import Path

SCRIPTS = [
    "scripts/01_generate_data.py",
    "scripts/02_data_cleaning.py",
    "scripts/03_sql_analysis.py",
    "scripts/04_eda_kpi_analysis.py",
    "scripts/05_customer_segmentation.py",
    "scripts/06_export_powerbi.py",
]

BASE_DIR = Path(__file__).resolve().parent

for script in SCRIPTS:
    print(f"\n{'=' * 70}\nRUNNING: {script}\n{'=' * 70}")
    result = subprocess.run([sys.executable, str(BASE_DIR / script)])
    if result.returncode != 0:
        print(f"\nPipeline stopped: {script} failed.")
        sys.exit(1)

print("\nPipeline complete. Check the 'outputs/' folder for results,")
print("and 'outputs/powerbi/' for the files to load into Power BI.")
