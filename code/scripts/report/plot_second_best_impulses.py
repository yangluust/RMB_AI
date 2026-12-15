import csv
import json
from pathlib import Path

import matplotlib.pyplot as plt

SHOCKS = ("endowment", "noise_inflow", "household_deposits")
PANEL_SPECS = (
    ("c_T", "c_T", r"$(c_{T,t}-\bar c_T)/\bar c_T\ (\%)$"),
    ("E_hat", "E", r"$E_t-1\ (\%)$"),
    ("B", "B_dollar", r"$(B^{\$}_t-\bar B^{\$})/\bar B^{\$}\ (\%)$"),
    ("M", "M", r"$(M_t-\bar M)/\bar M\ (\%)$"),
)
POLICY_STYLES = (
    ("FI", "full_information", {"label": "FI", "color": "black", "linestyle": "-", "linewidth": 1.3}),
    ("SB-0", "prices", {"label": "SB-0", "color": "#1f77b4", "linestyle": "--", "linewidth": 1.3}),
    ("SB-C", "prices", {"label": "SB-C", "color": "#d62728", "linestyle": "-.", "linewidth": 1.3}),
    ("MPE", "prices", {"label": "MPE", "color": "#2ca02c", "linestyle": ":", "linewidth": 1.6}),
)


def main():
    code_root = Path(__file__).resolve().parents[2]
    run_directory = code_root / "output" / "second_best"
    with (run_directory / "impulses.csv").open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    with (run_directory / "run_record.json").open(encoding="utf-8") as handle:
        run_record = json.load(handle)

    steady_state = _require_steady_state(run_record=run_record)
    zero_tolerance = run_record["config"]["second_best"]["tolerances"]["gap"]
    cases = [item["name"] for item in run_record["config"]["second_best"]["persistence_cases"]]
    output_directory = run_directory / "figures"
    output_directory.mkdir(parents=True, exist_ok=True)

    for case_name in cases:
        for shock in SHOCKS:
            series = _select_series(rows=rows, case_name=case_name, shock=shock)
            _draw(
                series=series,
                steady_state=steady_state,
                zero_tolerance=zero_tolerance,
                path=output_directory / f"{case_name}_{shock}.pdf",
            )


def _require_steady_state(*, run_record):
    steady_state = run_record.get("steady_state")
    if not isinstance(steady_state, dict):
        raise ValueError("run_record.json is missing required 'steady_state' denominators")
    denominators = {}
    for _col, key, _label in PANEL_SPECS:
        value = steady_state.get(key)
        if value is None or float(value) <= 0.0:
            raise ValueError(f"run_record.json steady_state.{key} must be a positive number")
        denominators[key] = float(value)
    return denominators


def _select_series(*, rows, case_name, shock):
    selected = {}
    for policy, info, _style in POLICY_STYLES:
        subset = [
            row
            for row in rows
            if row["case"] == case_name
            and row["shock"] == shock
            and row["information"] == info
            and row["policy"] == policy
        ]
        if not subset:
            raise ValueError(
                f"impulses.csv has no rows for case={case_name}, shock={shock}, "
                f"information={info}, policy={policy}"
            )
        subset.sort(key=lambda row: int(row["date"]))
        selected[policy] = subset
    return selected


def _draw(*, series, steady_state, zero_tolerance, path):
    figure, grid = plt.subplots(nrows=2, ncols=2, figsize=(6.8, 4.8), sharex=True)
    for axes, (variable, scale_key, label) in zip(grid.flat, PANEL_SPECS, strict=True):
        scale = 100.0 / steady_state[scale_key]
        largest = 0.0
        for policy, _info, style in POLICY_STYLES:
            case_rows = series[policy]
            dates = [int(row["date"]) for row in case_rows]
            values = [float(row[variable]) * scale for row in case_rows]
            largest = max(largest, max(abs(v) for v in values))
            axes.plot(dates, values, **style)
        if largest <= zero_tolerance * scale:
            axes.set_ylim(-0.01, 0.01)
        axes.set_ylabel(label)
        axes.ticklabel_format(axis="y", style="sci", scilimits=(-3, 4), useMathText=True)
        axes.grid(False)
    grid[0, 0].legend(frameon=False, ncol=2, fontsize=8.5)
    for axes in grid[1]:
        axes.set_xlabel(r"$t$")
    figure.tight_layout()
    figure.savefig(path)
    plt.close(figure)


if __name__ == "__main__":
    main()
