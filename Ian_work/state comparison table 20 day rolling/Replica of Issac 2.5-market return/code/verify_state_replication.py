"""Independently verify the saved state replication without re-estimating primary outputs."""
from pathlib import Path
import sys
BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE.parent / "report/code"))
from verify_state_replication import verify
from state_replication import json_write
if __name__ == "__main__":
    result=verify(BASE)
    json_write(BASE / "output/independent_validation.json",result)
    print({"passed":result["passed"],"protected_files_unchanged":result["protected_files_unchanged"]})
