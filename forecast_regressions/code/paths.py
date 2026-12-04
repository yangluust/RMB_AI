"""Paths for the S3 replication package. Ian_work is not written."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "raw_data"
CLEAN = ROOT / "cleaned_data"
RESULT = ROOT / "regression_result"
PUBLISHED = Path(r"D:\RMB_AI\Ian_work")
