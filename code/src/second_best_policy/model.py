from types import SimpleNamespace

import numpy as np

from full_information_equilibrium.equilibrium import (
    OPTION_A,
    OPTION_B,
    is_number,
    read_yaml,
    stop_unless,
    validate,
)
from full_information_equilibrium.steady_state import (
    compute_steady_state,
    steady_state_target,
)


def _require_number(*, mapping, key, name):
    value = mapping.get(key)
    stop_unless(check=value is not None, name=f"no required value is null: {name}")
    stop_unless(check=is_number(value=value), name=f"required values are numbers: {name}")
    return float(value)


def _require_int(*, mapping, key, name):
    value = mapping.get(key)
    stop_unless(check=value is not None, name=f"no required value is null: {name}")
    stop_unless(
        check=isinstance(value, int) and not isinstance(value, bool),
        name=f"required values are integers: {name}",
    )
    return int(value)


def validate_inputs(
    *,
    parameters_path,
    initial_conditions_path,
    exogenous_path_path,
    steady_state_path,
    second_best_path,
):
    parameters, _initial, _paths, continuation, loaded_config = validate(
        parameters_path=parameters_path,
        initial_conditions_path=initial_conditions_path,
        exogenous_path_path=exogenous_path_path,
    )
    exchange_rate, loaded_target = steady_state_target(steady_state_path=steady_state_path)
    loaded_config["steady_state"] = loaded_target
    steady = compute_steady_state(
        exchange_rate=exchange_rate,
        reserve_ratio=parameters["x_bar"],
        endowment=continuation["y_T_bar"],
        liquidity_coefficient=continuation["mu_bar"],
        parameters=parameters,
    )["steady_state"]

    sb_raw = read_yaml(path=second_best_path)
    stop_unless(check=isinstance(sb_raw, dict), name="second-best config is a mapping")
    loaded_config["second_best"] = sb_raw

    tolerances = sb_raw.get("tolerances")
    stop_unless(check=isinstance(tolerances, dict), name="tolerances mapping supplied")
    tol_gap = _require_number(mapping=tolerances, key="gap", name="tolerances.gap")
    tol_tc = _require_number(
        mapping=tolerances, key="time_consistency", name="tolerances.time_consistency"
    )
    tol_beta_R = _require_number(
        mapping=tolerances, key="beta_R_product", name="tolerances.beta_R_product"
    )
    stop_unless(check=tol_gap > 0 and tol_tc > 0 and tol_beta_R > 0, name="tolerances>0")
    stop_unless(
        check=abs(parameters["beta"] * parameters["R_dollar"] - 1.0) <= tol_beta_R,
        name="beta*R_dollar=1",
    )

    raw_cases = sb_raw.get("persistence_cases")
    stop_unless(
        check=isinstance(raw_cases, list) and len(raw_cases) > 0,
        name="persistence_cases is a non-empty list",
    )
    persistence_cases = []
    for index, item in enumerate(raw_cases):
        stop_unless(check=isinstance(item, dict), name=f"persistence_cases[{index}] is a mapping")
        case_name = item.get("name")
        stop_unless(
            check=isinstance(case_name, str) and len(case_name) > 0,
            name=f"persistence_cases[{index}].name is non-empty string",
        )
        rho_y = _require_number(mapping=item, key="rho_y", name=f"{case_name}.rho_y")
        rho_n = _require_number(mapping=item, key="rho_n", name=f"{case_name}.rho_n")
        rho_mu = _require_number(mapping=item, key="rho_mu", name=f"{case_name}.rho_mu")
        stop_unless(
            check=0.0 <= rho_y < 1.0 and 0.0 <= rho_n < 1.0 and 0.0 <= rho_mu < 1.0,
            name=f"0<=rho<1 for {case_name}",
        )
        persistence_cases.append(
            {"name": case_name, "rho_y": rho_y, "rho_n": rho_n, "rho_mu": rho_mu}
        )

    raw_sd = sb_raw.get("relative_sd")
    stop_unless(check=isinstance(raw_sd, dict), name="relative_sd mapping supplied")
    relative_sd = {}
    for key in ("y_T", "n", "mu"):
        val = _require_number(mapping=raw_sd, key=key, name=f"relative_sd.{key}")
        stop_unless(check=val > 0.0, name=f"relative_sd.{key}>0")
        relative_sd[key] = val

    raw_weights = sb_raw.get("basis_weights")
    stop_unless(
        check=isinstance(raw_weights, list) and len(raw_weights) > 0,
        name="basis_weights is a non-empty list",
    )
    basis_weights = []
    for index, w in enumerate(raw_weights):
        stop_unless(check=is_number(value=w) and float(w) >= 0.0, name=f"basis_weights[{index}]>=0")
        basis_weights.append(float(w))
    report_basis_weight = _require_number(
        mapping=sb_raw, key="report_basis_weight", name="report_basis_weight"
    )
    stop_unless(check=report_basis_weight >= 0.0, name="report_basis_weight>=0")

    path_raw = sb_raw.get("path_check")
    stop_unless(check=isinstance(path_raw, dict), name="path_check mapping supplied")
    path_check = {
        "periods": _require_int(mapping=path_raw, key="periods", name="path_check.periods"),
        "seed": _require_int(mapping=path_raw, key="seed", name="path_check.seed"),
        "basis_weight": _require_number(
            mapping=path_raw, key="basis_weight", name="path_check.basis_weight"
        ),
    }
    stop_unless(
        check=path_check["periods"] >= 1 and path_check["basis_weight"] >= 0.0,
        name="path_check bounds",
    )

    loss_horizon = _require_int(mapping=sb_raw, key="loss_horizon", name="loss_horizon")
    stop_unless(check=loss_horizon >= 1, name="loss_horizon>=1")

    mc_raw = sb_raw.get("monte_carlo")
    stop_unless(check=isinstance(mc_raw, dict), name="monte_carlo mapping supplied")
    monte_carlo = {
        "paths": _require_int(mapping=mc_raw, key="paths", name="monte_carlo.paths"),
        "periods": _require_int(mapping=mc_raw, key="periods", name="monte_carlo.periods"),
        "seed": _require_int(mapping=mc_raw, key="seed", name="monte_carlo.seed"),
        "basis_weight": _require_number(
            mapping=mc_raw, key="basis_weight", name="monte_carlo.basis_weight"
        ),
        "standard_errors": _require_number(
            mapping=mc_raw, key="standard_errors", name="monte_carlo.standard_errors"
        ),
    }
    stop_unless(
        check=(
            monte_carlo["paths"] >= 2
            and monte_carlo["periods"] >= 1
            and monte_carlo["basis_weight"] >= 0.0
            and monte_carlo["standard_errors"] > 0.0
        ),
        name="monte_carlo bounds",
    )

    tc_raw = sb_raw.get("time_consistency")
    stop_unless(check=isinstance(tc_raw, dict), name="time_consistency mapping supplied")
    time_consistency = {
        "random_periods": _require_int(
            mapping=tc_raw, key="random_periods", name="time_consistency.random_periods"
        ),
        "quiet_periods": _require_int(
            mapping=tc_raw, key="quiet_periods", name="time_consistency.quiet_periods"
        ),
        "seed": _require_int(mapping=tc_raw, key="seed", name="time_consistency.seed"),
        "deviation_size": _require_number(
            mapping=tc_raw, key="deviation_size", name="time_consistency.deviation_size"
        ),
    }
    stop_unless(
        check=(
            time_consistency["random_periods"] >= 2
            and time_consistency["quiet_periods"] >= 10
            and time_consistency["deviation_size"] > 0.0
        ),
        name="time_consistency bounds",
    )

    impulse_dates = _require_int(mapping=sb_raw, key="impulse_dates", name="impulse_dates")
    long_run_horizon = _require_int(
        mapping=sb_raw, key="long_run_horizon", name="long_run_horizon"
    )
    stop_unless(check=impulse_dates >= 2 and long_run_horizon >= 10, name="impulse horizon bounds")

    scan_raw = sb_raw.get("sign_scan")
    stop_unless(check=isinstance(scan_raw, dict), name="sign_scan mapping supplied")
    scan_rho_y = [float(v) for v in scan_raw.get("rho_y", [])]
    scan_rho_n = [float(v) for v in scan_raw.get("rho_n", [])]
    scan_sd_ratios = [float(v) for v in scan_raw.get("sd_ratios", [])]
    scan_rho_mu = _require_number(mapping=scan_raw, key="rho_mu", name="sign_scan.rho_mu")
    stop_unless(
        check=(
            len(scan_rho_y) > 0
            and len(scan_rho_n) > 0
            and len(scan_sd_ratios) > 0
            and all(0.0 <= v < 1.0 for v in scan_rho_y)
            and all(0.0 <= v < 1.0 for v in scan_rho_n)
            and 0.0 <= scan_rho_mu < 1.0
            and all(v > 0.0 for v in scan_sd_ratios)
        ),
        name="sign_scan bounds",
    )

    settings = {
        "persistence_cases": persistence_cases,
        "relative_sd": relative_sd,
        "basis_weights": basis_weights,
        "report_basis_weight": report_basis_weight,
        "path_check": path_check,
        "loss_horizon": loss_horizon,
        "monte_carlo": monte_carlo,
        "time_consistency": time_consistency,
        "impulse_dates": impulse_dates,
        "long_run_horizon": long_run_horizon,
        "sign_scan": {
            "rho_y": scan_rho_y,
            "rho_n": scan_rho_n,
            "rho_mu": scan_rho_mu,
            "sd_ratios": scan_sd_ratios,
        },
        "tolerances": {
            "gap": tol_gap,
            "time_consistency": tol_tc,
            "beta_R_product": tol_beta_R,
        },
    }
    return parameters, continuation, steady, settings, loaded_config


def cost_derivatives_at_parity(*, parameters, x_bar, lam):
    """Exact derivatives (phi_xx, psi_x, zeta) at (x_bar, lam)."""
    family = parameters["family"]
    beta = parameters["beta"]
    if family == OPTION_A:
        phi_xx = 2.0 * lam * (1.0 - lam) ** 2 / (1.0 - lam * x_bar) ** 3
        psi_x = -x_bar * phi_xx
        sqrt_beta = beta**0.5
        zeta = (1.0 - sqrt_beta) * sqrt_beta
    elif family == OPTION_B:
        lambda_1 = parameters["lambda_1"]
        lambda_3 = parameters["lambda_3"]
        rho = parameters["rho"]
        phi_x_val = -rho * lam * x_bar * (1.0 - x_bar) ** lambda_1
        phi_xx = rho * lam * (1.0 - x_bar) ** (lambda_1 - 1.0) * ((1.0 + lambda_1) * x_bar - 1.0)
        dphi_dx = -lambda_3 * lam * (1.0 - x_bar) ** (lambda_3 - 1.0)
        psi_x = dphi_dx - phi_x_val - x_bar * phi_xx
        exponent = lambda_3 - lambda_1
        zeta = (1.0 - beta) * (
            1.0
            - ((1.0 - x_bar) ** (exponent - 1.0))
            * (1.0 + (exponent - 1.0) * x_bar)
            / (rho * x_bar**2)
        )
    else:
        stop_unless(check=False, name=f"known phi.family: {family}")
    stop_unless(check=phi_xx > 0.0, name="phi_xx>0 at parity point")
    return phi_xx, psi_x, zeta


def build_first_order_system(*, parameters, continuation, steady, persistence, relative_sd):
    """Construct first-order constants, state-space matrices, and surprise matrix."""
    beta = parameters["beta"]
    R = parameters["R_dollar"]
    x_bar, lam, psi_bar, Rd = steady["x"], steady["lambda"], steady["psi"], steady["R_d"]
    S, c, d_h, d_f, D = steady["S"], steady["c_T"], steady["d_h"], steady["d_f"], steady["D"]

    phi_xx, psi_x, zeta = cost_derivatives_at_parity(parameters=parameters, x_bar=x_bar, lam=lam)
    kappa = d_f / S
    eta = Rd / (R - Rd)
    theta_0 = Rd * kappa / c
    theta = (R - 1.0) * theta_0 / R
    Theta = kappa * eta / c
    omega = -beta * psi_x / phi_xx
    k_E = 1.0 + omega / psi_bar
    chi = phi_xx * x_bar / (beta * D)

    rho_y, rho_n, rho_mu = persistence["rho_y"], persistence["rho_n"], persistence["rho_mu"]
    sd = np.array(
        [
            relative_sd["y_T"] * continuation["y_T_bar"],
            relative_sd["n"] * D,
            relative_sd["mu"] * continuation["mu_bar"],
        ],
        dtype=float,
    )
    transition = np.array(
        [[rho_y, 0.0, 0.0, 0.0], [0.0, rho_n, 0.0, 0.0], [0.0, 0.0, rho_mu, 0.0], [0.0, 1.0, 0.0, 0.0]],
        dtype=float,
    )
    loading = np.array(
        [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0], [0.0, 0.0, 0.0]], dtype=float
    )
    observation = np.array(
        [[0.0, 1.0, 1.0 / psi_bar, 0.0], [1.0, 1.0 / S, 0.0, -Rd / S]], dtype=float
    )
    fi_loadings = np.array(
        [
            (R - 1.0) / ((R - rho_y) * (1.0 + theta)),
            (R - 1.0) * psi_bar / ((R - rho_n) * (1.0 + theta) * S),
            0.0,
        ],
        dtype=float,
    )

    aug_transition = np.zeros((5, 5), dtype=float)
    aug_transition[:4, :4] = transition
    aug_transition[4, 4] = 1.0
    aug_loading = np.vstack([loading, fi_loadings])
    aug_observation = np.hstack([observation, np.zeros((2, 1), dtype=float)])
    sigma_eps = np.diag(sd**2)

    surprise_matrix = np.array(
        [
            [-R * (1.0 + theta), 1.0, -(R - 1.0) * Rd * kappa],
            [1.0 + theta_0, Theta, kappa * (omega / psi_bar + Rd)],
            [chi * d_f / c, chi * d_f * eta / c, 1.0 + chi * D * k_E],
        ],
        dtype=float,
    )
    surplus_weights = np.array(
        [rho_y / (R - rho_y), -(Rd - rho_n) / ((R - rho_n) * S), 0.0, 0.0], dtype=float
    )
    augmented = SimpleNamespace(
        transition=aug_transition,
        loading=aug_loading,
        observation=aug_observation,
        innovation_covariance=aug_loading @ sigma_eps @ aug_loading.T,
    )
    return SimpleNamespace(
        case_name=persistence.get("name", "custom"),
        beta=beta,
        R=R,
        gamma=parameters["gamma"],
        K=parameters["iota"] * parameters["y_NT"],
        S=S,
        c=c,
        x=x_bar,
        lam=lam,
        psi=psi_bar,
        Rd=Rd,
        d_h=d_h,
        d_f=d_f,
        D=D,
        M=steady["M"],
        B=steady["B_dollar"],
        y=continuation["y_T_bar"],
        mu=continuation["mu_bar"],
        phi_xx=phi_xx,
        psi_x=psi_x,
        zeta=zeta,
        kappa=kappa,
        eta=eta,
        theta_0=theta_0,
        theta=theta,
        Theta=Theta,
        omega=omega,
        k_E=k_E,
        chi=chi,
        rho_y=rho_y,
        rho_n=rho_n,
        rho_mu=rho_mu,
        sd=sd,
        transition=transition,
        loading=loading,
        observation=observation,
        innovation_covariance=loading @ sigma_eps @ loading.T,
        fi_loadings=fi_loadings,
        augmented=augmented,
        surprise_matrix=surprise_matrix,
        surplus_weights=surplus_weights,
    )


def solve_markov_perfect(*, system, tolerance):
    """Solve the Riccati quadratic (SB-M3) for the unique stable linear MPE."""
    m = system
    if m.theta_0 == 0.0:
        lam = 1.0
        unstable_root = float("inf")
        phi = 1.0
        value_coef = 1.0 / (m.R - 1.0)
        foc_residual = 0.0
        bellman_residual = 0.0
    else:
        discriminant = ((1.0 + m.theta_0) * m.R) ** 2 - 4.0 * m.theta_0 * m.R
        stop_unless(check=discriminant > 0.0, name="MPE Riccati discriminant>0")
        sqrt_disc = float(np.sqrt(discriminant))
        lam = ((1.0 + m.theta_0) * m.R - sqrt_disc) / (2.0 * m.theta_0)
        unstable_root = ((1.0 + m.theta_0) * m.R + sqrt_disc) / (2.0 * m.theta_0)
        stop_unless(
            check=0.0 < lam < 1.0 < m.R**0.5 < unstable_root,
            name="MPE Riccati root bounds 0<lambda<1<sqrt(R)<lambda_2",
        )
        phi = (m.R - lam) / (m.R - 1.0)
        value_coef = m.beta * phi**2 / (1.0 - m.beta * lam**2)
        foc_residual = phi - value_coef * (m.R - 1.0) * (1.0 + m.theta_0) * lam
        bellman_residual = value_coef - m.beta * (phi**2 + lam**2 * value_coef)
        stop_unless(
            check=max(abs(foc_residual), abs(bellman_residual)) <= tolerance,
            name="MPE Riccati FOC and Bellman residuals pass",
        )

    surprise_matrix = m.surprise_matrix.copy()
    surprise_matrix[0] = np.array(
        [-(1.0 + phi * (m.R - 1.0) * (1.0 + m.theta_0)), 1.0, -phi * (m.R - 1.0) * m.Rd * m.kappa],
        dtype=float,
    )
    return SimpleNamespace(
        lam=lam,
        unstable_root=unstable_root,
        phi=phi,
        value_coef=value_coef,
        surprise_matrix=surprise_matrix,
        foc_residual=foc_residual,
        bellman_residual=bellman_residual,
    )
