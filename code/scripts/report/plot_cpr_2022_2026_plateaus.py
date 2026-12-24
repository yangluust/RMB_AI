import csv
from datetime import date, timedelta
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np

from cpr_deviation import load_bloomberg_consensus_workbook


def _load_aligned_spot(*, csv_path):
    spot = {}
    with Path(csv_path).open("r", encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            d = date.fromisoformat(row["Date"])
            cny = float(row["usdcny_t173"]) if row["usdcny_t173"] != "" else None
            spot[d] = cny
    return spot


def render_cpr_2022_2026_plateaus_plot(*, run_directory):
    run_dir = Path(run_directory).resolve()
    with (run_dir / "run_record.json").open("r", encoding="utf-8") as handle:
        run_record = json.load(handle)

    results_path = Path(run_record["artifacts"]["results_json"])
    with results_path.open("r", encoding="utf-8") as handle:
        results = json.load(handle)

    cfg = run_record["config"]
    plot_cfg = cfg["plot"]
    pl_cfg = cfg["plateau_detection"]

    bbg_data = load_bloomberg_consensus_workbook(
        path=Path(run_record["artifacts"]["bloomberg_workbook"]),
        sheet_name=cfg["paths"]["bloomberg_sheet_name"],
    )
    cpr_by_date = bbg_data["cpr_by_date"]
    fc_by_date = bbg_data["forecast_by_date"]
    spot_by_date = _load_aligned_spot(
        csv_path=Path(run_record["artifacts"]["aligned_cny_cnh_csv"]),
    )

    start_d = date.fromisoformat(pl_cfg["start_date"])
    dates = sorted(d for d in cpr_by_date if d >= start_d)
    cpr = np.asarray([cpr_by_date[d] for d in dates], dtype=float)
    fc = np.asarray([fc_by_date.get(d, np.nan) for d in dates], dtype=float)
    wedge_pips = (cpr - fc) * 1e4

    spot_dates = [d for d in dates if d in spot_by_date and spot_by_date[d] is not None]
    spot_cny = np.asarray([spot_by_date[d] for d in spot_dates], dtype=float)

    plateaus = results["plateau_detection"]["plateaus"]
    highlight_segments = pl_cfg["highlight_segments"]

    plt.rcParams.update(
        {
            "font.family": "serif",
            "mathtext.fontset": "cm",
            "axes.spines.top": False,
            "axes.spines.right": False,
        }
    )

    fig, (ax1, ax2) = plt.subplots(
        2,
        1,
        figsize=(float(plot_cfg["figure_width"]), float(plot_cfg["figure_height"])),
        dpi=int(plot_cfg["dpi"]),
        sharex=True,
        gridspec_kw={"height_ratios": [1.55, 1.0], "hspace": 0.12},
    )

    shade_color = plot_cfg["plateau_shade_color"]
    for p_info in plateaus:
        p_start = date.fromisoformat(p_info["start_date"])
        p_end = date.fromisoformat(p_info["end_date"])
        ax1.axvspan(p_start, p_end, color=shade_color, alpha=0.45, linewidth=0, zorder=1)
        ax2.axvspan(p_start, p_end, color=shade_color, alpha=0.45, linewidth=0, zorder=1)

    boundary_dates = set()
    for seg in highlight_segments:
        boundary_dates.add(date.fromisoformat(seg["start_date"]))
        boundary_dates.add(date.fromisoformat(seg["end_date"]))
    # Avoid drawing duplicate adjacent day lines (e.g., 2022-12-04 and 2022-12-05)
    sorted_bounds = sorted(boundary_dates)
    filtered_bounds = []
    for bd in sorted_bounds:
        if filtered_bounds and (bd - filtered_bounds[-1]).days <= 1:
            continue
        filtered_bounds.append(bd)

    for b_date in filtered_bounds:
        ax1.axvline(b_date, color=plot_cfg["boundary_color"], linestyle="--", linewidth=0.9, zorder=2)
        ax2.axvline(b_date, color=plot_cfg["boundary_color"], linestyle="--", linewidth=0.9, zorder=2)

    upper_band = 1.02 * cpr
    ax1.plot(
        dates,
        upper_band,
        color=plot_cfg["band_color"],
        linestyle=":",
        linewidth=1.0,
        label=r"$1.02\,S_t^{CP}$ (+2% band)",
        zorder=2,
    )
    ax1.plot(
        spot_dates,
        spot_cny,
        color=plot_cfg["spot_color"],
        linewidth=1.05,
        alpha=0.85,
        label=r"Onshore spot $S_t^{\mathrm{CNY}}$ (16:30 BJ)",
        zorder=3,
    )
    ax1.plot(
        dates,
        cpr,
        color=plot_cfg["cpr_color"],
        linewidth=1.8,
        label=r"PBOC CPR $S_t^{CP}$",
        zorder=4,
    )
    max_rng = float(pl_cfg["max_range_rmb"])
    win_d = int(pl_cfg["window_days"])
    ax1.fill_between(
        [],
        [],
        [],
        color=shade_color,
        alpha=0.45,
        label=rf"Near-constant $S_t^{{CP}}$ plateau ({win_d}d range $\leq {max_rng:.3f}$)",
    )

    y_min = float(plot_cfg["y_min"])
    y_max = float(plot_cfg["y_max"])
    ax1.set_ylabel(r"USD/CNY (RMB per USD)", fontsize=10.5)
    ax1.set_ylim(y_min, y_max)
    ax1.grid(bool(plot_cfg["show_grid"]))
    ax1.legend(
        loc="lower center",
        bbox_to_anchor=(0.5, 1.01),
        frameon=False,
        fontsize=9,
        ncol=4,
    )

    seg_end_max = None
    for seg in highlight_segments:
        s_d = date.fromisoformat(seg["start_date"])
        e_d = date.fromisoformat(seg["end_date"])
        if seg_end_max is None or e_d > seg_end_max:
            seg_end_max = e_d
        mid_d = date.fromordinal(int(round(0.5 * (s_d.toordinal() + e_d.toordinal()))))
        ax1.text(
            mid_d,
            y_max - 0.025,
            seg["label"],
            fontsize=8.2,
            fontweight="bold",
            color="#444444",
            va="top",
            ha="center",
        )

    for p_info in plateaus:
        p_start = date.fromisoformat(p_info["start_date"])
        p_end = date.fromisoformat(p_info["end_date"])
        mid_d = date.fromordinal(int(round(0.5 * (p_start.toordinal() + p_end.toordinal()))))
        y_lbl = (y_max - 0.135) if (seg_end_max is not None and mid_d <= seg_end_max) else (y_max - 0.035)
        ax1.text(
            mid_d,
            y_lbl,
            p_info["id"],
            fontsize=8.5,
            fontweight="bold",
            color="#8a4b08",
            ha="center",
            va="top",
        )

    ax2.axhline(0.0, color="#666666", linewidth=0.8, zorder=2)
    ax2.plot(
        dates,
        wedge_pips,
        color=plot_cfg["cpr_color"],
        linewidth=1.1,
        label=r"$S_t^{CP} - \mathrm{FCCNYFIX}_t$",
        zorder=3,
    )
    ax2.fill_between(
        dates,
        wedge_pips,
        0.0,
        where=wedge_pips < 0.0,
        color=plot_cfg["cpr_color"],
        alpha=0.14,
        interpolate=True,
        zorder=2,
    )
    ax2.fill_between(
        dates,
        wedge_pips,
        0.0,
        where=wedge_pips > 0.0,
        color=plot_cfg["spot_color"],
        alpha=0.14,
        interpolate=True,
        zorder=2,
    )
    ax2.set_ylabel(r"$S_t^{CP} - \mathrm{FCCNYFIX}_t$ (pips)", fontsize=10.5)
    ax2.set_xlabel("Date", fontsize=10.5)
    ax2.grid(bool(plot_cfg["show_grid"]))
    ax2.legend(loc="lower right", frameon=False, fontsize=9)

    ax2.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1, 4, 7, 10]))
    ax2.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
    plt.setp(ax2.get_xticklabels(), rotation=30, ha="right", fontsize=9)
    x_left = start_d - timedelta(days=int(plot_cfg["x_pad_days_left"]))
    x_right = date.fromisoformat(plot_cfg["x_end_date"])
    ax1.set_xlim(x_left, x_right)

    fig.suptitle(
        r"PBOC Central Parity Rate ($S_t^{CP}$), Onshore Spot ($S_t^{\mathrm{CNY}}$), and Fixing Wedge (2022–2026)",
        fontsize=12,
        y=1.01,
    )

    figures_dir = run_dir / "figures"
    figures_dir.mkdir(parents=True, exist_ok=True)
    figure_path = figures_dir / plot_cfg["filename"]
    fig.savefig(figure_path, dpi=int(plot_cfg["dpi"]), bbox_inches="tight")
    plt.close(fig)
    return figure_path


def main():
    code_root = Path(__file__).resolve().parents[2]
    run_directory = code_root / "output" / "cnh_cny_cpr_spread"
    render_cpr_2022_2026_plateaus_plot(run_directory=run_directory)


if __name__ == "__main__":
    main()
