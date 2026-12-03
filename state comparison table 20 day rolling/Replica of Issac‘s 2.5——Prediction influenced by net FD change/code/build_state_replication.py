"""Build and validate this state replication; shared implementation is in report/code."""
from pathlib import Path
import sys
BASE = Path(__file__).resolve().parents[1]
ROOT = BASE.parent
sys.path.insert(0, str(ROOT / "report/code"))
from state_replication import main
if __name__ == "__main__":
    main(default_config=BASE / "config/state_replication.json")
