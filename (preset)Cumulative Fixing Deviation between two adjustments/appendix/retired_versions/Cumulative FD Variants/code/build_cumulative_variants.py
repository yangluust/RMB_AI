"""Construct four isolated FD panels with the unchanged shared accumulator."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import platform
import sys

import numpy as np
import pandas as pd

BASE = Path(__file__).resolve().parents[1]
PROJECT = BASE.parents[1]
OUT = BASE / "output"
HANDOFF = PROJECT / "docs/fd_cumulative_variants_handoff.md"
CONFIG = BASE / "config/cumulative_variants.json"
KEYS = ["date", "company", "target_id"]

DEFINITIONS = {
    "fixing_date": ("Canonical central-bank fixing date.", "date"),
    "fixing_day_index": ("Zero-based position on the inherited fixing calendar.", "fixing-day index"),
    "actual_fixing_usdcny": ("Observed central-bank fixing, inherited from the canonical panel.", "RMB per USD"),
    "is_within_daily_source_coverage": ("Date appears in the protected interpolation daily calendar.", "boolean"),
    "daily_fd_log": ("Signed daily log fixing deviation; unavailable dates remain missing.", "log units"),
    "daily_fd_bp": ("Signed daily fixing deviation in basis points.", "bp"),
    "fd_origin": ("Original rolling residual, in-sample warm-up residual, level interpolation, or unavailable.", "category"),
    "is_in_sample_warmup": ("Daily FD is an in-sample warm-up or authorized short-segment residual.", "boolean"),
    "is_short_segment_fill": ("Daily FD is the explicitly authorized 28-observation R1 in-sample residual.", "boolean"),
    "is_interpolated": ("Daily FD comes from the protected CPR-level interpolation supplement.", "boolean"),
    "information_available_fixing_date": ("Earliest fixing date at which all information used for this daily value is available.", "date"),
    "missing_reason": ("Inherited gap reason; dates before daily-source coverage are marked explicitly.", "category"),
    "date": ("Institution/target observation date.", "date"),
    "company": ("Inherited institution identifier/label.", "identifier"),
    "target_id": ("Inherited forecast-target identifier; not the observation date.", "identifier"),
    "horizon_fixing_days": ("Inherited remaining fixing-day forecast horizon.", "fixing days"),
    "revision_event": ("Inherited packaged numerical-revision indicator; not reclassified here.", "0/1"),
    "previous_forecast_reset_date": ("Inherited previous institution/target forecast-reset date.", "date"),
    "previous_forecast_reset_fixing_day_index": ("Canonical index of the previous forecast reset; missing if undefined.", "fixing-day index"),
    "interval_id": ("Stable identifier built from the previous reset index and current observation index.", "identifier"),
    "interval_end_fixing_date": ("Previous canonical fixing date, the final included date.", "date"),
    "interval_expected_days": ("Number of required fixing days strictly after reset and before observation.", "fixing days"),
    "interval_observed_days": ("Required daily FD values available in this treatment.", "fixing days"),
    "interval_missing_days": ("Required daily FD values unavailable in this treatment.", "fixing days"),
    "interval_is_complete": ("Inherited whole-interval availability including reset and first-residual rules.", "0/1"),
    "interval_availability_status": ("Complete, no previous reset, before first daily FD, or missing daily FD.", "category"),
    "interval_in_sample_warmup_days": ("Included available daily in-sample warm-up residuals, even in incomplete intervals.", "fixing days"),
    "interval_interpolated_days": ("Included interpolated daily points, even in incomplete intervals.", "fixing days"),
    "interval_short_segment_filled_days": ("Included authorized short-segment residuals; a subset of in-sample days.", "fixing days"),
    "interval_contains_ex_post_components": ("Known included warm-up residuals or interpolated points; missing without a reset.", "boolean"),
    "interval_information_available_fixing_date": ("Latest component information date for a complete interval; empty intervals use the end date.", "date"),
    "uses_information_after_interval_end": ("A complete interval uses information dated after its last included fixing; missing for incomplete intervals.", "boolean"),
    "daily_treatment": ("non_interpolated or interpolated; both have the same in-sample warm-up policy.", "category"),
    "accumulation": ("net or daily_absolute; the latter takes daily absolute values before summation.", "category"),
    "cumulative_fd_log": ("Whole-interval signed sum or daily-absolute sum, selected by accumulation.", "log units"),
    "cumulative_fd_bp": ("Selected cumulative measure in basis points.", "bp"),
}
BOOLEAN_FIELDS = {k for k, (_, unit) in DEFINITIONS.items() if unit == "boolean"}
STRING_FIELDS = {k for k, (_, unit) in DEFINITIONS.items() if unit in {"date", "identifier", "category"}}


def sha(path: Path) -> str:
    h = sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def save_json(*, path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n")


def read_table(*, path: Path) -> pd.DataFrame:
    return pd.read_csv(path, low_memory=False, float_precision="round_trip",
                       dtype={**{name: "string" for name in STRING_FIELDS},
                              **{name: "boolean" for name in BOOLEAN_FIELDS}})


def load_inputs(*, config: dict) -> dict[str, Path]:
    paths = {}
    for name, identity in config["inputs"].items():
        path = PROJECT / identity["path"]
        if not path.is_file() or sha(path) != identity["sha256"]:
            raise ValueError(f"Missing or changed protected input: {name}")
        paths[name] = path
    if config["daily_treatments"] != ["non_interpolated", "interpolated"] or config["accumulations"] != ["net", "daily_absolute"]:
        raise ValueError("Unexpected variant map")
    if config["bp_per_log_unit"] != 10000 or not config["no_daily_refit"] or not config["no_regression_refit"]:
        raise ValueError("This adapter must preserve the inherited bp conversion and estimation scope")
    primary = json.loads(paths["daily_primary_selection"].read_text())
    if primary["active_primary_versions"] != ["in_sample_filled"]:
        raise ValueError("The retired unfilled warm-up series is not an active treatment")
    base_meta = json.loads(paths["base_daily_metadata"].read_text())
    if base_meta["output_hashes"]["daily_residuals.csv"] != sha(paths["base_daily"]):
        raise ValueError("Base daily run identity does not match")
    imeta = json.loads(paths["interpolation_metadata"].read_text())
    identity_key = config.get("interpolated_daily_output_identity_key", "output/daily_fd_interpolated.csv")
    if imeta["output_sha256"][identity_key] != sha(paths["interpolated_daily"]):
        raise ValueError("Interpolation run identity does not match")
    if json.loads(paths["interpolation_validation"].read_text())["status"] != "passed":
        raise ValueError("The interpolation input has no passed independent validation")
    return paths


def load_shared(*, path: Path):
    spec = importlib.util.spec_from_file_location("active_fd_shared_constructor", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def prepare_daily_views(*, paths: dict[str, Path], base_config: dict) -> dict[str, pd.DataFrame]:
    source = pd.read_csv(paths["canonical_panel"], usecols=["date", "fixing_day_index", "central_parity_usdcny", "horizon_fixing_days"], float_precision="round_trip")
    source = source.loc[source.horizon_fixing_days.le(base_config["max_horizon_fixing_days"])]
    calendar = source[["date", "fixing_day_index", "central_parity_usdcny"]].drop_duplicates().sort_values("fixing_day_index")
    if not calendar.date.is_unique or not calendar.fixing_day_index.is_unique or not np.array_equal(calendar.fixing_day_index, np.arange(len(calendar))):
        raise ValueError("Canonical fixing calendar is inconsistent or noncontiguous")
    calendar = calendar.rename(columns={"date": "fixing_date", "central_parity_usdcny": "actual_fixing_usdcny"}).reset_index(drop=True)
    original = pd.read_csv(paths["base_daily"], float_precision="round_trip").set_index("fixing_date")
    interp = pd.read_csv(paths["interpolated_daily"], float_precision="round_trip").set_index("fixing_date")
    if not original.index.is_unique or not interp.index.is_unique or not set(interp.index).issubset(set(calendar.fixing_date)):
        raise ValueError("Daily keys are duplicated or outside the canonical calendar")
    for field, upstream in [("daily_fd_log_base", "market_residual_fd_log"), ("daily_fd_bp_base", "market_residual_fd_bp")]:
        if not np.array_equal(interp.loc[original.index, field].to_numpy(), original[upstream].to_numpy()):
            raise ValueError("The interpolation input changed existing base daily FD")
    views = {}
    for treatment in ["non_interpolated", "interpolated"]:
        table = calendar.copy()
        dates = table.fixing_date
        table["is_within_daily_source_coverage"] = dates.isin(interp.index)
        if treatment == "non_interpolated":
            table["daily_fd_log"] = dates.map(original.market_residual_fd_log)
            table["daily_fd_bp"] = dates.map(original.market_residual_fd_bp)
            table["fd_origin"] = dates.map(original.residual_origin).fillna("unavailable")
            table["information_available_fixing_date"] = dates.map(original.residual_available_fixing_date)
            table["is_interpolated"] = False
            reason = dates.map(interp.missing_reason_before)
        else:
            table["daily_fd_log"] = dates.map(interp.daily_fd_log)
            table["daily_fd_bp"] = dates.map(interp.daily_fd_bp)
            table["fd_origin"] = dates.map(interp.fd_origin).fillna("unavailable")
            table["information_available_fixing_date"] = dates.map(interp.information_available_fixing_date)
            table["is_interpolated"] = dates.map(interp.is_interpolated).fillna(False).astype(bool)
            reason = dates.map(interp.missing_reason_before)
        table["is_in_sample_warmup"] = table.fd_origin.isin(["in_sample_warmup", "in_sample_short_segment"])
        table["is_short_segment_fill"] = table.fd_origin.eq("in_sample_short_segment")
        table["missing_reason"] = reason.where(table.daily_fd_log.isna())
        table.loc[~table.is_within_daily_source_coverage, "missing_reason"] = "outside_daily_source_coverage"
        table["daily_treatment"] = treatment
        valid = table.daily_fd_log.notna()
        if table.loc[valid, "information_available_fixing_date"].isna().any():
            raise ValueError("An available daily value has no information date")
        np.testing.assert_allclose(table.loc[valid, "daily_fd_bp"], 10000 * table.loc[valid, "daily_fd_log"], rtol=0, atol=1e-8)
        views[treatment] = table
    return views


def interval_identifier(*, current: int, reset: float) -> str:
    return f"reset_{int(reset) if np.isfinite(reset) else 'undefined'}_observation_{current}"


def interval_annotations(*, panel: pd.DataFrame, daily: pd.DataFrame) -> pd.DataFrame:
    names = ["interval_id", "date", "fixing_day_index", "previous_forecast_reset_fixing_day_index", "previous_forecast_reset_date", "interval_expected_days", "interval_observed_days", "interval_missing_days", "interval_is_complete"]
    intervals = panel[names].drop_duplicates().reset_index(drop=True)
    if not intervals.interval_id.is_unique:
        raise ValueError("Interval metadata conflict")
    dates = daily.fixing_date.to_numpy()
    info = pd.to_datetime(daily.information_available_fixing_date, errors="coerce").to_numpy(dtype="datetime64[ns]")
    warmup = daily.is_in_sample_warmup.to_numpy(bool)
    interpolated = daily.is_interpolated.to_numpy(bool)
    short_segment = daily.is_short_segment_fill.to_numpy(bool)
    records = []
    first = int(daily.loc[daily.daily_fd_log.notna(), "fixing_day_index"].min())
    for row in intervals.itertuples(index=False):
        current = int(row.fixing_day_index)
        reset = row.previous_forecast_reset_fixing_day_index
        end = str(dates[current - 1]) if current > 0 else None
        if pd.isna(reset):
            records.append({"interval_end_fixing_date": end, "interval_availability_status": "no_previous_reset", "interval_in_sample_warmup_days": None, "interval_interpolated_days": None, "interval_short_segment_filled_days": None, "interval_contains_ex_post_components": None, "interval_information_available_fixing_date": None, "uses_information_after_interval_end": None})
            continue
        reset = int(reset)
        if reset < 0 or reset >= current:
            raise ValueError("Reset must be a preceding canonical fixing date")
        component_info = info[reset + 1:current]
        component_info = component_info[~np.isnat(component_info)]
        n_warmup = int(warmup[reset + 1:current].sum())
        n_interpolated = int(interpolated[reset + 1:current].sum())
        complete = bool(row.interval_is_complete)
        latest = (np.datetime_as_string(component_info.max(), unit="D") if len(component_info) else end) if complete else None
        status = "complete" if complete else ("before_first_daily_fd" if current < first else "missing_daily_fd")
        records.append({"interval_end_fixing_date": end, "interval_availability_status": status, "interval_in_sample_warmup_days": n_warmup, "interval_interpolated_days": n_interpolated, "interval_short_segment_filled_days": int(short_segment[reset + 1:current].sum()), "interval_contains_ex_post_components": n_warmup + n_interpolated > 0, "interval_information_available_fixing_date": latest, "uses_information_after_interval_end": latest > end if complete else None})
    annotations = pd.DataFrame(records)
    for field in ["interval_in_sample_warmup_days", "interval_interpolated_days", "interval_short_segment_filled_days"]:
        annotations[field] = pd.array(annotations[field], dtype="Int64")
    for field in ["interval_contains_ex_post_components", "uses_information_after_interval_end"]:
        annotations[field] = pd.array(annotations[field], dtype="boolean")
    return pd.concat([intervals, annotations], axis=1)


def make_panel(*, shared, daily: pd.DataFrame, base_config: dict, treatment: str, accumulation: str) -> pd.DataFrame:
    available = daily.loc[daily.daily_fd_log.notna(), ["fixing_date", "daily_fd_log"]].copy()
    available.fixing_date = pd.to_datetime(available.fixing_date)
    available = available.rename(columns={"daily_fd_log": "market_residual_fd_log"})
    if accumulation == "daily_absolute":
        available.market_residual_fd_log = available.market_residual_fd_log.abs()
    inherited, _, _ = shared.construct_cumulative(daily=available, config=base_config, write_outputs=False)
    renames = {
        "market_residual_interval_expected_days_tm1": "interval_expected_days",
        "market_residual_interval_observed_days_tm1": "interval_observed_days",
        "market_residual_interval_missing_days_tm1": "interval_missing_days",
        "Z_FD_market_residual_interval_complete_tm1": "interval_is_complete",
        "Z_FD_market_residual_strict_tm1_log": "cumulative_fd_log",
        "Z_FD_market_residual_strict_tm1_bp": "cumulative_fd_bp",
    }
    columns = KEYS + ["fixing_day_index", "previous_forecast_reset_date", "previous_forecast_reset_fixing_day_index", "horizon_fixing_days", "revision_event"] + list(renames)
    panel = inherited[columns].rename(columns=renames).copy()
    del inherited
    for field in ["date", "previous_forecast_reset_date"]:
        panel[field] = panel[field].dt.strftime("%Y-%m-%d")
    panel["interval_id"] = [interval_identifier(current=int(c), reset=r) for c, r in zip(panel.fixing_day_index, panel.previous_forecast_reset_fixing_day_index)]
    panel["daily_treatment"] = treatment
    panel["accumulation"] = accumulation
    return panel


def direct_interval_values(*, values: np.ndarray, reset: int | None, current: int, first_available: int) -> tuple[float, float]:
    """Independent direct sums used by verification and hand-computable tests."""
    if reset is None or current < first_available:
        return np.nan, np.nan
    included = values[reset + 1:current]
    if not np.isfinite(included).all():
        return np.nan, np.nan
    return float(np.sum(included)), float(np.sum(np.abs(included)))


def export_table(*, table: pd.DataFrame, name: str) -> Path:
    path = OUT / name
    path.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(path, index=False, compression={"method": "gzip", "mtime": 0} if name.endswith(".gz") else None)
    return path


def generate_codebook(*, table_paths: dict[str, Path]) -> pd.DataFrame:
    records = []
    for name, path in table_paths.items():
        table = read_table(path=path)
        for field in table:
            description, unit = DEFINITIONS[field]
            series = table[field]
            rec = {"table": name, "field": field, "definition": description, "unit": unit, "dtype": str(series.dtype), "rows": len(series), "missing": int(series.isna().sum()), "unique": int(series.nunique())}
            numeric = pd.api.types.is_numeric_dtype(series) and not pd.api.types.is_bool_dtype(series)
            for stat in ["min", "max", "mean", "std"]:
                rec[stat] = float(getattr(series, stat)()) if numeric and series.notna().any() else None
            records.append(rec)
    return pd.DataFrame(records)


def verify_protection() -> int:
    protection = json.loads((OUT / "audit/protection_before.json").read_text())
    config = json.loads(CONFIG.read_text())
    registry_name = config.get("authorized_document_update_registry")
    registry = json.loads((PROJECT / registry_name).read_text())["updates"] if registry_name else {}
    failures, approved = [], 0
    for name, expected in protection["protected_files"].items():
        path = PROJECT / name
        if path.is_file() and sha(path) == expected:
            continue
        # Current daily-entry documentation can be updated by the later user
        # instruction only with its unchanged original archived explicitly.
        record = registry.get(name)
        if name != str((BASE.parent / "DAILY_FD.md").relative_to(PROJECT)) or not record:
            failures.append(name); continue
        snapshot = PROJECT / record["snapshot_path"]
        if record["before_sha256"] != expected or not snapshot.is_file() or sha(snapshot) != expected or not path.is_file() or sha(path) != record["after_sha256"]:
            failures.append(name); continue
        approved += 1
    if failures:
        raise ValueError(f"Existing content changed: {failures[:5]}")
    return len(protection["protected_files"]) - approved


def refresh_manifest(*, paths: dict[str, Path]) -> None:
    records = []
    for name, path in sorted(paths.items()):
        records.append({"path": str(path.relative_to(PROJECT)), "path_base": "project_root", "role": "protected_input", "identity": name, "bytes": path.stat().st_size, "sha256": sha(path)})
    for path in sorted(BASE.rglob("*")):
        if not path.is_file() or path.name == "SOURCE_MANIFEST.csv" or "__pycache__" in path.parts:
            continue
        records.append({"path": str(path.relative_to(PROJECT)), "path_base": "project_root", "role": "generated_result" if OUT in path.parents else "implementation_or_specification", "identity": str(path.relative_to(BASE)), "bytes": path.stat().st_size, "sha256": sha(path)})
    if HANDOFF.exists():
        records.append({"path": str(HANDOFF.relative_to(PROJECT)), "path_base": "project_root", "role": "current_handoff", "identity": "current_project_handoff", "bytes": HANDOFF.stat().st_size, "sha256": sha(HANDOFF)})
    pd.DataFrame(records).to_csv(BASE / "SOURCE_MANIFEST.csv", index=False)


def generate_reports() -> None:
    results = json.loads((OUT / "results.json").read_text())
    validation = json.loads((OUT / "independent_validation.json").read_text())
    rows = []
    for variant in results["variants"]:
        label = "Non-interpolated" if variant["daily_treatment"] == "non_interpolated" else "Interpolated"
        metric = "Net" if variant["accumulation"] == "net" else "Daily absolute"
        link = f"[CSV](output/{variant['daily_treatment']}/{variant['accumulation']}/cumulative_fd_panel.csv.gz)"
        rows.append(f"| {label} | {metric} | {variant['available_panel_rows']:,} | {variant['available_inherited_revision_rows']:,} | {link} |")
    body = "\n".join([
        "# Cumulative fixing deviation: four variants", "",
        "All four variants are implemented. Both daily treatments use the same in-sample warm-up residual filled base. The retired unfilled warm-up series is not used.", "",
        f"Independent numerical verification: **{validation['status']}**. The upstream daily input includes the authorized 28-observation R1 fit. No forecast-behavior regression was refit.", "",
        "| Daily treatment | Accumulation | Available panel rows | Available inherited revision rows | Export |",
        "| --- | --- | ---: | ---: | --- |", *rows, "",
        f"Each panel contains all {results['panel_rows']:,} observations under the inherited maximum horizon of {results['max_horizon_fixing_days']} fixing days, including nonrevision rows. Revision counts use the inherited packaged indicator and are not regression sample counts.", "",
        "## Meaning of the two sums", "",
        "Net sums signed daily fixing deviation (FD), allowing cancellation. Daily absolute sums the absolute FD of each day before adding. For +3 bp and -3 bp, these are 0 bp and 6 bp respectively. Basis points (bp) equal 10,000 times the log measure.", "",
        "Both use the previous forecast reset < fixing date <= the observation's previous fixing day. A missing required daily FD makes both sums unavailable. Missing days are never treated as zeros.", "",
        f"Within the daily source coverage ({results['daily_source_start']} to {results['daily_source_end']}), the non-interpolated treatment has {results['daily']['non_interpolated']['available_dates']:,} available daily values and {results['daily']['non_interpolated']['missing_dates']:,} gaps. The interpolated treatment has {results['daily']['interpolated']['available_dates']:,} available values and {results['daily']['interpolated']['missing_dates']:,} gaps. Interpolation adds {results['daily']['interpolated']['interpolated_dates']} flagged dates; it does not restore raw basket quotes.", "",
        f"Interpolation makes cumulative FD available for {results['newly_available_panel_rows']:,} additional panel rows and {results['newly_available_inherited_revision_rows']:,} additional inherited revision rows. Rows already complete without interpolation have unchanged sums.", "",
        f"Both daily treatments include {results['daily']['non_interpolated']['short_segment_filled_dates']} marked short-segment in-sample residuals. `interval_short_segment_filled_days` records their count in each cumulative interval. The intercept makes their whole-segment signed sum approximately zero mechanically; their daily-absolute sum can be positive. See the [short-segment fit](../Short%20Segment%20FD%20Filling/README.md).", "",
        "## Provenance and use", "",
        "Every panel records included warm-up residuals, interpolated-point counts, completeness, and the latest component information date. Warm-up fitting and two-sided interpolation can use later information. These are retrospective constructed series; the flags preserve that distinction.", "",
        "`cumulative_fd_log` and `cumulative_fd_bp` are the selected measure. `daily_treatment` and `accumulation` identify the variant. Join a panel to the protected forecast panel using `(date, company, target_id)`. `interval_id` links to the treatment's interval ledger. The exports are derived analysis views, not raw or cleaned primitive facts.", "",
        "Daily views, interval ledgers, actual-data codebook, results, runtime identities and validation are under `output/`. The former four current exports and recipes have exact before-change snapshots under `Short Segment FD Filling/output/audit/before_change/`. Earlier original cumulative inputs and regression outputs retain their original content. No existing regression input was replaced.", "",
        "## Rebuild", "",
        "Use the environment recorded in `output/run_metadata.json`. From this folder:", "",
        "```sh", "python code/build_cumulative_variants.py --config config/cumulative_variants.json", "python code/verify_cumulative_variants.py", "python -m unittest discover -s tests", "```", "",
        "The observed dependency versions are declared in `pyproject.toml`; a resolved lock and Git checkout are not available. See `docs/specification.md` for the transformation contract and `SOURCE_MANIFEST.csv` for identities.", "",
    ])
    (BASE / "README.md").write_text(body)
    handoff_rows = [line.rsplit("|", 2)[0] + " |" for line in rows]
    HANDOFF.write_text("\n".join([
        "# Current cumulative FD variant handoff — 2026-10-08", "",
        "The current user request is implemented in `(preset)Cumulative Fixing Deviation between two adjustments/Cumulative FD Variants/`. This is the current handoff for the four newly authorized cumulative constructions. Earlier meeting/daily-stage handoffs describe their respective historical execution scopes.", "",
        f"Independent validation: **{validation['status']}**. Primary result identity and counts: module `output/results.json`.", "",
        "| Daily treatment | Accumulation | Available panel rows | Available inherited revision rows |",
        "| --- | --- | ---: | ---: |", *handoff_rows, "",
        "Both daily treatments retain the selected in-sample warm-up residual fill and the authorized 28-observation R1 short-segment residuals. They differ only in whether the protected daily CPR-level interpolation supplement is used. No retired unfilled warm-up daily version is reactivated.", "",
        "The inherited fixing-calendar interval is strictly after the previous forecast reset through the observation's previous fixing day. Net means signed sum; daily absolute means absolute value before summation. Any required daily gap makes both unavailable.", "",
        "The four current cumulative outputs are rebuilt using the two updated daily treatments. Their previous content and recipes are preserved byte-for-byte under Short Segment FD Filling/output/audit/before_change/. Earlier daily inputs, original historical cumulative panels and forecast-behavior regressions are unchanged. Short-segment, warm-up and interpolation provenance, information dates and missingness remain explicit. No market quotes are recovered and no forecast-behavior regression is rerun.", "",
        "The whole short segment has mechanically approximately zero net residual due to the intercept. Partial intervals can have nonzero net sums, and the daily-absolute cumulative sum differs. Short-segment fill counts are stored per interval.", "",
        "Run the module builder, independent verifier and interval tests with the recorded environment. Project contract checks and historical daily-selection checks are separate validation steps. See the module's validation records for actually executed checks.", "",
    ]))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, default=CONFIG)
    args = parser.parse_args()
    config_path = args.config.resolve()
    config = json.loads(config_path.read_text())
    paths = load_inputs(config=config)
    base_config = json.loads(paths["base_config"].read_text())
    shared = load_shared(path=paths["shared_constructor"])
    if shared.PANEL != paths["canonical_panel"]:
        raise ValueError("Shared constructor references a different panel")
    protected = verify_protection()
    save_json(path=OUT / "independent_validation.json", value={"status": "pending", "reason": "Builder executed; independent verification must run next."})
    daily_views = prepare_daily_views(paths=paths, base_config=base_config)
    table_paths, variants, daily_stats, panels = {}, [], {}, {}
    for treatment, daily in daily_views.items():
        table_paths[f"{treatment}/daily_fd"] = export_table(table=daily, name=f"{treatment}/daily_fd.csv")
        covered = daily.loc[daily.is_within_daily_source_coverage]
        daily_stats[treatment] = {"covered_dates": len(covered), "available_dates": int(covered.daily_fd_log.notna().sum()), "missing_dates": int(covered.daily_fd_log.isna().sum()), "in_sample_warmup_dates": int(covered.is_in_sample_warmup.sum()), "short_segment_filled_dates": int(covered.is_short_segment_fill.sum()), "interpolated_dates": int(covered.is_interpolated.sum())}
        ledger = None
        for accumulation in config["accumulations"]:
            panel = make_panel(shared=shared, daily=daily, base_config=base_config, treatment=treatment, accumulation=accumulation)
            if ledger is None:
                ledger = interval_annotations(panel=panel, daily=daily)
                ledger["daily_treatment"] = treatment
                table_paths[f"{treatment}/interval_ledger"] = export_table(table=ledger, name=f"{treatment}/interval_ledger.csv.gz")
            additions = [field for field in ledger if field not in panel]
            panel = panel.merge(ledger[["interval_id"] + additions], on="interval_id", how="left", validate="many_to_one", sort=False)
            table_paths[f"{treatment}/{accumulation}/cumulative_fd_panel"] = export_table(table=panel, name=f"{treatment}/{accumulation}/cumulative_fd_panel.csv.gz")
            complete = panel.cumulative_fd_log.notna()
            variants.append({"daily_treatment": treatment, "accumulation": accumulation, "panel_rows": len(panel), "available_panel_rows": int(complete.sum()), "unavailable_panel_rows": int((~complete).sum()), "inherited_revision_rows": int(panel.revision_event.eq(1).sum()), "available_inherited_revision_rows": int((complete & panel.revision_event.eq(1)).sum()), "complete_unique_intervals": int(ledger.interval_is_complete.sum()), "total_unique_intervals": len(ledger), "available_rows_containing_warmup": int((complete & panel.interval_in_sample_warmup_days.gt(0)).sum()), "available_rows_containing_interpolation": int((complete & panel.interval_interpolated_days.gt(0)).sum())})
            panels[(treatment, accumulation)] = panel
            print(json.dumps({"built": f"{treatment}/{accumulation}", "available_panel_rows": int(complete.sum())}), flush=True)
    without, with_interp = panels[("non_interpolated", "net")], panels[("interpolated", "net")]
    pd.testing.assert_frame_equal(without[KEYS], with_interp[KEYS])
    newly_available = with_interp.cumulative_fd_log.notna() & without.cumulative_fd_log.isna()
    covered = daily_views["non_interpolated"].loc[daily_views["non_interpolated"].is_within_daily_source_coverage]
    results = {"spec_id": config["spec_id"], "daily_source_start": covered.fixing_date.min(), "daily_source_end": covered.fixing_date.max(), "daily": daily_stats, "panel_rows": len(without), "max_horizon_fixing_days": base_config["max_horizon_fixing_days"], "interval_rule": config["interval_rule"], "missing_interval_policy": config["missing_interval_policy"], "variants": variants, "newly_available_panel_rows": int(newly_available.sum()), "newly_available_inherited_revision_rows": int((newly_available & with_interp.revision_event.eq(1)).sum()), "daily_model_refit": False, "regression_refit": False, "raw_quotes_recovered": False}
    save_json(path=OUT / "results.json", value=results)
    generate_codebook(table_paths=table_paths).to_csv(OUT / "codebook.csv", index=False)
    protected = verify_protection()
    save_json(path=OUT / "validation.json", value={"status": "passed", "stage": "builder", "protected_existing_files_unchanged": protected, "input_identities_checked": len(paths), "daily_base_values_preserved_exactly": True, "shared_constructor_used_without_writes": True, "independent_numerical_check": "pending"})
    identities = {str(path.relative_to(BASE)): sha(path) for path in table_paths.values()}
    for name in ["results.json", "codebook.csv", "validation.json"]:
        identities[f"output/{name}"] = sha(OUT / name)
    save_json(path=OUT / "run_metadata.json", value={"generated_at_utc": datetime.now(timezone.utc).isoformat(), "actual_command": [sys.executable, str(Path(__file__).resolve()), "--config", str(config_path)], "effective_config": config, "base_effective_config": base_config, "config_sha256": sha(config_path), "input_identities": config["inputs"], "code_sha256": {str(path.relative_to(BASE)): sha(path) for folder in ["code", "tests"] for path in sorted((BASE / folder).glob("*.py"))}, "specification_sha256": sha(BASE / "docs/specification.md"), "dependency_declaration_sha256": sha(BASE / "pyproject.toml"), "output_sha256": identities, "runtime": {"python_executable": sys.executable, "python": platform.python_version(), "numpy": np.__version__, "pandas": pd.__version__, "platform": platform.platform()}, "environment_lock": "No resolved lock; observed exact dependencies declared in pyproject.toml", "git_checkout": "No Git checkout found in active project", "randomness": "Deterministic construction; no random seed required", "estimation": "No daily model or regression refit", "existing_outputs_overwritten": False, "table_grains": {"daily_fd": ["fixing_date"], "interval_ledger": ["interval_id"], "cumulative_fd_panel": KEYS}, "independent_validation": "output/independent_validation.json"})
    generate_reports()
    refresh_manifest(paths=paths)


if __name__ == "__main__":
    main()
