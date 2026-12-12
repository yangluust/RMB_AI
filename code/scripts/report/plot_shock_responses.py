import csv
import json
from pathlib import Path

import matplotlib.pyplot as plt

SHOCK_LABELS = {
    "y_T": r"$y_{T,t}-\bar y_T$",
    "n": r"$n_t$",
    "mu": r"$\mu_t-\bar\mu$",
}
PERSISTENCE_SYMBOLS = {"y_T": r"\rho_y", "n": r"\rho_n", "mu": r"\rho_\mu"}
RESPONSE_LABELS = {
    "c_T": r"$c_{T,t}-\bar c_T$",
    "M": r"$M_t-\bar M$",
    "B_dollar": r"$B^{\$}_t-\bar B^{\$}$",
}
LINE_STYLES = ("-", "--", ":", "-.")


def main():
    code_root = Path(__file__).resolve().parents[2]
    run_directory = code_root / "output" / "shock_responses"
    with (run_directory / "responses.csv").open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    with (run_directory / "run_record.json").open(encoding="utf-8") as handle:
        run_record = json.load(handle)
    zero_tolerance = run_record["config"]["parameters"]["solver"]["absolute_residual_tolerance"]
    output_directory = run_directory / "figures"
    output_directory.mkdir(parents=True, exist_ok=True)
    for shock in SHOCK_LABELS:
        _draw(
            cases=_cases(rows=rows, shock=shock),
            shock=shock,
            zero_tolerance=zero_tolerance,
            path=output_directory / f"{shock}.pdf",
        )


def _cases(*, rows, shock):
    cases = {}
    for row in rows:
        if row["shock"] == shock:
            cases.setdefault(row["persistence"], []).append(row)
    if not cases:
        raise ValueError(f"responses.csv has no rows for the {shock} shock")
    if len(cases) > len(LINE_STYLES):
        raise ValueError(f"the figure draws at most {len(LINE_STYLES)} persistence values")
    return cases


def _draw(*, cases, shock, zero_tolerance, path):
    panels = {shock: SHOCK_LABELS[shock], **RESPONSE_LABELS}
    figure, grid = plt.subplots(nrows=2, ncols=2, figsize=(6.6, 4.6), sharex=True)
    innovation_size = max(
        abs(float(row[shock])) for case_rows in cases.values() for row in case_rows
    )
    for axes, (variable, label) in zip(grid.flat, panels.items(), strict=True):
        largest = 0.0
        for line_style, (persistence, case_rows) in zip(LINE_STYLES, cases.items()):
            values = [float(row[variable]) for row in case_rows]
            largest = max(largest, max(abs(value) for value in values))
            axes.plot(
                [int(row["t"]) for row in case_rows],
                values,
                color="black",
                linewidth=1.2,
                linestyle=line_style,
                label=rf"${PERSISTENCE_SYMBOLS[shock]}={persistence}$",
            )
        if largest <= zero_tolerance:
            axes.set_ylim(-innovation_size, innovation_size)
        axes.set_ylabel(label)
        axes.ticklabel_format(axis="y", style="sci", scilimits=(0, 0), useMathText=True)
        axes.grid(False)
    grid[0, 0].legend(frameon=False)
    for axes in grid[1]:
        axes.set_xlabel(r"$t$")
    figure.tight_layout()
    figure.savefig(path)
    plt.close(figure)


if __name__ == "__main__":
    main()
