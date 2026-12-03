"""Inventory current primary assets; never refresh frozen appendix manifests."""
from pathlib import Path
import csv
import hashlib
ROOT=Path(__file__).resolve().parents[1]
def main():
    rows=[]
    for p in sorted(ROOT.rglob("*")):
        relative=p.relative_to(ROOT)
        if not p.is_file() or any(x in relative.parts for x in ["appendix","__pycache__"]) or p.name in [".DS_Store","SOURCE_MANIFEST.csv"]:continue
        role={"input":"immutable_input","code":"code","config":"configuration","docs":"specification","output":"primary_daily_output","Cumulative FD Variants":"current_cumulative","Quote Date Alignment":"source_quote_audit"}.get(relative.parts[0],"current_document")
        rows.append({"path":str(relative),"sha256":hashlib.sha256(p.read_bytes()).hexdigest(),"role":role})
    for relative in ["../AGENTS.md","../docs/fd_primary_consolidation_handoff.md","../report/code/artifact_identity.py","../tests/test_primary_fd.py","../tests/run_contract_checks.py"]:
        p=ROOT/relative;rows.append({"path":relative,"sha256":hashlib.sha256(p.read_bytes()).hexdigest(),"role":"current_project_contract"})
    with (ROOT/"SOURCE_MANIFEST.csv").open("w",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=["path","sha256","role"]);writer.writeheader();writer.writerows(rows)
    print({"current_inventory_records":len(rows),"appendix_manifests_modified":False})
if __name__=="__main__":main()
