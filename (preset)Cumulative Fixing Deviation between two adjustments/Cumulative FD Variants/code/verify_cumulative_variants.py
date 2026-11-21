"""Compatibility command for the current single-primary pipeline; older versions are retired."""
from pathlib import Path
import runpy
if __name__ == "__main__":
    runpy.run_path(str(Path(__file__).resolve().parents[2] / "code/verify_primary_fd.py"),run_name="__main__")
