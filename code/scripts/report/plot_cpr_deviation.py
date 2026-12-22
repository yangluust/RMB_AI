from datetime import date, datetime
import json
from pathlib import Path

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import openpyxl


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
            cell_date = row[date_idx]
            if isinstance(cell_date, datetime):
                dates.append(cell_date.date())
            elif isinstance(cell_date, date):
                dates.append(cell_date)
            else:
                dates.append(date.fromisoformat(str(cell_date)))
            val = row[dev_idx]
            deviations.append(np.nan if val is None else float(val))
        return dates, np.array(deviations, dtype=float)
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


def main():
    code_root = Path(__file__).resolve().parents[2]
    render_combined_deviation_plot(
        run_directory=code_root / "output" / "cpr_deviation",
    )


if __name__ == "__main__":
    main()
