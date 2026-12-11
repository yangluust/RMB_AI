from pathlib import Path

import matplotlib.pyplot as plt

from full_information_equilibrium.comparative_statics import (
    exchange_rate_against_reserves,
    exchange_rate_against_rho,
    load_baseline,
    narrow_money_against_dollar_reserves,
)


def main():
    code_root = Path(__file__).resolve().parents[2]
    baseline = load_baseline(config_directory=code_root / "config")
    steady_state = baseline["steady_state"]
    reserve_ratios = [0.14 + 0.01 * step for step in range(57)]
    rhos = [40 + 5 * step for step in range(53)]
    output_directory = code_root / "output" / "steady_state" / "figures"
    output_directory.mkdir(parents=True, exist_ok=True)
    _draw(
        points=exchange_rate_against_reserves(baseline=baseline, reserve_ratios=reserve_ratios),
        horizontal="M",
        vertical="S",
        marker=(steady_state["M"], steady_state["S"]),
        horizontal_label=r"$M$",
        vertical_label=r"$S$",
        path=output_directory / "s_m.pdf",
    )
    _draw(
        points=narrow_money_against_dollar_reserves(baseline=baseline, reserve_ratios=reserve_ratios),
        horizontal="M",
        vertical="B_dollar",
        marker=(steady_state["M"], steady_state["B_dollar"]),
        horizontal_label=r"$M$",
        vertical_label=r"$B^{\$}$",
        path=output_directory / "m_b.pdf",
    )
    _draw(
        points=exchange_rate_against_rho(baseline=baseline, rhos=rhos),
        horizontal="rho",
        vertical="S",
        marker=(baseline["parameters"]["rho"], steady_state["S"]),
        horizontal_label=r"$\rho$",
        vertical_label=r"$S$",
        path=output_directory / "s_rho.pdf",
    )


def _draw(*, points, horizontal, vertical, marker, horizontal_label, vertical_label, path):
    figure, axes = plt.subplots(figsize=(4.4, 3.3))
    axes.plot(
        [point[horizontal] for point in points],
        [point[vertical] for point in points],
        color="black",
        linewidth=1.2,
    )
    axes.scatter([marker[0]], [marker[1]], color="black", s=18, zorder=3)
    axes.set_xlabel(horizontal_label)
    axes.set_ylabel(vertical_label)
    axes.grid(False)
    figure.tight_layout()
    figure.savefig(path)
    plt.close(figure)


if __name__ == "__main__":
    main()
