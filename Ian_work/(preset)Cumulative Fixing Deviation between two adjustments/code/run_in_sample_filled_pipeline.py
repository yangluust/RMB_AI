#!/usr/bin/env python3
"""Build and verify the separate in-sample warm-up filled FD analysis outputs."""
from __future__ import annotations

import csv
from datetime import datetime, timezone
import importlib.util
import json
from pathlib import Path
import platform
import sys

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT.parent
CONFIG = ROOT / "config/in_sample_filled_pipeline.json"
CODE = Path(__file__).resolve()
SHARED_CODE = ROOT / "code/run_strict_pipeline.py"
SPEC = importlib.util.spec_from_file_location("shared_fd_pipeline", SHARED_CODE)
SHARED = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(SHARED)
DATE_COLUMNS = [
    "fixing_date", "predictor_date", "workbook_next_date", "training_start_date",
    "training_end_date", "training_first_fixing_date", "training_last_fixing_date",
    "residual_available_fixing_date",
]
STRICT_Z = "Z_FD_market_residual_strict_tm1_log"
FILLED_Z = "Z_FD_market_residual_in_sample_filled_tm1_log"


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def read_daily(path: Path) -> pd.DataFrame:
    frame = pd.read_csv(path)
    for column in DATE_COLUMNS:
        if column in frame:
            frame[column] = pd.to_datetime(frame[column], errors="raise")
    return frame


def check_protected_files(path: Path) -> int:
    protected = json.loads(path.read_text())
    for name, identity in protected.items():
        require(SHARED.digest(Path(name)) == identity, f"Protected file changed: {name}")
    return len(protected)


def validate_daily(
    *, data: pd.DataFrame, filled: pd.DataFrame, strict: pd.DataFrame,
    base: dict, settings: dict,
) -> dict:
    atol, rtol = settings["validation_atol"], settings["validation_rtol"]
    window = int(base["rolling_window"])
    require(not filled.fixing_date.duplicated().any(), "Filled daily key is not unique")
    np.testing.assert_allclose(
        filled.actual_fixing_change_log - filled.predicted_fixing_change_log,
        filled.market_residual_fd_log, atol=atol, rtol=rtol,
    )
    np.testing.assert_allclose(
        filled.market_residual_fd_bp, settings["bp_per_log_unit"] * filled.market_residual_fd_log,
        atol=atol, rtol=rtol,
    )
    out_of_sample = filled.loc[filled.residual_origin.eq("out_of_sample_rolling"), strict.columns]
    pd.testing.assert_frame_equal(
        out_of_sample.sort_values("fixing_date").reset_index(drop=True),
        strict.sort_values("fixing_date").reset_index(drop=True),
        check_dtype=False, atol=atol, rtol=rtol,
    )
    max_prediction_difference = 0.0
    filled_count = 0
    for segment_id, segment in data.loc[data.transition_usable].groupby("regime_segment_id"):
        segment = segment.sort_values("Date")
        result = filled.loc[filled.regime_segment_id.eq(segment_id)].sort_values("fixing_date")
        if len(segment) < window:
            require(result.empty, "Short segment incorrectly filled")
            continue
        require(len(result) == len(segment), "Eligible segment was not fully covered")
        require(result.fixing_date.tolist() == segment.next_fixing_date.tolist(), "Source eligibility changed")
        train = segment.iloc[:window]
        warmup = result.loc[result.residual_origin.eq("in_sample_warmup")]
        require(warmup.fixing_date.tolist() == train.next_fixing_date.tolist(), "Warm-up dates differ from first window")
        xcols = base["regime_x_columns"][segment.regime.iloc[0]]
        design = np.column_stack([np.ones(window), train[xcols].to_numpy(float)])
        outcome = train.actual_fixing_change_log.to_numpy(float)
        # Independent numerical route: solve the normal equations, not shared lstsq.
        beta = np.linalg.solve(design.T @ design, design.T @ outcome)
        fitted = design @ beta
        np.testing.assert_allclose(warmup.predicted_fixing_change_log, fitted, atol=atol, rtol=rtol)
        np.testing.assert_allclose(warmup.market_residual_fd_log, outcome - fitted, atol=atol, rtol=rtol)
        np.testing.assert_allclose(design.T @ warmup.market_residual_fd_log.to_numpy(float), 0.0, atol=atol)
        max_prediction_difference = max(
            max_prediction_difference,
            float(np.max(np.abs(warmup.predicted_fixing_change_log.to_numpy(float) - fitted))),
        )
        require(warmup.training_first_fixing_date.eq(train.next_fixing_date.iloc[0]).all(), "Warm-up fit starts outside initial window")
        require(warmup.training_last_fixing_date.eq(train.next_fixing_date.iloc[-1]).all(), "Warm-up fit ends outside initial window")
        require(warmup.training_observations.eq(window).all(), "Warm-up window length changed")
        require(warmup.training_includes_current.eq(1).all(), "In-sample origin not recorded")
        require(warmup.residual_available_fixing_date.eq(train.next_fixing_date.iloc[-1]).all(), "Warm-up information date incorrect")
        np.testing.assert_array_equal(
            warmup.training_uses_future_realizations.to_numpy(),
            warmup.fixing_date.lt(train.next_fixing_date.iloc[-1]).astype(int).to_numpy(),
        )
        filled_count += len(warmup)
    for column in ["fixing_date", "training_first_fixing_date", "training_last_fixing_date"]:
        ids = filled[column].map(lambda day: SHARED.regime_segment_for(day, base["regime_rules"]))
        require(ids.eq(filled.regime_segment_id).all(), f"Segment boundary violated: {column}")
    rolling = filled.loc[filled.residual_origin.eq("out_of_sample_rolling")]
    require(rolling.training_last_fixing_date.lt(rolling.fixing_date).all(), "Rolling residual uses future training")
    require(rolling.training_includes_current.eq(0).all(), "Rolling residual tagged as in-sample")
    return {
        "daily_key_unique": True, "residual_identity": True, "strict_daily_values_preserved": True,
        "segment_training_boundaries": True, "independent_normal_equation_check": True,
        "ols_residual_orthogonality": True, "information_dates_checked": True,
        "in_sample_rows_checked": filled_count,
        "max_independent_prediction_difference_log": max_prediction_difference,
    }


def add_interval_fill_counts(*, panel: pd.DataFrame, daily: pd.DataFrame) -> None:
    calendar = panel[["fixing_day_index", "date"]].drop_duplicates().sort_values("fixing_day_index")
    origins = daily.set_index("fixing_date").residual_origin
    in_sample = calendar.date.map(origins).eq("in_sample_warmup").to_numpy(int)
    prefix = np.r_[0, np.cumsum(in_sample)]
    current = panel.fixing_day_index.to_numpy(int)
    reset = panel.previous_forecast_reset_fixing_day_index.to_numpy(float)
    has_reset = np.isfinite(reset)
    reset_i = np.where(has_reset, reset, 0).astype(int)
    endpoint = current - 1
    count = np.zeros(len(panel), dtype=int)
    valid = endpoint >= 0
    count[valid] = prefix[endpoint[valid] + 1] - prefix[reset_i[valid] + 1]
    panel["market_residual_interval_in_sample_days_tm1"] = pd.array(np.where(has_reset, count, np.nan), dtype="Int64")
    panel["market_residual_interval_uses_in_sample_tm1"] = pd.array(np.where(has_reset, count > 0, np.nan), dtype="Int64")


def validate_cumulative(*, panel: pd.DataFrame, daily: pd.DataFrame, strict: pd.DataFrame, settings: dict) -> dict:
    atol, rtol = settings["validation_atol"], settings["validation_rtol"]
    keys = ["date", "company", "target_id"]
    require(not panel.duplicated(keys).any(), "Filled panel key is not unique")
    pd.testing.assert_frame_equal(panel[keys], strict[keys], check_dtype=False)
    old_available = strict[STRICT_Z].notna()
    require(panel.loc[old_available, FILLED_Z].notna().all(), "An existing strict exposure was lost")
    np.testing.assert_allclose(panel.loc[old_available, FILLED_Z], strict.loc[old_available, STRICT_Z], atol=atol, rtol=rtol)
    calendar = panel[["fixing_day_index", "date"]].drop_duplicates().sort_values("fixing_day_index")
    residual = calendar.date.map(daily.set_index("fixing_date").market_residual_fd_log).to_numpy(float)
    in_sample = calendar.date.map(daily.set_index("fixing_date").residual_origin).eq("in_sample_warmup").to_numpy(int)
    first_index = int(np.flatnonzero(np.isfinite(residual))[0])
    interval_keys = ["fixing_day_index", "previous_forecast_reset_fixing_day_index"]
    required = [*interval_keys, FILLED_Z, "market_residual_interval_missing_days_tm1", "market_residual_interval_in_sample_days_tm1"]
    intervals = panel[required].drop_duplicates(interval_keys)
    unique_count = len(intervals)
    require(not panel[required].drop_duplicates().duplicated(interval_keys).any(), "Identical reset interval has conflicting values")
    for current, reset, cumulative, missing, fill_count in intervals.itertuples(index=False, name=None):
        if not np.isfinite(reset):
            require(pd.isna(cumulative) and pd.isna(missing) and pd.isna(fill_count), "No-reset interval is incorrectly defined")
            continue
        # Independent direct sum over r < tau <= t-1, including the empty-interval rule.
        values = residual[int(reset) + 1:int(current)]
        count_missing = int(np.sum(~np.isfinite(values)))
        complete = count_missing == 0 and current >= first_index
        require(int(missing) == count_missing, "Interval missing-day count differs from direct count")
        require(int(fill_count) == int(in_sample[int(reset) + 1:int(current)].sum()), "Interval warm-up count incorrect")
        if complete:
            np.testing.assert_allclose(cumulative, values.sum(), atol=atol, rtol=rtol)
        else:
            require(pd.isna(cumulative), "Incomplete interval received a cumulative value")
    return {
        "panel_keys_preserved": True, "strict_cumulative_values_preserved": True,
        "all_unique_intervals_directly_summed": unique_count,
        "missing_intervals_not_zero_filled": True, "interval_in_sample_counts_checked": True,
    }


def build_audits(*, data: pd.DataFrame, daily: pd.DataFrame, base: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    window = int(base["rolling_window"])
    statuses = data.rename(columns={"Date": "predictor_date"}).copy()
    origins = daily.set_index("predictor_date").residual_origin
    statuses["residual_status"] = statuses.predictor_date.map(origins)
    unavailable = statuses.residual_status.isna()
    statuses.loc[unavailable & ~statuses.transition_usable, "residual_status"] = "source_or_alignment_unavailable"
    statuses.loc[unavailable & statuses.transition_usable, "residual_status"] = "short_segment_warmup_unfilled"
    columns = ["predictor_date", "next_fixing_date", "workbook_next_date", "regime", "regime_segment_id", "date_alignment_status", "transition_usable", "residual_status"]
    rows = []
    for segment_id, rule in enumerate(base["regime_rules"], start=1):
        segment = data.loc[data.regime_segment_id.eq(segment_id)]
        result = daily.loc[daily.regime_segment_id.eq(segment_id)]
        warmup = result.loc[result.residual_origin.eq("in_sample_warmup")]
        rows.append({
            "regime_segment_id": segment_id, "regime": rule["label"],
            "configured_end_fixing_date": rule["end_date"],
            "source_transitions": len(segment), "usable_transitions": int(segment.transition_usable.sum()),
            "required_training_observations": window,
            "in_sample_warmup_rows": len(warmup),
            "out_of_sample_rows": int(result.residual_origin.eq("out_of_sample_rolling").sum()),
            "unfilled_usable_rows": int(segment.transition_usable.sum()) - len(result),
            "first_filled_fixing_date": None if warmup.empty else warmup.fixing_date.min().date().isoformat(),
            "last_filled_fixing_date": None if warmup.empty else warmup.fixing_date.max().date().isoformat(),
            "in_sample_residual_sum_log": None if warmup.empty else float(warmup.market_residual_fd_log.sum()),
        })
    return pd.DataFrame(rows), statuses[columns]


def build_codebook(*, tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    definitions = {
        FILLED_Z: ("log ratio", "累计填补版残差；previous reset < tau <= t-1；区间缺任何残差仍缺失"),
        FILLED_Z.replace("_log", "_bp"): ("basis points", "累计填补版 log 残差乘以 10000"),
        "residual_origin": ("category", "in_sample_warmup=最初30条拟合残差；out_of_sample_rolling=此前30条滚动预测残差"),
        "residual_available_fixing_date": ("date", "计算此残差所需信息最早齐全的 fixing 日期"),
        "training_includes_current": ("0/1", "是否包含当前被计算残差的观测"),
        "training_uses_future_realizations": ("0/1", "训练是否使用晚于当前 fixing 的信息"),
        "market_residual_interval_in_sample_days_tm1": ("fixing days", "累计区间内样本内填补残差的条数；无上一reset则缺失"),
        "market_residual_interval_uses_in_sample_tm1": ("0/1", "累计区间是否含样本内填补残差；无上一reset则缺失"),
        "market_residual_fd_log": ("log ratio", "实际下一fixing log变动减去模型拟合/预测值"),
        "market_residual_fd_bp": ("basis points", "日度 log 残差乘以10000"),
        "regime_segment_id": ("segment identifier", "配置中连续日期规则的独立序号"),
    }
    rows = []
    for name, table in tables.items():
        for column in table:
            values = table[column]
            unit, definition = definitions.get(column, ("inherited; see source contract", "沿用共享 strict 构造和源面板字段；未重新定义"))
            row = {"table": name, "variable": column, "dtype": str(values.dtype), "unit": unit,
                   "definition": definition, "rows": len(table), "missing": int(values.isna().sum()),
                   "unique_nonmissing": int(values.nunique()), "mean": None, "sd": None, "min": None, "max": None}
            if pd.api.types.is_numeric_dtype(values):
                valid = values.dropna()
                if len(valid):
                    row.update(mean=float(valid.mean()), sd=float(valid.std()) if len(valid) > 1 else None,
                               min=float(valid.min()), max=float(valid.max()))
            elif pd.api.types.is_datetime64_any_dtype(values) and values.notna().any():
                row.update(min=str(values.min().date()), max=str(values.max().date()))
            rows.append(row)
    return pd.DataFrame(rows)


def main() -> None:
    settings = json.loads(CONFIG.read_text())
    require(settings["short_segment_policy"] == "leave_missing", "Short segment policy changed")
    require(settings["warmup_policy"] == "initial_window_in_sample", "Filled configuration required")
    require((ROOT / settings["base_config"]).resolve() == SHARED.CONFIG_PATH.resolve(), "Base configuration path differs from shared contract")
    require(settings["bp_per_log_unit"] == 10000.0, "Shared bp conversion contract changed")
    base = SHARED.load_config()
    out = ROOT / settings["output_directory"]
    out.mkdir(parents=True, exist_ok=True)
    protection = out / "protection_before.json"
    require(protection.exists(), "Protected-file baseline is required before building this version")
    protected_count = check_protected_files(protection)
    inputs = [SHARED.WORKBOOK, SHARED.PANEL, SHARED.DAILY, SHARED.FULL_PANEL, SHARED.CONFIG_PATH, CONFIG,
              PROJECT / "reference/20250513CPR_RA_Memo.pdf"]
    identities_before = {str(path): SHARED.digest(path) for path in inputs}
    _, data = SHARED.prepare_daily_transitions(config=base)
    strict_daily = read_daily(SHARED.DAILY)
    recomputed_strict = SHARED.fit_daily_residuals(data=data, config=base).sort_values("fixing_date").reset_index(drop=True)
    pd.testing.assert_frame_equal(recomputed_strict, strict_daily, check_dtype=False,
                                  atol=settings["validation_atol"], rtol=settings["validation_rtol"])
    daily = SHARED.fit_daily_residuals(data=data, config=base, warmup_policy=settings["warmup_policy"])
    daily = daily.sort_values("fixing_date").reset_index(drop=True)
    daily_checks = validate_daily(data=data, filled=daily, strict=strict_daily, base=base, settings=settings)
    panel, _, _ = SHARED.construct_cumulative(daily, base, write_outputs=False)
    panel = panel.rename(columns={STRICT_Z: FILLED_Z, STRICT_Z.replace("_log", "_bp"): FILLED_Z.replace("_log", "_bp")}).reset_index(drop=True)
    add_interval_fill_counts(panel=panel, daily=daily)
    strict_panel = pd.read_csv(SHARED.FULL_PANEL, low_memory=False)
    for column in ["date", "previous_forecast_reset_date"]:
        strict_panel[column] = pd.to_datetime(strict_panel[column])
    interval_checks = validate_cumulative(panel=panel, daily=daily, strict=strict_panel, settings=settings)
    sample = panel.loc[panel.revision_event.eq(1) & panel[FILLED_Z].notna()].copy()
    segments, statuses = build_audits(data=data, daily=daily, base=base)
    tables = {"daily_residuals": daily, "cumulative_panel": panel, "revision_sample": sample,
              "regime_fill_audit": segments, "transition_status": statuses}
    for name, frame in tables.items():
        zipped = name in {"cumulative_panel", "revision_sample"}
        file_name = {"cumulative_panel": "cumulative_fixing_deviation_panel_h252.csv.gz",
                     "revision_sample": "revision_sample_h252.csv.gz"}.get(name, f"{name}.csv")
        frame.to_csv(out / file_name, index=False, date_format="%Y-%m-%d",
                     compression={"method": "gzip", "mtime": 0} if zipped else None)
    codebook = build_codebook(tables=tables)
    codebook.to_csv(out / "codebook.csv", index=False)
    support = pd.DataFrame({"quarter": panel.date.dt.to_period("Q").astype(str),
                            "strict_available": strict_panel[STRICT_Z].notna().astype(int),
                            "filled_available": panel[FILLED_Z].notna().astype(int)})
    support = support.groupby("quarter").agg(panel_rows=("strict_available", "size"),
                                              strict_available=("strict_available", "sum"),
                                              filled_available=("filled_available", "sum")).reset_index()
    support["newly_available"] = support.filled_available - support.strict_available
    support.to_csv(out / "availability_comparison_by_quarter.csv", index=False)
    for name, frame in tables.items():
        if name in {"cumulative_panel", "revision_sample"}:
            path = out / ("cumulative_fixing_deviation_panel_h252.csv.gz" if name == "cumulative_panel" else "revision_sample_h252.csv.gz")
            saved = pd.read_csv(path, usecols=[FILLED_Z, "market_residual_interval_in_sample_days_tm1"])
            np.testing.assert_allclose(saved[FILLED_Z], frame[FILLED_Z], equal_nan=True,
                                       atol=settings["validation_atol"], rtol=settings["validation_rtol"])
    identities_after = {str(path): SHARED.digest(path) for path in inputs}
    require(identities_before == identities_after, "Input identities changed during build")
    require(check_protected_files(protection) == protected_count, "Protected-file population changed")
    validation = {**daily_checks, **interval_checks, "strict_recomputed_without_writes": True,
                  "input_hashes_unchanged": True, "protected_files_unchanged": protected_count,
                  "saved_output_values_rechecked": True, "regressions_rerun": False}
    (out / "validation_record.json").write_text(json.dumps(validation, indent=2) + "\n")
    summary = {
        "usable_transitions": int(data.transition_usable.sum()),
        "strict_daily_rows": len(strict_daily), "filled_daily_rows": len(daily),
        "in_sample_warmup_rows": int(daily.residual_origin.eq("in_sample_warmup").sum()),
        "short_segment_unfilled_usable_rows": int(segments.unfilled_usable_rows.sum()),
        "panel_rows": len(panel), "strict_cumulative_available_rows": int(strict_panel[STRICT_Z].notna().sum()),
        "filled_cumulative_available_rows": int(panel[FILLED_Z].notna().sum()),
        "strict_packaged_revision_rows": int((strict_panel.revision_event.eq(1) & strict_panel[STRICT_Z].notna()).sum()),
        "filled_packaged_revision_rows": len(sample),
        "filled_daily_first_date": daily.fixing_date.min().date().isoformat(),
        "filled_daily_last_date": daily.fixing_date.max().date().isoformat(),
    }
    metadata = {
        "spec_id": settings["spec_id"], "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "effective_config": {"base": base, "filling": settings}, "input_hashes": identities_before,
        "code_hashes": {str(CODE): SHARED.digest(CODE), str(SHARED_CODE): SHARED.digest(SHARED_CODE)},
        "specification_hash": SHARED.digest(ROOT / "docs/in_sample_filled_specification.md"),
        "command": f'{sys.executable} "{CODE}"', "summary": summary, "validation": validation,
        "environment": {"python": sys.version, "executable": sys.executable, "platform": platform.platform(),
                        "numpy": np.__version__, "pandas": pd.__version__, "openpyxl": __import__("openpyxl").__version__,
                        "dependency_lock": None, "declared_python_requirement": ">=3.13,<3.14", "git_repository": False},
        "table_grains": {"daily_residuals": ["fixing_date"], "cumulative_panel": ["date", "company", "target_id"],
                         "revision_sample": ["date", "company", "target_id"], "regime_fill_audit": ["regime_segment_id"],
                         "transition_status": ["predictor_date"]},
        "limitations": ["Warm-up fits use within-segment future information and are for ex-post analysis.",
                        "The initial short R1 segment remains unfilled under the unchanged 30-observation rule.",
                        "Source missingness, calendar exclusions and date-rule basis are unchanged.",
                        "Packaged revision counts are not final regression sample counts.",
                        "Existing regressions have not been rerun; no locked environment or Git repository is present."],
    }
    metadata["output_hashes"] = {path.name: SHARED.digest(path) for path in out.iterdir()
                                 if path.is_file() and path.name not in {"diagnostics.json", "SOURCE_MANIFEST.csv"}}
    (out / "diagnostics.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n")
    manifest_paths = [CODE, SHARED_CODE, CONFIG, SHARED.CONFIG_PATH, ROOT / "docs/in_sample_filled_specification.md",
                      *[path for path in out.iterdir() if path.is_file() and path.name != "SOURCE_MANIFEST.csv"]]
    with (out / "SOURCE_MANIFEST.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["path", "sha256"])
        writer.writeheader()
        writer.writerows({"path": str(path.relative_to(ROOT)), "sha256": SHARED.digest(path)}
                        for path in sorted(set(manifest_paths)))
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
