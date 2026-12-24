from datetime import date, datetime
import json
import math
from pathlib import Path

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import openpyxl

from cpr_deviation import (
    compute_bloomberg_surprise_comparison,
    compute_within_regime_autocorrelations,
    load_bloomberg_consensus_workbook,
)


def _parse_excel_date(*, value):
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    return date.fromisoformat(str(value))


def _load_combined_series(*, path):
    workbook = openpyxl.load_workbook(filename=path, read_only=True, data_only=True)
    try:
        sheet = workbook.active
        iterator = sheet.iter_rows(values_only=True)
        header = next(iterator, None)
        if header is None:
            raise ValueError(f"Workbook is empty: {path}")
        header_names = [str(col) for col in header]
        date_idx = header_names.index("Date")
        dev_idx = header_names.index("deviation")
        dates = []
        deviations = []
        for row in iterator:
            dates.append(_parse_excel_date(value=row[date_idx]))
            val = row[dev_idx]
            deviations.append(np.nan if val is None else float(val))
        return dates, np.array(deviations, dtype=float)
    finally:
        workbook.close()


def _load_cpr_rows(*, path):
    workbook = openpyxl.load_workbook(filename=path, read_only=True, data_only=True)
    try:
        sheet = workbook.active
        iterator = sheet.iter_rows(values_only=True)
        header = next(iterator, None)
        if header is None:
            raise ValueError(f"Workbook is empty: {path}")
        header_names = [str(col) for col in header]
        required = ("Date", "close", "CPR_estimate", "CPR_deviation")
        missing = [col for col in required if col not in header_names]
        if missing:
            raise ValueError(f"Workbook {path} missing required columns: {missing}")
        col_idx = {col: header_names.index(col) for col in required}
        rows = []
        for raw_row in iterator:
            if all(cell is None for cell in raw_row):
                continue
            rows.append(
                {
                    "Date": _parse_excel_date(value=raw_row[col_idx["Date"]]),
                    "close": None if raw_row[col_idx["close"]] is None else float(raw_row[col_idx["close"]]),
                    "CPR_estimate": (
                        None if raw_row[col_idx["CPR_estimate"]] is None else float(raw_row[col_idx["CPR_estimate"]])
                    ),
                    "CPR_deviation": (
                        None if raw_row[col_idx["CPR_deviation"]] is None else float(raw_row[col_idx["CPR_deviation"]])
                    ),
                }
            )
        return rows
    finally:
        workbook.close()


def render_combined_deviation_plot(*, run_directory):
    run_dir = Path(run_directory).resolve()
    with (run_dir / "run_record.json").open("r", encoding="utf-8") as handle:
        run_record = json.load(handle)

    combined_path = Path(run_record["artifacts"]["combined_df"])
    plot_cfg = run_record["config"]["plot"]
    subperiods = run_record["config"]["subperiods"]

    dates, deviations = _load_combined_series(path=combined_path)

    figure, axes = plt.subplots(
        figsize=(float(plot_cfg["figure_width"]), float(plot_cfg["figure_height"]))
    )
    axes.plot(
        dates,
        deviations,
        label=r"Combined Deviation ($\Delta_t$)",
        color=plot_cfg["line_color"],
        linewidth=1.1,
    )

    y_min, y_max = axes.get_ylim()
    label_y = y_max * 0.12
    for segment in subperiods:
        boundary_str = segment["end_date"]
        boundary_date = date.fromisoformat(boundary_str)
        axes.axvline(
            x=boundary_date,
            color=plot_cfg["boundary_color"],
            linestyle="--",
            linewidth=1.0,
        )
        axes.text(
            x=boundary_date,
            y=label_y,
            s=boundary_str,
            horizontalalignment="center",
            verticalalignment="bottom",
            color="black",
            rotation=90,
            fontsize=8.5,
        )

    axes.set_ylim(y_min, y_max)
    axes.set_title(r"Combined Fixing Deviation ($\Delta_t$) over Time")
    axes.set_xlabel("Date")
    axes.set_ylabel(r"Deviation ($\Delta_t$)")
    axes.xaxis.set_major_locator(mdates.YearLocator())
    axes.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    plt.setp(axes.get_xticklabels(), rotation=45, ha="right")
    axes.grid(bool(plot_cfg["show_grid"]))
    axes.legend(frameon=False, loc="lower center")

    figures_dir = run_dir / "figures"
    figures_dir.mkdir(parents=True, exist_ok=True)
    figure_path = figures_dir / plot_cfg["filename"]
    figure.tight_layout()
    figure.savefig(figure_path, dpi=int(plot_cfg["dpi"]), bbox_inches="tight")
    plt.close(figure)
    return figure_path


def render_cpr_deviation_plot(*, run_directory):
    run_dir = Path(run_directory).resolve()
    with (run_dir / "run_record.json").open("r", encoding="utf-8") as handle:
        run_record = json.load(handle)

    cpr_path = Path(run_record["artifacts"]["cpr_deviation"])
    plot_cfg = run_record["config"]["plot"]
    subperiods = run_record["config"]["subperiods"]

    cpr_rows = _load_cpr_rows(path=cpr_path)
    dates = [row["Date"] for row in cpr_rows]

    parsed_subperiods = [
        (
            date.fromisoformat(seg["start_date"]),
            date.fromisoformat(seg["end_date"]),
            seg["regime"],
        )
        for seg in subperiods
    ]

    regime_2_vals = np.full(len(cpr_rows), np.nan, dtype=float)
    regime_3_vals = np.full(len(cpr_rows), np.nan, dtype=float)
    for k, row in enumerate(cpr_rows):
        val = row["CPR_deviation"]
        if val is None:
            continue
        if k == 0:
            raise ValueError("Non-missing CPR_deviation at row 0 has no prior generating date")
        gen_date = cpr_rows[k - 1]["Date"]
        matched = [
            regime
            for start_d, end_d, regime in parsed_subperiods
            if start_d <= gen_date <= end_d
        ]
        if len(matched) != 1:
            raise ValueError(f"Generating date {gen_date} matched {len(matched)} subperiods")
        if matched[0] == "regime_2":
            regime_2_vals[k] = val
        elif matched[0] == "regime_3":
            regime_3_vals[k] = val
        else:
            raise ValueError(f"Unexpected regime label: {matched[0]}")

    figure, axes = plt.subplots(
        figsize=(float(plot_cfg["figure_width"]), float(plot_cfg["figure_height"]))
    )
    axes.axhline(y=0.0, color="#999999", linewidth=0.7, linestyle=":")
    axes.plot(
        dates,
        regime_2_vals,
        label="Regime 2",
        color=plot_cfg["regime_2_color"],
        linewidth=1.1,
    )
    axes.plot(
        dates,
        regime_3_vals,
        label="Regime 3",
        color=plot_cfg["regime_3_color"],
        linewidth=1.1,
    )

    label_transform = axes.get_xaxis_transform()
    for segment in subperiods:
        boundary_str = segment["end_date"]
        boundary_date = date.fromisoformat(boundary_str)
        axes.axvline(
            x=boundary_date,
            color=plot_cfg["boundary_color"],
            linestyle="--",
            linewidth=0.8,
            alpha=0.7,
        )
        axes.text(
            x=boundary_date,
            y=1.02,
            s=boundary_str,
            transform=label_transform,
            horizontalalignment="center",
            verticalalignment="bottom",
            color="#333333",
            rotation=90,
            fontsize=7.5,
        )

    axes.set_title(
        r"PBOC CPR Deviation ($\delta_k = \ln S_k^{CP} - \ln \widehat{S}_k^{CP}$) across Regimes",
        pad=54,
    )
    axes.set_xlabel("Date")
    axes.set_ylabel(r"CPR Deviation ($\delta_k$)")
    axes.xaxis.set_major_locator(mdates.YearLocator())
    axes.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    plt.setp(axes.get_xticklabels(), rotation=45, ha="right")
    axes.spines["right"].set_visible(False)
    axes.grid(bool(plot_cfg["show_grid"]))
    axes.legend(frameon=False, loc="lower left")

    figures_dir = run_dir / "figures"
    figures_dir.mkdir(parents=True, exist_ok=True)
    figure_path = figures_dir / plot_cfg["cpr_filename"]
    figure.tight_layout()
    figure.savefig(figure_path, dpi=int(plot_cfg["dpi"]), bbox_inches="tight")
    plt.close(figure)
    return figure_path


def _load_combined_rows(*, path):
    workbook = openpyxl.load_workbook(filename=path, read_only=True, data_only=True)
    try:
        sheet = workbook.active
        iterator = sheet.iter_rows(values_only=True)
        header = next(iterator, None)
        if header is None:
            raise ValueError(f"Workbook is empty: {path}")
        header_names = [str(col) for col in header]
        required = ("Date", "S_CP", "Adj_R2", "deviation")
        missing = [col for col in required if col not in header_names]
        if missing:
            raise ValueError(f"Workbook {path} missing required columns: {missing}")
        col_idx = {col: header_names.index(col) for col in required}
        rows = []
        for raw_row in iterator:
            if all(cell is None for cell in raw_row):
                continue
            rows.append(
                {
                    "Date": _parse_excel_date(value=raw_row[col_idx["Date"]]),
                    "S_CP": (
                        None if raw_row[col_idx["S_CP"]] is None else float(raw_row[col_idx["S_CP"]])
                    ),
                    "Adj_R2": (
                        None if raw_row[col_idx["Adj_R2"]] is None else float(raw_row[col_idx["Adj_R2"]])
                    ),
                    "deviation": (
                        None if raw_row[col_idx["deviation"]] is None else float(raw_row[col_idx["deviation"]])
                    ),
                }
            )
        return rows
    finally:
        workbook.close()


def write_autocorrelation_summary(*, run_directory):
    run_dir = Path(run_directory).resolve()
    with (run_dir / "run_record.json").open("r", encoding="utf-8") as handle:
        run_record = json.load(handle)

    cpr_path = Path(run_record["artifacts"]["cpr_deviation"])
    combined_path = Path(run_record["artifacts"]["combined_df"])
    cfg = run_record["config"]
    subperiods = cfg["subperiods"]
    regimes = cfg["regimes"]
    est_cfg = cfg["estimation"]
    autocorr_cfg = cfg["autocorrelation"]

    cpr_rows = _load_cpr_rows(path=cpr_path)
    combined_rows = _load_combined_rows(path=combined_path)
    summary = compute_within_regime_autocorrelations(
        cpr_rows=cpr_rows,
        combined_rows=combined_rows,
        subperiods=subperiods,
        regimes=regimes,
        window_size=est_cfg["window_size"],
        include_intercept=est_cfg["include_intercept"],
        lags=autocorr_cfg["lags"],
    )

    summary_path = run_dir / autocorr_cfg["summary_filename"]
    with summary_path.open("w", encoding="utf-8") as handle:
        json.dump(summary, handle, indent=2)
        handle.write("\n")
    return summary_path, summary


def _resolve_bloomberg_workbook_path(*, run_record):
    bbg_cfg = run_record["config"]["bloomberg_comparison"]
    raw_path = Path(bbg_cfg["workbook"])
    if raw_path.is_absolute():
        return raw_path
    config_dir = Path(run_record["config_path"]).resolve().parent
    code_root = config_dir.parent
    return (code_root / raw_path).resolve()


def render_bloomberg_comparison_plot(*, run_directory):
    run_dir = Path(run_directory).resolve()
    with (run_dir / "run_record.json").open("r", encoding="utf-8") as handle:
        run_record = json.load(handle)

    cpr_path = Path(run_record["artifacts"]["cpr_deviation"])
    cfg = run_record["config"]
    plot_cfg = cfg["plot"]
    bbg_cfg = cfg["bloomberg_comparison"]
    subperiods = cfg["subperiods"]

    cpr_rows = _load_cpr_rows(path=cpr_path)
    bbg_path = _resolve_bloomberg_workbook_path(run_record=run_record)
    bbg_data = load_bloomberg_consensus_workbook(
        path=bbg_path,
        sheet_name=bbg_cfg["sheet_name"],
    )
    forecast_by_date = bbg_data["forecast_by_date"]
    cpr_bbg_by_date = bbg_data["cpr_by_date"]

    overlap_start = min(d for d in forecast_by_date if d <= cpr_rows[-1]["Date"])
    plot_rows = [row for row in cpr_rows if row["Date"] >= overlap_start]
    dates = [row["Date"] for row in plot_rows]
    cpr_dev_vals = np.array(
        [np.nan if row["CPR_deviation"] is None else float(row["CPR_deviation"]) for row in plot_rows],
        dtype=float,
    )
    bbg_surp_vals = np.array(
        [
            math.log(cpr_bbg_by_date[d]) - math.log(forecast_by_date[d])
            if d in forecast_by_date
            else np.nan
            for d in dates
        ],
        dtype=float,
    )

    figure, axes = plt.subplots(
        figsize=(float(plot_cfg["figure_width"]), float(plot_cfg["figure_height"]))
    )
    axes.axhline(y=0.0, color="#999999", linewidth=0.7, linestyle=":")
    axes.plot(
        dates,
        bbg_surp_vals,
        label=r"Bloomberg Surprise ($s_k = \ln\,\mathrm{CNYMUSD}_k - \ln\,\mathrm{FCCNYFIX}_k$)",
        color=bbg_cfg["bloomberg_color"],
        linewidth=1.05,
        alpha=0.85,
    )
    axes.plot(
        dates,
        cpr_dev_vals,
        label=r"CPR Deviation ($\delta_k = \ln S_k^{CP} - \ln \widehat{S}_k^{CP}$)",
        color=bbg_cfg["cpr_color"],
        linewidth=1.05,
        alpha=0.92,
    )

    label_transform = axes.get_xaxis_transform()
    for segment in subperiods:
        boundary_str = segment["end_date"]
        boundary_date = date.fromisoformat(boundary_str)
        if boundary_date < overlap_start:
            continue
        axes.axvline(
            x=boundary_date,
            color=plot_cfg["boundary_color"],
            linestyle="--",
            linewidth=0.8,
            alpha=0.7,
        )
        axes.text(
            x=boundary_date,
            y=1.02,
            s=boundary_str,
            transform=label_transform,
            horizontalalignment="center",
            verticalalignment="bottom",
            color="#333333",
            rotation=90,
            fontsize=7.5,
        )

    axes.set_title(
        r"PBOC CPR Deviation ($\delta_k$) vs. Bloomberg Consensus Surprise ($s_k$), 2018–2023",
        pad=54,
    )
    axes.set_xlabel("Date")
    axes.set_ylabel(r"Log Fixing Deviation / Surprise")
    axes.xaxis.set_major_locator(mdates.YearLocator())
    axes.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    plt.setp(axes.get_xticklabels(), rotation=45, ha="right")
    axes.spines["top"].set_visible(False)
    axes.spines["right"].set_visible(False)
    axes.grid(bool(plot_cfg["show_grid"]))
    axes.legend(frameon=False, loc="lower left")

    figures_dir = run_dir / "figures"
    figures_dir.mkdir(parents=True, exist_ok=True)
    figure_path = figures_dir / bbg_cfg["plot_filename"]
    figure.tight_layout()
    figure.savefig(figure_path, dpi=int(plot_cfg["dpi"]), bbox_inches="tight")
    plt.close(figure)
    return figure_path


def write_bloomberg_comparison_summary(*, run_directory):
    run_dir = Path(run_directory).resolve()
    with (run_dir / "run_record.json").open("r", encoding="utf-8") as handle:
        run_record = json.load(handle)

    cpr_path = Path(run_record["artifacts"]["cpr_deviation"])
    combined_path = Path(run_record["artifacts"]["combined_df"])
    cfg = run_record["config"]
    bbg_cfg = cfg["bloomberg_comparison"]
    autocorr_cfg = cfg["autocorrelation"]

    cpr_rows = _load_cpr_rows(path=cpr_path)
    combined_rows = _load_combined_rows(path=combined_path)
    bbg_path = _resolve_bloomberg_workbook_path(run_record=run_record)
    bbg_data = load_bloomberg_consensus_workbook(
        path=bbg_path,
        sheet_name=bbg_cfg["sheet_name"],
    )

    summary = compute_bloomberg_surprise_comparison(
        cpr_rows=cpr_rows,
        combined_rows=combined_rows,
        subperiods=cfg["subperiods"],
        bloomberg_data=bbg_data,
        lags=autocorr_cfg["lags"],
        cpr_identity_tolerance=float(bbg_cfg["cpr_identity_tolerance"]),
        sensitivity_exclude_segment=bbg_cfg.get("sensitivity_exclude_segment"),
    )

    summary_path = run_dir / bbg_cfg["summary_filename"]
    with summary_path.open("w", encoding="utf-8") as handle:
        json.dump(summary, handle, indent=2)
        handle.write("\n")
    return summary_path, summary


def render_bloomberg_diagnostics_plot(*, run_directory):
    run_dir = Path(run_directory).resolve()
    with (run_dir / "run_record.json").open("r", encoding="utf-8") as handle:
        run_record = json.load(handle)

    cpr_path = Path(run_record["artifacts"]["cpr_deviation"])
    combined_path = Path(run_record["artifacts"]["combined_df"])
    cfg = run_record["config"]
    plot_cfg = cfg["plot"]
    bbg_cfg = cfg["bloomberg_comparison"]
    autocorr_cfg = cfg["autocorrelation"]
    subperiods = cfg["subperiods"]
    lags = [int(lag) for lag in autocorr_cfg["lags"]]
    excl_seg = bbg_cfg.get("sensitivity_exclude_segment")

    cpr_rows = _load_cpr_rows(path=cpr_path)
    combined_rows = _load_combined_rows(path=combined_path)
    bbg_path = _resolve_bloomberg_workbook_path(run_record=run_record)
    bbg_data = load_bloomberg_consensus_workbook(
        path=bbg_path,
        sheet_name=bbg_cfg["sheet_name"],
    )
    summary = compute_bloomberg_surprise_comparison(
        cpr_rows=cpr_rows,
        combined_rows=combined_rows,
        subperiods=subperiods,
        bloomberg_data=bbg_data,
        lags=lags,
        cpr_identity_tolerance=float(bbg_cfg["cpr_identity_tolerance"]),
        sensitivity_exclude_segment=excl_seg,
    )

    forecast_by_date = bbg_data["forecast_by_date"]
    cpr_bbg_by_date = bbg_data["cpr_by_date"]
    parsed_subperiods = [
        (
            idx,
            date.fromisoformat(seg["start_date"]),
            date.fromisoformat(seg["end_date"]),
            seg["regime"],
        )
        for idx, seg in enumerate(subperiods, start=1)
    ]

    overlap_records = []
    for k, row in enumerate(cpr_rows):
        val = row["CPR_deviation"]
        d = row["Date"]
        if val is None or d not in forecast_by_date:
            continue
        if k == 0:
            raise ValueError("Non-missing CPR_deviation at row 0 has no prior generating date")
        gen_date = cpr_rows[k - 1]["Date"]
        matched = [
            (seg_id, regime)
            for seg_id, start_d, end_d, regime in parsed_subperiods
            if start_d <= gen_date <= end_d
        ]
        if len(matched) != 1:
            raise ValueError(f"Generating date {gen_date} matched {len(matched)} subperiods")
        seg_id, regime = matched[0]
        overlap_records.append(
            {
                "segment": seg_id,
                "regime": regime,
                "cpr_dev_bps": float(val) * 1e4,
                "bbg_surp_bps": (math.log(cpr_bbg_by_date[d]) - math.log(forecast_by_date[d])) * 1e4,
            }
        )

    c_reg2 = plot_cfg["regime_2_color"]
    c_reg3 = plot_cfg["regime_3_color"]
    c_seg8 = "#e67e22"

    fig, (ax_sc, ax_ac) = plt.subplots(1, 2, figsize=(float(plot_cfg["figure_width"]), 4.6))

    # Panel (a): Scatter of delta_k vs raw s_k by regime (highlighting Seg 8 separately)
    ax_sc.axhline(0.0, color="#aaaaaa", linewidth=0.6, linestyle=":")
    ax_sc.axvline(0.0, color="#aaaaaa", linewidth=0.6, linestyle=":")

    r_reg2 = summary["by_regime"]["regime_2"]["log"]["pearson_r"]
    r_reg3_ex8 = summary["sensitivity"]["regime_excluding_segment"]["log"]["pearson_r"]
    seg8_entry = next(item for item in summary["by_subperiod"] if item["segment"] == excl_seg)
    r_seg8 = seg8_entry["log"]["pearson_r"]

    scatter_groups = [
        ("Regime 2", [r for r in overlap_records if r["regime"] == "regime_2"], c_reg2, r_reg2, True),
        (
            f"Regime 3 (excl. Seg {excl_seg})",
            [r for r in overlap_records if r["regime"] == "regime_3" and r["segment"] != excl_seg],
            c_reg3,
            r_reg3_ex8,
            True,
        ),
        (
            f"Seg {excl_seg} (Oct–Dec 2022)",
            [r for r in overlap_records if r["segment"] == excl_seg],
            c_seg8,
            r_seg8,
            False,
        ),
    ]
    for lbl, recs, color, r_val, draw_fit in scatter_groups:
        xs = np.array([r["bbg_surp_bps"] for r in recs], dtype=float)
        ys = np.array([r["cpr_dev_bps"] for r in recs], dtype=float)
        marker = "o" if draw_fit else "x"
        size = 11 if draw_fit else 24
        alpha = 0.45 if draw_fit else 0.85
        ax_sc.scatter(
            xs,
            ys,
            s=size,
            alpha=alpha,
            color=color,
            marker=marker,
            edgecolors="none" if marker == "o" else None,
            label=rf"{lbl} ($r={r_val:.2f}$)",
        )
        if draw_fit and len(xs) >= 2:
            slope, intercept = np.polyfit(xs, ys, 1)
            x_line = np.linspace(float(xs.min()), float(xs.max()), 100)
            ax_sc.plot(x_line, intercept + slope * x_line, color=color, linewidth=1.3)

    ax_sc.plot([-50.0, 50.0], [-50.0, 50.0], color="#444444", linestyle="--", linewidth=0.9, label=r"$45^\circ$ line")
    ax_sc.set_title(r"(a) $\delta_k$ vs. Bloomberg Surprise $s_k$", fontsize=10.5)
    ax_sc.set_xlabel(r"$s_k$ (bps, $\times 10^{-4}$)")
    ax_sc.set_ylabel(r"$\delta_k$ (bps, $\times 10^{-4}$)")
    ax_sc.spines["top"].set_visible(False)
    ax_sc.spines["right"].set_visible(False)
    ax_sc.grid(bool(plot_cfg["show_grid"]))
    ax_sc.legend(frameon=False, loc="lower left", fontsize=8.0)

    # Panel (b): Within-regime autocorrelation comparison (lags 1..5)
    ax_ac.axhline(0.0, color="#aaaaaa", linewidth=0.6, linestyle=":")
    lag_arr = np.array(lags, dtype=float)
    ac_cpr = summary["autocorrelation"]["cpr_deviation_log"]["by_regime"]
    ac_bbg = summary["autocorrelation"]["bloomberg_surprise_log"]["by_regime"]
    for series_lbl, ac_dict, color, ls, marker in [
        (r"$\delta_k$ (Regime 2)", ac_cpr["regime_2"], c_reg2, "-", "o"),
        (r"$\delta_k$ (Regime 3)", ac_cpr["regime_3"], c_reg3, "-", "s"),
        (r"$s_k$ (Regime 2)", ac_bbg["regime_2"], c_reg2, "--", "^"),
        (r"$s_k$ (Regime 3)", ac_bbg["regime_3"], c_reg3, "--", "d"),
    ]:
        ys = [ac_dict[str(lag)]["autocorrelation"] for lag in lags]
        ax_ac.plot(
            lag_arr,
            ys,
            color=color,
            linestyle=ls,
            marker=marker,
            markersize=5,
            linewidth=1.3,
            label=series_lbl,
        )
    ax_ac.set_xticks(lag_arr)
    ax_ac.set_ylim(-0.05, 0.92)
    ax_ac.set_title(r"(b) Within-Regime Autocorrelation $\hat{\rho}(\ell)$ on Overlap Sample", fontsize=10.5)
    ax_ac.set_xlabel(r"Lag $\ell$ (trading days)")
    ax_ac.set_ylabel(r"Sample autocorrelation $\hat{\rho}(\ell)$")
    ax_ac.spines["top"].set_visible(False)
    ax_ac.spines["right"].set_visible(False)
    ax_ac.grid(bool(plot_cfg["show_grid"]))
    ax_ac.legend(frameon=False, loc="upper right", ncol=2, fontsize=8.0)

    figures_dir = run_dir / "figures"
    figures_dir.mkdir(parents=True, exist_ok=True)
    figure_path = figures_dir / bbg_cfg["diagnostics_plot_filename"]
    fig.tight_layout()
    fig.savefig(figure_path, dpi=int(plot_cfg["dpi"]), bbox_inches="tight")
    plt.close(fig)
    return figure_path


def main():
    code_root = Path(__file__).resolve().parents[2]
    run_directory = code_root / "output" / "cpr_deviation"
    render_combined_deviation_plot(run_directory=run_directory)
    render_cpr_deviation_plot(run_directory=run_directory)
    write_autocorrelation_summary(run_directory=run_directory)
    render_bloomberg_comparison_plot(run_directory=run_directory)
    render_bloomberg_diagnostics_plot(run_directory=run_directory)
    write_bloomberg_comparison_summary(run_directory=run_directory)


if __name__ == "__main__":
    main()
