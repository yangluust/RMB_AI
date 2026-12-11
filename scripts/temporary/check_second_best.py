"""Temporary numerical check of the second-best closed forms (SB-1) to (SB-4).

Not part of the pipeline. It checks hand algebra, not the model:

1. Markets are cleared date by date from the first-order conditions (L3)
   to (L10) of docs/equilibrium-working-document.md, Section 1.9, given
   the instruments set by (SB-3) and (SB-4). The result is compared with
   the closed forms: the surprise system (i) to (iii) and (SB-1).
2. Put in levels, the same paths satisfy the exact conditions (E1) to (E8)
   up to a residual that falls by four when small shocks are halved.
3. The signal innovations are uncorrelated with lagged information.

It then prints, for illustrative persistence and variances that the source
does not give: the date-0 responses from the steady state, the paths after
one innovation under the price information, the oracle and full
information, and the signs of the date-0 rule coefficients on a grid.

Run from code/:
    uv run python ../scripts/temporary/check_second_best.py
"""

import itertools
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from full_information_equilibrium.equilibrium import OPTION_A, OPTION_B, validate
from full_information_equilibrium.steady_state import (
    compute_steady_state,
    steady_state_target,
)

CONFIG = Path(__file__).resolve().parents[2] / "code" / "config"

# Illustrative values for this check only. The source gives none of them.
PERSISTENCE_CASES = (
    {"rho_y": 0.9, "rho_n": 0.5, "rho_mu": 0.7},
    {"rho_y": 0.995, "rho_n": 0.9, "rho_mu": 0.7},
)
RELATIVE_SD = {"y_T": 0.01, "n": 0.01, "mu": 0.01}  # of y_T_bar, D_bar, mu_bar
SCAN_RHO_Y = (0.5, 0.9, 0.99, 0.999)
SCAN_RHO_N = (0.0, 0.5, 0.9, 0.99)
SCAN_RHO_MU = 0.7
SCAN_SD_RATIOS = (0.1, 1 / 3, 1.0, 3.0, 10.0)  # of the noise and mu sd to the y_T sd
SHOCK_SCALES = (1.0, 1 / 2, 1 / 4, 1 / 8, 1 / 16, 1 / 32)
REPORT_DATES = (0, 1, 2, 5, 20, 100, 400)
IMPULSE_SIZE = 1.0e-4  # dollars; the paths are reported per dollar
LINEAR_TOLERANCE = 1.0e-12
EXACT_ZERO = 1.0e-13
INFORMATION = ("prices", "oracle")


def load_config():
    parameters, _initial, _paths, continuation, _loaded = validate(
        parameters_path=CONFIG / "parameters.yaml",
        initial_conditions_path=CONFIG / "initial-conditions.yaml",
        exogenous_path_path=CONFIG / "exogenous-path.yaml",
    )
    exchange_rate, _ = steady_state_target(steady_state_path=CONFIG / "steady-state.yaml")
    steady = compute_steady_state(
        exchange_rate=exchange_rate,
        reserve_ratio=parameters["x_bar"],
        endowment=continuation["y_T_bar"],
        liquidity_coefficient=continuation["mu_bar"],
        parameters=parameters,
    )["steady_state"]
    return parameters, continuation, steady


def cost_functions(*, parameters):
    """The marginal cost, the wedge, and the parity point 1 + phi_x = beta."""
    family = parameters["family"]
    beta = parameters["beta"]
    if family == OPTION_A:

        def phi(x, lam):
            return lam * (1 - x) ** 2 / (1 - lam * x)

        def phi_x(x, lam):
            return -(1 - ((1 - lam) / (1 - lam * x)) ** 2)

        def parity_lambda(x):
            return (1 - beta**0.5) / (1 - x * beta**0.5)

    elif family == OPTION_B:
        lambda_1 = parameters["lambda_1"]
        lambda_3 = parameters["lambda_3"]
        rho = parameters["rho"]

        def phi(x, lam):
            return lam * (1 - x) ** lambda_3

        def phi_x(x, lam):
            return -rho * lam * x * (1 - x) ** lambda_1

        def parity_lambda(x):
            return (1 - beta) / (rho * x * (1 - x) ** lambda_1)

    else:
        raise ValueError(f"unknown phi.family: {family}")

    def psi(x, lam):
        return phi(x, lam) - x * phi_x(x, lam)

    return phi_x, psi, parity_lambda


def complex_step(*, function, at):
    step = 1.0e-30
    return function(complex(at, step)).imag / step


def build_model(*, parameters, continuation, steady, persistence, relative_sd):
    beta = parameters["beta"]
    R = parameters["R_dollar"]
    if abs(beta * R - 1) > 1.0e-12:
        raise ValueError("the check requires beta * R_dollar = 1")
    phi_x, psi, parity_lambda = cost_functions(parameters=parameters)
    x_bar, lam, psi_bar, Rd = steady["x"], steady["lambda"], steady["psi"], steady["R_d"]
    if (
        abs(phi_x(x_bar, lam) + 1 - beta) > 1.0e-12
        or abs(psi(x_bar, lam) - psi_bar) > 1.0e-12
        or abs(parity_lambda(x_bar) - lam) > 1.0e-12
    ):
        raise ValueError("the cost functions do not reproduce the parity point")
    phi_xx = complex_step(function=lambda x: phi_x(x, lam), at=x_bar)
    psi_x = complex_step(function=lambda x: psi(x, lam), at=x_bar)
    # The slope of the wedge along the parity locus.
    zeta = complex_step(function=lambda x: psi(x, parity_lambda(x)), at=x_bar)
    S, c, d_h, d_f, D = steady["S"], steady["c_T"], steady["d_h"], steady["d_f"], steady["D"]
    kappa = d_f / S
    eta = Rd / (R - Rd)
    theta_0 = Rd * kappa / c
    theta = (R - 1) * theta_0 / R
    Theta = kappa * eta / c
    omega = -beta * psi_x / phi_xx
    k_E = 1 + omega / psi_bar
    chi = phi_xx * x_bar / (beta * D)
    rho_y, rho_n, rho_mu = persistence["rho_y"], persistence["rho_n"], persistence["rho_mu"]
    sd = np.array(
        [
            relative_sd["y_T"] * continuation["y_T_bar"],
            relative_sd["n"] * D,
            relative_sd["mu"] * continuation["mu_bar"],
        ]
    )
    transition = np.array(
        [[rho_y, 0, 0, 0], [0, rho_n, 0, 0], [0, 0, rho_mu, 0], [0, 1, 0, 0]],
        dtype=float,
    )
    loading = np.array([[1, 0, 0], [0, 1, 0], [0, 0, 1], [0, 0, 0]], dtype=float)
    observation = np.array(
        [[0, 1, 1 / psi_bar, 0], [1, 1 / S, 0, -Rd / S]],
        dtype=float,
    )
    # Rows: the martingale step of target consumption, the balance of
    # payments surprise, and the basis. Unknowns: (a, z, E_hat).
    surprise_matrix = np.array(
        [
            [-R * (1 + theta), 1.0, -(R - 1) * Rd * kappa],
            [1 + theta_0, Theta, kappa * (omega / psi_bar + Rd)],
            [chi * d_f / c, chi * d_f * eta / c, 1 + chi * D * k_E],
        ]
    )
    return SimpleNamespace(
        beta=beta, R=R, gamma=parameters["gamma"], K=parameters["iota"] * parameters["y_NT"],
        S=S, c=c, x=x_bar, lam=lam, psi=psi_bar, Rd=Rd, d_h=d_h, d_f=d_f, D=D,
        M=steady["M"], B=steady["B_dollar"], y=continuation["y_T_bar"], mu=continuation["mu_bar"],
        phi_x=phi_x, psi_function=psi, phi_xx=phi_xx, psi_x=psi_x, zeta=zeta,
        kappa=kappa, eta=eta, theta_0=theta_0, theta=theta, Theta=Theta,
        omega=omega, k_E=k_E, chi=chi,
        rho_y=rho_y, rho_n=rho_n, rho_mu=rho_mu, sd=sd,
        transition=transition, observation=observation,
        innovation_covariance=loading @ np.diag(sd**2) @ loading.T,
        loading=loading, surprise_matrix=surprise_matrix,
        # Y_t = surplus_weights @ belief, the present value of the future
        # external surplus under the belief.
        surplus_weights=np.array(
            [rho_y / (R - rho_y), -(Rd - rho_n) / ((R - rho_n) * S), 0.0, 0.0]
        ),
    )


def filter_step(*, model, mean, covariance, signal):
    predicted_mean = model.transition @ mean
    predicted = model.transition @ covariance @ model.transition.T + model.innovation_covariance
    innovation = signal - model.observation @ predicted_mean
    gain = predicted @ model.observation.T @ np.linalg.inv(
        model.observation @ predicted @ model.observation.T
    )
    updated = (np.eye(len(mean)) - gain @ model.observation) @ predicted
    return predicted_mean + gain @ innovation, (updated + updated.T) / 2, innovation, gain


def solve_surprises(*, model, u_D, u_B, news):
    right_side = np.array([-(model.R - 1) * news, u_B, model.chi * u_D])
    return np.linalg.solve(model.surprise_matrix, right_side)


def dollar_reserve_rule(*, model, B_now, belief, c_p, z, E_hat):
    """(SB-3)."""
    expected_surplus = model.rho_y * belief[0] - (model.Rd - model.rho_n) * belief[1] / model.S
    return (
        model.R * B_now
        + expected_surplus
        - c_p
        + (model.theta_0 + model.Rd * model.Theta) * z
        + model.kappa * model.R * model.omega / model.psi * E_hat
    )


def cnh_reserve_rule(*, model, v_D, belief, c_p):
    """(SB-4)."""
    return model.x * (
        model.rho_mu * v_D + (model.rho_n - model.rho_mu) * belief[1] - model.d_f / model.c * c_p
    )


def first_order_conditions(*, model, unknowns, given):
    """Sections 1.4 to 1.9 of the working document at one date.

    The unknowns are (c, E_hat, c_p). The instruments B_now and M_now are
    given. Returns the residuals of (L9), (L10), and (SB-2), and the
    variables that the unknowns imply.
    """
    m = model
    c, E_hat, c_p = unknowns
    S_hat = -c / m.c
    S_next = -c_p / m.c
    x_dev = -(m.beta / m.phi_xx) * E_hat
    psi_dev = m.psi_x * x_dev
    Rd_dev = m.Rd * E_hat - m.R * psi_dev
    d_h_dev = given["mu"] / m.psi - m.d_h * (E_hat + psi_dev / m.psi)
    d_f_dev = m.d_f * (
        S_hat - E_hat + m.eta * (S_hat - S_next) - m.R / (m.R - m.Rd) * psi_dev
    )
    D_dev = d_h_dev + d_f_dev + given["n"]
    A_k = given["B_now"] - (m.d_f * (E_hat - S_hat) + d_f_dev) / m.S
    residuals = np.array(
        [
            m.D * x_dev - (given["M_now"] - m.x * D_dev),
            (given["y"] + m.c * S_hat)
            - (
                given["B_now"]
                - m.R * given["B_prev"]
                - (
                    (1 - m.Rd) * m.d_f * (E_hat - S_hat)
                    + (d_f_dev + given["n"])
                    - m.Rd * (given["d_f_prev"] + given["n_prev"])
                    - m.d_f * given["Rd_prev"]
                )
                / m.S
            ),
            c_p - (m.R - 1) * (A_k + given["Y"]),
        ]
    )
    variables = {
        "S_hat": S_hat, "S_next": S_next, "x_dev": x_dev, "Rd_dev": Rd_dev,
        "d_h_dev": d_h_dev, "d_f_dev": d_f_dev, "D_dev": D_dev, "A_k": A_k,
    }
    return residuals, variables


def clear_markets(*, model, given):
    """Solve the three first-order conditions, which are linear in the unknowns."""
    base, _ = first_order_conditions(model=model, unknowns=np.zeros(3), given=given)
    matrix = np.column_stack(
        [
            first_order_conditions(model=model, unknowns=unit, given=given)[0] - base
            for unit in np.eye(3)
        ]
    )
    unknowns = np.linalg.solve(matrix, -base)
    _, variables = first_order_conditions(model=model, unknowns=unknowns, given=given)
    return unknowns, variables


def run_path(*, model, draws, information):
    """Clear markets date by date under (SB-3) and (SB-4).

    With information "prices" the belief is the posterior mean given the two
    signals. With "oracle" it is the true state, at the same one-date delay.
    Each record holds the outcome of one date, its gap from the closed
    forms, and its residuals in the exact conditions.
    """
    if information not in INFORMATION:
        raise ValueError(f"unknown information: {information}")
    m = model
    state, mean, covariance, belief = np.zeros(4), np.zeros(4), np.zeros((4, 4)), np.zeros(4)
    c_p_prev = Y_prev = A_k_prev = B_now = B_prev = M_now = 0.0
    d_f_prev = n_prev = Rd_prev = 0.0
    previous_innovation = np.zeros(2)
    records = []
    for draw in draws:
        state = m.transition @ state + m.loading @ draw
        y, n, mu = state[0], state[1], state[2]
        signal = m.observation @ state
        lagged_information = np.concatenate([previous_innovation, belief])
        expected_belief = m.transition @ belief
        u = signal - m.observation @ expected_belief
        mean, covariance, _innovation, _gain = filter_step(
            model=m, mean=mean, covariance=covariance, signal=signal
        )
        belief = mean if information == "prices" else state
        Y = m.surplus_weights @ belief
        # Market clearing from the first-order conditions, given the
        # instruments set one date earlier by (SB-3) and (SB-4).
        (c, E_hat, c_p), variables = clear_markets(
            model=m,
            given={
                "y": y, "n": n, "mu": mu, "Y": Y, "B_now": B_now, "B_prev": B_prev,
                "M_now": M_now, "d_f_prev": d_f_prev, "n_prev": n_prev, "Rd_prev": Rd_prev,
            },
        )
        z = c - c_p
        S_hat, S_next, A_k = variables["S_hat"], variables["S_next"], variables["A_k"]
        d_f_dev, d_h_dev = variables["d_f_dev"], variables["d_h_dev"]
        D_dev, Rd_dev, x_dev = variables["D_dev"], variables["Rd_dev"], variables["x_dev"]
        # The closed forms: the surprise system (i) to (iii) and (SB-1).
        news = signal[1] + Y - m.R * Y_prev
        a_closed, z_closed, E_closed = solve_surprises(model=m, u_D=u[0], u_B=u[1], news=news)
        gaps = {
            "(i)-(iii): a": (c - c_p_prev) - a_closed,
            "(i)-(iii): z": z - z_closed,
            "(i)-(iii): E_hat": E_hat - E_closed,
            "SB-1": A_k
            - (
                m.R * A_k_prev
                + signal[1]
                - c
                - m.theta_0 * (c - c_p_prev)
                - m.Rd * m.kappa * E_hat
            ),
            "news linear in u": news - (u[1] + m.surplus_weights @ (belief - expected_belief)),
        }
        # The same date in levels, in the exact conditions (E1) to (E8).
        S_level, E_level, x_level = m.S * (1 + S_hat), 1 + E_hat, m.x + x_dev
        d_f_level, d_h_level = m.d_f + d_f_dev, m.d_h + d_h_dev
        psi_level = m.psi_function(x_level, m.lam)
        exact = {
            "E1": S_level * (m.c + c) - m.K,
            "E2": E_level * (1 + m.phi_x(x_level, m.lam)) - m.beta,
            "E3": (m.Rd + Rd_dev) - E_level * m.R * (1 - psi_level),
            "E4": E_level * psi_level * d_h_level - (m.mu + mu),
            "E5": (m.D + D_dev) - d_h_level - d_f_level - n,
            "E6": x_level * (m.D + D_dev) - (m.M + M_now),
            "E7x": E_level / S_level
            - (m.Rd + Rd_dev) / m.R / (m.S * (1 + S_next))
            - m.gamma / d_f_level,
            "E8": S_level * (m.y + y)
            - m.K
            - S_level * ((m.B + B_now) - m.R * (m.B + B_prev))
            + E_level
            * ((d_f_level + n) - (m.Rd + Rd_prev) * (m.d_f + d_f_prev + n_prev)),
        }
        records.append(
            {
                "c": c, "c_p": c_p, "S_hat": S_hat, "E_hat": E_hat, "B": B_now, "M": M_now,
                "x_dev": x_dev, "innovation": u, "lagged_information": lagged_information,
                "gaps": gaps, "exact": exact,
            }
        )
        B_next = dollar_reserve_rule(
            model=m, B_now=B_now, belief=belief, c_p=c_p, z=z, E_hat=E_hat
        )
        M_now = cnh_reserve_rule(model=m, v_D=signal[0], belief=belief, c_p=c_p)
        B_prev, B_now = B_now, B_next
        c_p_prev, Y_prev, A_k_prev = c_p, Y, A_k
        d_f_prev, n_prev, Rd_prev = d_f_dev, n, Rd_dev
        previous_innovation = u
    return records


def simulate(*, model, periods, scale, seed):
    draws = np.random.default_rng(seed).standard_normal((periods, 3)) * model.sd * scale
    records = run_path(model=model, draws=draws, information="prices")
    return {
        "linear": {
            name: max(abs(record["gaps"][name]) for record in records)
            for name in records[0]["gaps"]
        },
        "exact": {
            name: max(abs(record["exact"][name]) for record in records)
            for name in records[0]["exact"]
        },
        "innovations": np.array([record["innovation"] for record in records]),
        "lagged_information": np.array([record["lagged_information"] for record in records]),
        "largest_consumption_deviation": max(abs(record["c"]) for record in records) / model.c,
    }


def largest_correlation(*, innovations, lagged_information):
    largest = 0.0
    for column in innovations.T:
        for regressor in lagged_information.T:
            largest = max(largest, abs(np.corrcoef(column, regressor)[0, 1]))
    return largest


def first_date_gain(*, model):
    """The filter gain at the first date from a known state."""
    _mean, _covariance, _innovation, gain = filter_step(
        model=model, mean=np.zeros(4), covariance=np.zeros((4, 4)), signal=np.zeros(2)
    )
    return gain


def unit_shocks(*, model):
    """Innovations worth one dollar each, as states at the first date."""
    return {
        "endowment": np.array([1.0, 0, 0, 0]),
        "noise inflow": np.array([0, model.S, 0, 0]),
        "household deposits": np.array([0, 0, model.psi * model.S, 0]),
    }


def impact(*, model, signal_innovation, belief):
    """Date-0 outcome and date-1 settings from the steady state."""
    m = model
    news = signal_innovation[1] + m.surplus_weights @ belief
    a, z, E_hat = solve_surprises(
        model=m, u_D=signal_innovation[0], u_B=signal_innovation[1], news=news
    )
    c_p = a - z
    return {
        "S_hat": -a / m.c,
        "E_hat": E_hat,
        "c": a,
        "c_p": c_p,
        "expected_S_hat": -c_p / m.c,
        "B_next": dollar_reserve_rule(
            model=m, B_now=0.0, belief=belief, c_p=c_p, z=z, E_hat=E_hat
        ),
        "M_next": cnh_reserve_rule(model=m, v_D=signal_innovation[0], belief=belief, c_p=c_p),
    }


def first_date_rule(*, model):
    """The date-1 settings as linear functions of the two date-0 prices."""
    gain = first_date_gain(model=model)
    unit = [impact(model=model, signal_innovation=e, belief=gain @ e) for e in np.eye(2)]
    prices = np.array([[row["S_hat"] for row in unit], [row["E_hat"] for row in unit]])
    return {
        name: np.array([row[name] for row in unit]) @ np.linalg.inv(prices)
        for name in ("B_next", "M_next", "expected_S_hat")
    }


def first_date_noise_posterior(*, model):
    """(SB-7): the posterior mean of the noise innovation, on (u_D, u_B)."""
    m = model
    var_y, var_n, var_mu = m.sd**2
    determinant = (
        var_mu * var_y / m.psi**2 + var_mu * var_n / (m.psi**2 * m.S**2) + var_n * var_y
    )
    return np.array([var_n * var_y, var_n * var_mu / (m.psi**2 * m.S)]) / determinant


def report_impacts(*, model):
    m = model
    gain = first_date_gain(model=m)
    print("  date-0 posterior means per dollar of innovation: y, n, mu/psi")
    for label, state in unit_shocks(model=m).items():
        y, n, mu, _lagged_n = gain @ (m.observation @ state)
        print(f"    {label:<22}{y:>10.5f}{n:>10.5f}{mu / m.psi:>10.5f}")
    print("  date-0 responses per dollar; B_next and M_next are the date-1 settings")
    header = ("S_hat", "E_hat", "c", "c_p", "B_next", "M_next")
    print("  " + " " * 44 + "".join(f"{name:>12}" for name in header))
    for label, state in unit_shocks(model=m).items():
        u = m.observation @ state
        for information, belief in (("second best", gain @ u), ("oracle", state)):
            row = impact(model=m, signal_innovation=u, belief=belief)
            print(
                f"  {label + ', ' + information:<44}"
                + "".join(f"{row[name]:>12.5f}" for name in header)
            )
    for name, (on_S, on_E) in first_date_rule(model=m).items():
        print(f"  {name} = {on_S:+.5f} * S_hat {on_E:+.5f} * E_hat")


def full_information_path(*, model, state, dates):
    """(FI-19) and (FI-21) to first order: consumption and dollar reserves."""
    m = model
    eps_y, eps_n = state[0], state[1] / m.S
    c = (
        (m.R - 1) / (m.R - m.rho_y) * eps_y + (m.R - 1) / (m.R - m.rho_n) * m.psi * eps_n
    ) / (1 + m.theta)
    path = {}
    for date in dates:
        net_assets = (
            c / (m.R - 1)
            - m.rho_y ** (date + 1) * eps_y / (m.R - m.rho_y)
            - m.R * m.psi / (m.R - m.rho_n) * m.rho_n**date * eps_n
        )
        path[date] = {"c": c, "B": net_assets + m.rho_n**date * eps_n}
    return path


def report_paths(*, model):
    """Paths after one innovation at date 0 and none afterwards."""
    m = model
    print(
        "  paths after one innovation of one dollar at date 0: P prices, O oracle, "
        "FI full information; B is the stock in place at the date"
    )
    header = ("c P", "c O", "c FI", "B P", "B O", "B FI", "E_hat P", "E_hat O")
    for label, state in unit_shocks(model=m).items():
        # The first-order paths are linear in the innovation. A small one
        # keeps the levels inside the domain of the cost function.
        draws = np.zeros((max(REPORT_DATES) + 1, 3))
        draws[0] = IMPULSE_SIZE * state[:3]
        paths = {
            information: run_path(model=m, draws=draws, information=information)
            for information in INFORMATION
        }
        full = full_information_path(model=m, state=state, dates=REPORT_DATES)
        print(f"  {label}")
        print("    date" + "".join(f"{name:>11}" for name in header))
        for date in REPORT_DATES:
            P, O = paths["prices"][date], paths["oracle"][date]
            values = (
                P["c"] / IMPULSE_SIZE, O["c"] / IMPULSE_SIZE, full[date]["c"],
                P["B"] / IMPULSE_SIZE, O["B"] / IMPULSE_SIZE, full[date]["B"],
                P["E_hat"] / IMPULSE_SIZE, O["E_hat"] / IMPULSE_SIZE,
            )
            print(f"    {date:>4}" + "".join(f"{value:>11.5f}" for value in values))


def report_sign_scan(*, parameters, continuation, steady):
    """Signs of the date-0 rule coefficients over persistence and variances."""
    print(
        "\nsigns of the date-0 rule coefficients; in each cell, of the "
        f"{len(SCAN_SD_RATIOS) ** 2} variance combinations, the number with the stated sign"
    )
    counts = {
        "B_next on S_hat < 0": lambda rule: rule["B_next"][0] < 0,
        "B_next on E_hat > 0": lambda rule: rule["B_next"][1] > 0,
        "expected_S_hat on S_hat > 0": lambda rule: rule["expected_S_hat"][0] > 0,
        "expected_S_hat on E_hat > 0": lambda rule: rule["expected_S_hat"][1] > 0,
        "M_next on S_hat < 0": lambda rule: rule["M_next"][0] < 0,
        "M_next on E_hat > 0": lambda rule: rule["M_next"][1] > 0,
    }
    table = {name: {} for name in counts}
    exceptions = {name: {} for name in counts}
    variance_combinations = list(itertools.product(SCAN_SD_RATIOS, SCAN_SD_RATIOS))
    for rho_y, rho_n in itertools.product(SCAN_RHO_Y, SCAN_RHO_N):
        rules = []
        for ratio_n, ratio_mu in variance_combinations:
            base = RELATIVE_SD["y_T"]
            model = build_model(
                parameters=parameters,
                continuation=continuation,
                steady=steady,
                persistence={"rho_y": rho_y, "rho_n": rho_n, "rho_mu": SCAN_RHO_MU},
                relative_sd={"y_T": base, "n": base * ratio_n, "mu": base * ratio_mu},
            )
            rules.append(first_date_rule(model=model))
        for name, has_sign in counts.items():
            table[name][(rho_y, rho_n)] = sum(has_sign(rule) for rule in rules)
            exceptions[name][(rho_y, rho_n)] = frozenset(
                combination
                for combination, rule in zip(variance_combinations, rules)
                if not has_sign(rule)
            )
    for name in counts:
        print(f"  {name}")
        print("    rho_y \\ rho_n" + "".join(f"{rho_n:>8}" for rho_n in SCAN_RHO_N))
        for rho_y in SCAN_RHO_Y:
            print(
                f"    {rho_y:<14}"
                + "".join(f"{table[name][(rho_y, rho_n)]:>8}" for rho_n in SCAN_RHO_N)
            )
        distinct = set(exceptions[name].values())
        if len(distinct) == 1 and next(iter(distinct)):
            listed = ", ".join(
                f"({ratio_n:.2g}, {ratio_mu:.2g})" for ratio_n, ratio_mu in sorted(next(iter(distinct)))
            )
            print(f"    the same exceptions in every cell, (noise ratio, mu ratio): {listed}")


def main():
    parameters, continuation, steady = load_config()
    failures = []
    for persistence in PERSISTENCE_CASES:
        model = build_model(
            parameters=parameters,
            continuation=continuation,
            steady=steady,
            persistence=persistence,
            relative_sd=RELATIVE_SD,
        )
        print(f"\ncase {persistence}")
        print(
            f"  psi_x = {model.psi_x:.6f}, -x_bar*phi_xx = {-model.x * model.phi_xx:.6f}, "
            f"omega = {model.omega:.6f}, beta*x_bar = {model.beta * model.x:.6f}"
        )
        print(
            f"  theta_0 = {model.theta_0:.4f}, Theta = {model.Theta:.2f}, eta = {model.eta:.2f}, "
            f"zeta = {model.zeta:.6f}, psi_bar = {model.psi:.6f}"
        )
        posterior_gap = np.max(
            np.abs(first_date_gain(model=model)[1] - first_date_noise_posterior(model=model))
        )
        print(f"  (SB-7) against the first-date gain: {posterior_gap:.3e}")
        if posterior_gap > LINEAR_TOLERANCE:
            failures.append(f"{persistence}: (SB-7)")
        runs = {
            scale: simulate(model=model, periods=2000, scale=scale, seed=20261211)
            for scale in SHOCK_SCALES
        }
        print("  largest gap between market clearing and the closed forms over 2000 dates")
        for name, value in runs[1.0]["linear"].items():
            print(f"    {name:<20}{value:.3e}")
            if value > LINEAR_TOLERANCE:
                failures.append(f"{persistence}: {name}")
        print(
            "  largest deviation of consumption from the steady state over these dates: "
            f"{runs[1.0]['largest_consumption_deviation']:.3f} of c_bar"
        )
        print(
            "  largest exact residual at shock scale 1, then the ratio of each "
            "residual to the one at half the scale, down to scale 1/32"
        )
        for name in runs[1.0]["exact"]:
            values = [runs[scale]["exact"][name] for scale in SHOCK_SCALES]
            if max(values) < EXACT_ZERO:
                print(f"    {name:<6}{values[0]:>12.3e}   exact")
                continue
            ratios = [values[index] / values[index + 1] for index in range(len(values) - 1)]
            print(
                f"    {name:<6}{values[0]:>12.3e}"
                + "".join(f"{ratio:>8.2f}" for ratio in ratios)
            )
            if not 3.8 < ratios[-1] < 4.2:
                failures.append(f"{persistence}: {name} is not second order")
        long_run = simulate(model=model, periods=20000, scale=1.0, seed=7)
        correlation = largest_correlation(
            innovations=long_run["innovations"][1:],
            lagged_information=long_run["lagged_information"][1:],
        )
        bound = 5 / np.sqrt(len(long_run["innovations"]) - 1)
        print(
            f"  largest correlation of a signal innovation with lagged information: "
            f"{correlation:.4f} (bound {bound:.4f})"
        )
        if correlation > bound:
            failures.append(f"{persistence}: signal innovations are forecastable")
        for information in INFORMATION:
            draws = np.random.default_rng(3).standard_normal((2000, 3)) * model.sd
            records = run_path(model=model, draws=draws, information=information)
            largest = max(abs(value) for record in records for value in record["gaps"].values())
            print(f"  largest gap from the closed forms, {information} information: {largest:.3e}")
            if largest > LINEAR_TOLERANCE:
                failures.append(f"{persistence}: closed forms under {information} information")
        report_impacts(model=model)
        report_paths(model=model)
    report_sign_scan(parameters=parameters, continuation=continuation, steady=steady)
    if failures:
        raise SystemExit("FAILED: " + "; ".join(failures))
    print("\nall checks passed")


if __name__ == "__main__":
    main()
