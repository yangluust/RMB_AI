"""Shared Step 1 revision definition for downstream Replica analyses."""
from pathlib import Path
import pandas as pd

KEY = ["date", "company", "target_id"]
AUDIT_COLUMNS = KEY + ["eligible", "revision_event_audited", "revision_bp_audited", "first_report_on_panel_day", "lag_recovered"]

def apply_corrected_revision_definition(panel: pd.DataFrame, *, audit_path: Path) -> tuple[pd.DataFrame, dict[str, int]]:
    audit = pd.read_csv(audit_path, usecols=AUDIT_COLUMNS, low_memory=False)
    audit["date"] = pd.to_datetime(audit["date"], errors="raise")
    if audit.duplicated(KEY).any():
        raise ValueError("Step 1 audit key is not unique")
    if panel.duplicated(KEY).any():
        raise ValueError("Replica panel key is not unique")
    out = panel.merge(audit, on=KEY, how="left", validate="one_to_one", suffixes=("", "_step1"))
    if out["eligible"].isna().any():
        raise ValueError("Replica panel has rows missing from Step 1 audit")
    if out["eligible"].astype(bool).sum() + (~out["eligible"].astype(bool)).sum() != len(out):
        raise ValueError("Invalid Step 1 eligibility flags")
    valid = out["eligible"].astype(bool)
    out = out.loc[valid].copy()
    out["revision_event_source"] = out["revision_event"]
    out["revision_event"] = out["revision_event_audited"].astype("int8")
    out["revision_bp_step1"] = out["revision_bp_audited"]
    changed = int(out["revision_event_source"].ne(out["revision_event"]).sum())
    return out, {
        "input_rows": int(len(audit)),
        "valid_prior_rows": int(valid.sum()),
        "excluded_first_or_missing_prior_rows": int((~valid).sum()),
        "source_revision_events": int(out["revision_event_source"].sum()),
        "corrected_revision_events": int(out["revision_event"].sum()),
        "event_flags_changed": changed,
        "warmup_rows_retained": int(out["lag_recovered"].astype(bool).sum()),
    }
