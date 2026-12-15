import itertools
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from full_information_equilibrium.equilibrium import (
    file_hash,
    stop_unless,
    write_record,
    write_table,
)
from second_best_policy.model import (
    build_first_order_system,
    solve_markov_perfect,
    validate_inputs,
)
from second_best_policy.policies import (
    INFORMATION_SETS,
    POLICIES,
    build_policy_matrices,
    compute_path_loss,
    filter_step,
    first_order_conditions,
    run_policy_path,
    solve_policy_plan,
)

LOSS_TARGETS = ("full_information", "expected_full_information")
LOSS_COLUMNS = (
    "case",
    "information",
    "policy",
    "basis_weight",
    "policy_loss_x1e6",
    "impact_loss_x1e6",
    "continuation_loss_x1e6",
    "estimation_floor_x1e6",
    "ratio_to_sb0",
)
IMPULSE_COLUMNS = (
    "case",
    "shock",
    "information",
    "policy",
    "date",
    "c_T",
    "S_hat",
    "E_hat",
    "c_p",
    "B",
    "M",
    "B_next",
    "M_next",
    "fi_c",
)
FIRST_DATE_RULE_COLUMNS = (
    "case",
    "policy",
    "b_S",
    "b_E",
    "m_S",
    "m_E",
    "e_S",
    "e_E",
)
SIGN_SCAN_COLUMNS = (
    "rho_y",
    "rho_n",
    "rho_mu",
    "sd_n_ratio",
    "sd_mu_ratio",
    "b_S",
    "b_E",
    "m_S",
    "m_E",
    "e_S",
    "e_E",
)


def _surprise_distributions(*, system, information, periods):
    augmented = system.augmented
    if information == "oracle":
        sigma = np.diag(system.sd**2)
        for _ in range(periods):
            yield augmented.loading, sigma, 0.0
    elif information == "prices":
        covariance = np.zeros((5, 5), dtype=float)
        for _ in range(periods):
            predicted = (
                augmented.transition @ covariance @ augmented.transition.T
                + augmented.innovation_covariance
            )
            _mean, covariance, _innovation, gain = filter_step(
                state_space=augmented,
                mean=np.zeros(5, dtype=float),
                covariance=covariance,
                signal=np.zeros(2, dtype=float),
            )
            yield (
                gain,
                augmented.observation @ predicted @ augmented.observation.T,
                float(covariance[4, 4]),
            )
    else:
        stop_unless(check=False, name=f"known information: {information}")


def _exact_loss(*, system, mpe, information, policy, basis_weight, periods):
    m = system
    augmented = m.augmented
    impact_part = continuation_part = estimation_part = 0.0
    for date, (revision_map, covariance, target_variance) in enumerate(
        _surprise_distributions(system=m, information=information, periods=periods)
    ):
        columns = [
            solve_policy_plan(
                system=m,
                mpe=mpe,
                signal_surprise=augmented.observation @ column,
                surplus_revision=float(m.surplus_weights @ column[:4]),
                target_revision=float(column[4]),
                policy=policy,
                basis_weight=basis_weight,
            )["gaps"]
            for column in revision_map.T
        ]
        gap_map = np.column_stack(columns)
        variances = np.einsum("ij,jk,ik->i", gap_map, covariance, gap_map)
        remaining = periods - 1 - date
        if policy == "MPE":
            at_date, state_var, basis_var = variances
            cont_weight = (
                mpe.value_coef * (1.0 - (m.beta * mpe.lam**2) ** remaining)
                if remaining >= 1
                else 0.0
            )
            impact_part += m.beta**date * (at_date + basis_weight * basis_var)
            continuation_part += m.beta**date * cont_weight * state_var
        else:
            at_date, next_date, later, basis_var = variances
            next_weight = m.beta if remaining >= 1 else 0.0
            later_weight = (
                m.beta**2 * (1.0 - m.beta ** (remaining - 1)) / (1.0 - m.beta)
                if remaining >= 2
                else 0.0
            )
            impact_part += m.beta**date * (at_date + basis_weight * basis_var)
            continuation_part += m.beta**date * (
                next_weight * next_date + later_weight * later
            )
        estimation_part += m.beta**date * target_variance / m.c**2
    return {
        "policy_loss": float(impact_part + continuation_part),
        "impact_loss": float(impact_part),
        "continuation_loss": float(continuation_part),
        "estimation_floor": float(estimation_part),
    }


def simulate_and_check_paths(*, system, mpe, settings):
    """Clear markets over path_check.periods for all information sets and policies."""
    cfg = settings["path_check"]
    tol = settings["tolerances"]["gap"]
    rng = np.random.default_rng(seed=cfg["seed"])
    draws = rng.standard_normal((cfg["periods"], 3)) * system.sd
    summary = []
    for information, policy in itertools.product(INFORMATION_SETS, POLICIES):
        records = run_policy_path(
            system=system,
            mpe=mpe,
            draws=draws,
            information=information,
            policy=policy,
            basis_weight=cfg["basis_weight"],
        )
        largest = {
            name: max(abs(record["gaps"][name]) for record in records)
            for name in records[0]["gaps"]
        }
        worst_name = max(largest, key=largest.get)
        worst_val = float(largest[worst_name])
        stop_unless(
            check=worst_val <= tol,
            name=f"path gap {system.case_name} {information} {policy} ({worst_name}={worst_val:.2e})",
        )
        summary.append(
            {
                "case": system.case_name,
                "information": information,
                "policy": policy,
                "worst_variable": worst_name,
                "max_gap": worst_val,
                "passed": True,
            }
        )
    return summary


def check_time_consistency(*, system, mpe, settings):
    """Verify unannounced-deviation derivatives for SB-0 and MPE."""
    m = system
    cfg = settings["time_consistency"]
    tol = settings["tolerances"]["time_consistency"]
    random_periods = cfg["random_periods"]
    quiet_periods = cfg["quiet_periods"]
    size = cfg["deviation_size"]
    last = random_periods - 1

    draws = np.zeros((random_periods + quiet_periods, 3), dtype=float)
    rng = np.random.default_rng(seed=cfg["seed"])
    draws[:random_periods] = rng.standard_normal((random_periods, 3)) * m.sd

    results = []
    for policy in ("SB-0", "MPE"):
        matrices = build_policy_matrices(system=m, mpe=mpe, policy=policy)
        for information in INFORMATION_SETS[::-1]:
            paths = {
                delta: run_policy_path(
                    system=m,
                    mpe=mpe,
                    draws=draws,
                    information=information,
                    policy=policy,
                    basis_weight=0.0,
                    deviation=None if delta == 0.0 else {"date": last, "consumption": delta},
                    matrices=matrices,
                )
                for delta in (-size, 0.0, size)
            }
            diff_c = np.array(
                [
                    (up["consumption"] - down["consumption"]) / (2.0 * size)
                    for up, down in zip(
                        paths[size][last + 1 : last + 10], paths[-size][last + 1 : last + 10]
                    )
                ],
                dtype=float,
            )
            if policy == "SB-0":
                later_change = -(m.R - 1.0) * (1.0 + m.theta_0)
                expected_diff = np.concatenate([[1.0], np.full(8, later_change)])
                pv_change = float(diff_c[0] + diff_c[1] / (m.R - 1.0))
                stop_unless(
                    check=abs(pv_change + m.theta_0) <= 1.0e-9,
                    name=f"SB-0 PV change = -theta_0 ({m.case_name} {information})",
                )
            else:
                expected_diff = np.concatenate(
                    [
                        [1.0],
                        -mpe.phi * (m.R - 1.0) * (1.0 + m.theta_0) * mpe.lam ** np.arange(8),
                    ]
                )
                pv_change = None

            impulse_gap = float(np.max(np.abs(diff_c - expected_diff)))
            stop_unless(
                check=impulse_gap <= settings["tolerances"]["gap"],
                name=f"deviation impulse gap ({m.case_name} {policy} {information})",
            )

            G_last = paths[0.0][last]["G"]
            fi_last = paths[0.0][last]["expected_full_information"]
            if information == "oracle":
                cont_paths = {delta: paths[delta][last + 1 :] for delta in (-size, 0.0, size)}
            else:
                cont_paths = {}
                for delta in (-size, 0.0, size):
                    snap = dict(paths[delta][last]["snapshot"])
                    snap["state"] = snap["belief"].copy()
                    snap["mean"] = snap["belief"].copy()
                    snap["n_prev"] = float(snap["belief"][1])
                    snap["covariance"] = np.zeros((5, 5), dtype=float)
                    cont_paths[delta] = run_policy_path(
                        system=m,
                        mpe=mpe,
                        draws=np.zeros((quiet_periods, 3), dtype=float),
                        information="oracle",
                        policy=policy,
                        basis_weight=0.0,
                        deviation=None,
                        initial=snap,
                        matrices=matrices,
                    )

            weights = m.beta ** np.arange(1, quiet_periods + 1)
            losses_cont = {
                delta: float(
                    weights
                    @ (
                        np.array(
                            [(r["consumption"] - fi_last) / m.c for r in cont_paths[delta]],
                            dtype=float,
                        )
                        ** 2
                    )
                )
                for delta in (-size, 0.0, size)
            }
            first_deriv = (losses_cont[size] - losses_cont[-size]) / (2.0 * size)
            second_deriv = (
                losses_cont[size] - 2.0 * losses_cont[0.0] + losses_cont[-size]
            ) / (size**2)

            if policy == "SB-0":
                expected_first = -2.0 * m.beta * m.theta_0 * (G_last / m.c) / m.c
                stop_unless(
                    check=abs(first_deriv - expected_first) <= tol * max(1.0, abs(expected_first)),
                    name=f"SB-0 loss derivative formula ({m.case_name} {information})",
                )
                cont_gap = abs(losses_cont[0.0] - (1.0 / (m.R - 1.0)) * (G_last / m.c) ** 2)
                expected_second = None
            else:
                expected_first = 0.0
                expected_second = (
                    2.0
                    * m.beta
                    * (1.0 + mpe.value_coef * ((m.R - 1.0) * (1.0 + m.theta_0)) ** 2)
                    / m.c**2
                )
                cont_gap = abs(losses_cont[0.0] - mpe.value_coef * (G_last / m.c) ** 2)
                stop_unless(
                    check=abs(first_deriv) <= tol,
                    name=f"MPE zero first derivative ({m.case_name} {information})",
                )
                stop_unless(
                    check=abs(second_deriv - expected_second) <= 1.0e-6 * expected_second,
                    name=f"MPE second derivative ({m.case_name} {information})",
                )
                stop_unless(
                    check=cont_gap <= tol,
                    name=f"MPE continuation loss ({m.case_name} {information})",
                )

            results.append(
                {
                    "case": m.case_name,
                    "policy": policy,
                    "information": information,
                    "G_last": float(G_last),
                    "first_derivative": float(first_deriv),
                    "expected_first_derivative": float(expected_first),
                    "second_derivative": float(second_deriv),
                    "expected_second_derivative": (
                        None if expected_second is None else float(expected_second)
                    ),
                    "pv_change": pv_change,
                    "continuation_loss_gap": float(cont_gap),
                    "impulse_gap": impulse_gap,
                    "passed": True,
                }
            )
    return results


def compute_expected_losses(*, system, mpe, settings):
    """Compute exact expected losses across basis weights and verify via Monte Carlo."""
    m = system
    horizon = settings["loss_horizon"]
    loss_rows = []
    for basis_weight in settings["basis_weights"]:
        for information in INFORMATION_SETS[::-1]:
            computed = {
                policy: _exact_loss(
                    system=m,
                    mpe=mpe,
                    information=information,
                    policy=policy,
                    basis_weight=basis_weight,
                    periods=horizon,
                )
                for policy in POLICIES
            }
            sb0_loss = computed["SB-0"]["policy_loss"]
            for policy in POLICIES:
                entry = computed[policy]
                loss_rows.append(
                    {
                        "case": m.case_name,
                        "information": information,
                        "policy": policy,
                        "basis_weight": basis_weight,
                        "policy_loss_x1e6": 1.0e6 * entry["policy_loss"],
                        "impact_loss_x1e6": 1.0e6 * entry["impact_loss"],
                        "continuation_loss_x1e6": 1.0e6 * entry["continuation_loss"],
                        "estimation_floor_x1e6": 1.0e6 * entry["estimation_floor"],
                        "ratio_to_sb0": entry["policy_loss"] / sb0_loss,
                    }
                )

    mc = settings["monte_carlo"]
    mc_checks = []
    for information in INFORMATION_SETS[::-1]:
        rng = np.random.default_rng(seed=mc["seed"])
        matrices = {
            policy: build_policy_matrices(system=m, mpe=mpe, policy=policy) for policy in POLICIES
        }
        samples = {key: [] for key in itertools.product(LOSS_TARGETS, POLICIES)}
        for _ in range(mc["paths"]):
            draws = rng.standard_normal((mc["periods"], 3)) * m.sd
            for policy in POLICIES:
                records = run_policy_path(
                    system=m,
                    mpe=mpe,
                    draws=draws,
                    information=information,
                    policy=policy,
                    basis_weight=mc["basis_weight"],
                    matrices=matrices[policy],
                )
                for target in LOSS_TARGETS:
                    samples[(target, policy)].append(
                        compute_path_loss(
                            system=m,
                            records=records,
                            basis_weight=mc["basis_weight"],
                            target=target,
                        )
                    )

        exact_mc = {
            policy: _exact_loss(
                system=m,
                mpe=mpe,
                information=information,
                policy=policy,
                basis_weight=mc["basis_weight"],
                periods=mc["periods"],
            )
            for policy in POLICIES
        }
        for target in LOSS_TARGETS:
            for policy in POLICIES:
                arr = np.array(samples[(target, policy)], dtype=float)
                mean_val = float(arr.mean())
                se_val = float(arr.std(ddof=1) / np.sqrt(len(arr)))
                expected_val = exact_mc[policy]["policy_loss"] + (
                    exact_mc[policy]["estimation_floor"] if target == "full_information" else 0.0
                )
                stop_unless(
                    check=abs(mean_val - expected_val) <= mc["standard_errors"] * se_val,
                    name=f"MC loss {m.case_name} {information} {policy} ({target})",
                )
                mc_checks.append(
                    {
                        "case": m.case_name,
                        "information": information,
                        "policy": policy,
                        "target": target,
                        "simulated_x1e6": 1.0e6 * mean_val,
                        "se_x1e6": 1.0e6 * se_val,
                        "expected_x1e6": 1.0e6 * expected_val,
                        "passed": True,
                    }
                )
    return loss_rows, mc_checks


def _first_date_rule_coefficients(*, system, mpe, policy, basis_weight):
    m = system
    signal_draws = (
        np.array([0.0, 0.0, m.psi], dtype=float),
        np.array([1.0, 0.0, 0.0], dtype=float),
    )
    matrices = build_policy_matrices(system=m, mpe=mpe, policy=policy)
    unit = [
        run_policy_path(
            system=m,
            mpe=mpe,
            draws=draw[None, :],
            information="prices",
            policy=policy,
            basis_weight=basis_weight,
            matrices=matrices,
        )[0]
        for draw in signal_draws
    ]
    prices = np.array(
        [[r["S_hat"] for r in unit], [r["basis"] for r in unit]], dtype=float
    )
    inv_prices = np.linalg.inv(prices)
    b_S, b_E = np.array([r["next_dollar_reserves"] for r in unit]) @ inv_prices
    m_S, m_E = np.array([r["next_cnh_reserves"] for r in unit]) @ inv_prices
    e_S, e_E = np.array([-r["planned"] / m.c for r in unit]) @ inv_prices
    return {
        "b_S": float(b_S),
        "b_E": float(b_E),
        "m_S": float(m_S),
        "m_E": float(m_E),
        "e_S": float(e_S),
        "e_E": float(e_E),
    }


def _check_sb7_gain(*, system, tolerance):
    m = system
    _mean, _cov, _inn, gain = filter_step(
        state_space=m.augmented,
        mean=np.zeros(5, dtype=float),
        covariance=np.zeros((5, 5), dtype=float),
        signal=np.zeros(2, dtype=float),
    )
    sy2, sn2, smu2 = m.sd**2
    delta = (
        (smu2 * sy2) / m.psi**2
        + (smu2 * sn2) / (m.psi**2 * m.S**2)
        + sn2 * sy2
    )
    formula_row = (sn2 / delta) * np.array([sy2, smu2 / (m.psi**2 * m.S)], dtype=float)
    gap = float(np.max(np.abs(gain[1] - formula_row)))
    stop_unless(check=gap <= tolerance, name=f"(SB-7) gain check ({m.case_name})")
    return gap


def compute_full_information_impulse(*, system, shock_vec, dates, tolerance):
    """First-order full-information impulse response, verified against market clearing."""
    m = system
    eps_y, eps_n, eps_mu = float(shock_vec[0]), float(shock_vec[1]), float(shock_vec[2])
    fi_c = float(m.fi_loadings @ shock_vec)
    S_hat = -fi_c / m.c
    d_f_fi = m.d_f * S_hat

    path = []
    for date in range(dates + 1):
        y_t = (m.rho_y**date) * eps_y
        n_t = (m.rho_n**date) * eps_n
        mu_t = (m.rho_mu**date) * eps_mu
        M_t = m.x * (mu_t / m.psi + n_t + d_f_fi)
        net_assets = (
            fi_c / (m.R - 1.0)
            - (m.rho_y ** (date + 1)) * eps_y / (m.R - m.rho_y)
            - m.R * m.psi / (m.R - m.rho_n) * (m.rho_n**date) * (eps_n / m.S)
        )
        B_t = net_assets + n_t / m.S
        path.append({"y": y_t, "n": n_t, "mu": mu_t, "B": float(B_t), "M": float(M_t)})

    B_prev = d_f_prev = n_prev = 0.0
    records = []
    for date in range(dates):
        cur = path[date]
        nxt = path[date + 1]
        state_vec = np.array([cur["y"], cur["n"], cur["mu"], n_prev], dtype=float)
        given = {
            "y": cur["y"],
            "n": cur["n"],
            "mu": cur["mu"],
            "Y": float(m.surplus_weights @ state_vec),
            "B_now": cur["B"],
            "B_prev": B_prev,
            "M_now": cur["M"],
            "d_f_prev": d_f_prev,
            "n_prev": n_prev,
            "Rd_prev": 0.0,
        }
        residuals, _vars = first_order_conditions(
            system=m,
            unknowns=np.array([fi_c, 0.0, fi_c], dtype=float),
            given=given,
        )
        max_res = float(np.max(np.abs(residuals)))
        stop_unless(
            check=max_res <= tolerance,
            name=f"FI impulse clearing ({m.case_name} date={date}, res={max_res:.2e})",
        )
        records.append(
            {
                "date": date,
                "c_T": fi_c,
                "S_hat": float(S_hat),
                "E_hat": 0.0,
                "c_p": fi_c,
                "B": cur["B"],
                "M": cur["M"],
                "B_next": nxt["B"],
                "M_next": nxt["M"],
                "fi_c": fi_c,
            }
        )
        B_prev = cur["B"]
        d_f_prev = d_f_fi
        n_prev = cur["n"]
    return records


def compute_impulses_and_rules(*, system, mpe, settings):
    """Compute 1%-innovation impulses (FI, SB-0, SB-C, MPE), long-run c, and first-date rules."""
    m = system
    w_report = settings["report_basis_weight"]
    n_dates = settings["impulse_dates"]
    lr_horizon = settings["long_run_horizon"]
    tol = settings["tolerances"]["gap"]

    sb7_gap = _check_sb7_gain(system=m, tolerance=tol)

    # 1% relative innovations matching code/config/shock-responses.yaml:
    # 0.01 * y_T_bar for endowment, 0.01 * D_bar for noise, 0.01 * mu_bar for liquidity.
    shocks = {
        "endowment": np.array([m.sd[0], 0.0, 0.0], dtype=float),
        "noise_inflow": np.array([0.0, m.sd[1], 0.0], dtype=float),
        "household_deposits": np.array([0.0, 0.0, m.sd[2]], dtype=float),
    }

    impulse_rows = []
    long_run = []
    for shock_name, shock_vec in shocks.items():
        fi_c = float(m.fi_loadings @ shock_vec)
        fi_records = compute_full_information_impulse(
            system=m, shock_vec=shock_vec, dates=n_dates, tolerance=tol
        )
        for rec in fi_records:
            impulse_rows.append(
                {
                    "case": m.case_name,
                    "shock": shock_name,
                    "information": "full_information",
                    "policy": "FI",
                    **rec,
                }
            )

        draws = np.zeros((n_dates, 3), dtype=float)
        draws[0] = shock_vec
        for information, policy in itertools.product(INFORMATION_SETS[::-1], POLICIES):
            records = run_policy_path(
                system=m,
                mpe=mpe,
                draws=draws,
                information=information,
                policy=policy,
                basis_weight=w_report,
            )
            for date, rec in enumerate(records):
                impulse_rows.append(
                    {
                        "case": m.case_name,
                        "shock": shock_name,
                        "information": information,
                        "policy": policy,
                        "date": date,
                        "c_T": rec["consumption"],
                        "S_hat": rec["S_hat"],
                        "E_hat": rec["basis"],
                        "c_p": rec["c_p"],
                        "B": rec["dollar_reserves"],
                        "M": rec["cnh_reserves"],
                        "B_next": rec["next_dollar_reserves"],
                        "M_next": rec["next_cnh_reserves"],
                        "fi_c": fi_c,
                    }
                )
        lr_draws = np.zeros((lr_horizon, 3), dtype=float)
        lr_draws[0] = shock_vec
        for information in INFORMATION_SETS[::-1]:
            rec_lr = run_policy_path(
                system=m,
                mpe=mpe,
                draws=lr_draws,
                information=information,
                policy="SB-0",
                basis_weight=w_report,
            )[-1]
            long_run.append(
                {
                    "case": m.case_name,
                    "shock": shock_name,
                    "information": information,
                    "c_T_long_run": rec_lr["consumption"],
                    "fi_c": fi_c,
                }
            )

    rule_rows = []
    for policy in POLICIES:
        coeffs = _first_date_rule_coefficients(
            system=m, mpe=mpe, policy=policy, basis_weight=w_report
        )
        rule_rows.append({"case": m.case_name, "policy": policy, **coeffs})

    return impulse_rows, rule_rows, long_run, sb7_gap


def compute_sign_scan(*, parameters, continuation, steady, settings):
    """Evaluate first-date (SB-6) signs for SB-0 over the configured parameter grid."""
    scan = settings["sign_scan"]
    base_sd = settings["relative_sd"]
    rows = []
    for rho_y, rho_n, r_n, r_mu in itertools.product(
        scan["rho_y"], scan["rho_n"], scan["sd_ratios"], scan["sd_ratios"]
    ):
        persistence = {
            "name": "scan",
            "rho_y": rho_y,
            "rho_n": rho_n,
            "rho_mu": scan["rho_mu"],
        }
        rel_sd = {
            "y_T": base_sd["y_T"],
            "n": base_sd["n"] * r_n,
            "mu": base_sd["mu"] * r_mu,
        }
        sys_point = build_first_order_system(
            parameters=parameters,
            continuation=continuation,
            steady=steady,
            persistence=persistence,
            relative_sd=rel_sd,
        )
        coeffs = _first_date_rule_coefficients(
            system=sys_point,
            mpe=None,
            policy="SB-0",
            basis_weight=settings["report_basis_weight"],
        )
        rows.append(
            {
                "rho_y": rho_y,
                "rho_n": rho_n,
                "rho_mu": scan["rho_mu"],
                "sd_n_ratio": r_n,
                "sd_mu_ratio": r_mu,
                **coeffs,
            }
        )
    summary = {
        "total_points": len(rows),
        "b_S_negative": sum(r["b_S"] < 0.0 for r in rows),
        "b_E_positive": sum(r["b_E"] > 0.0 for r in rows),
        "e_S_positive": sum(r["e_S"] > 0.0 for r in rows),
        "e_E_positive": sum(r["e_E"] > 0.0 for r in rows),
        "m_E_positive": sum(r["m_E"] > 0.0 for r in rows),
    }
    return rows, summary


def build_systems_and_mpe(*, parameters, continuation, steady, settings):
    """Build first-order systems and solve the Riccati MPE for each persistence case."""
    systems = []
    mpes = []
    riccati_summary = {}
    for persistence in settings["persistence_cases"]:
        system = build_first_order_system(
            parameters=parameters,
            continuation=continuation,
            steady=steady,
            persistence=persistence,
            relative_sd=settings["relative_sd"],
        )
        mpe = solve_markov_perfect(system=system, tolerance=settings["tolerances"]["gap"])
        systems.append(system)
        mpes.append(mpe)
        riccati_summary[system.case_name] = {
            "lambda": float(mpe.lam),
            "unstable_root": float(mpe.unstable_root),
            "phi": float(mpe.phi),
            "value_coef": float(mpe.value_coef),
            "foc_residual": float(mpe.foc_residual),
            "bellman_residual": float(mpe.bellman_residual),
        }
    return systems, mpes, riccati_summary


def save_results(
    *,
    output_directory,
    loaded_config,
    config_paths,
    steady_state,
    riccati_summary,
    path_checks,
    time_consistency_checks,
    loss_rows,
    mc_checks,
    impulse_rows,
    rule_rows,
    long_run,
    sb7_gaps,
    sign_scan_rows,
    sign_scan_summary,
):
    out = Path(output_directory)
    out.mkdir(parents=True, exist_ok=True)
    write_table(path=out / "losses.csv", columns=LOSS_COLUMNS, rows=loss_rows)
    write_table(path=out / "impulses.csv", columns=IMPULSE_COLUMNS, rows=impulse_rows)
    write_table(
        path=out / "first_date_rules.csv", columns=FIRST_DATE_RULE_COLUMNS, rows=rule_rows
    )
    write_table(path=out / "sign_scan.csv", columns=SIGN_SCAN_COLUMNS, rows=sign_scan_rows)

    record = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "config_hashes": {
            name: file_hash(path=path) for name, path in config_paths.items()
        },
        "config": loaded_config,
        "steady_state": {
            "c_T": float(steady_state["c_T"]),
            "S": float(steady_state["S"]),
            "E": 1.0,
            "B_dollar": float(steady_state["B_dollar"]),
            "M": float(steady_state["M"]),
            "D": float(steady_state["D"]),
        },
        "riccati": riccati_summary,
        "path_checks": path_checks,
        "time_consistency_checks": time_consistency_checks,
        "monte_carlo_checks": mc_checks,
        "long_run_consumption": long_run,
        "sb7_gaps": sb7_gaps,
        "sign_scan_summary": sign_scan_summary,
    }
    write_record(path=out / "run_record.json", record=record)
    return record


def second_best_policy(
    *,
    parameters_path,
    initial_conditions_path,
    exogenous_path_path,
    steady_state_path,
    second_best_path,
    output_directory,
):
    """Orchestrate validation, first-order build, MPE solve, checks, and saving."""
    parameters, continuation, steady, settings, loaded_config = validate_inputs(
        parameters_path=parameters_path,
        initial_conditions_path=initial_conditions_path,
        exogenous_path_path=exogenous_path_path,
        steady_state_path=steady_state_path,
        second_best_path=second_best_path,
    )

    systems, mpes, riccati_summary = build_systems_and_mpe(
        parameters=parameters,
        continuation=continuation,
        steady=steady,
        settings=settings,
    )

    path_checks = []
    time_consistency_checks = []
    loss_rows = []
    mc_checks = []
    impulse_rows = []
    rule_rows = []
    long_run = []
    sb7_gaps = {}

    for system, mpe in zip(systems, mpes):
        path_checks += simulate_and_check_paths(system=system, mpe=mpe, settings=settings)
        time_consistency_checks += check_time_consistency(
            system=system, mpe=mpe, settings=settings
        )
        case_losses, case_mc = compute_expected_losses(
            system=system, mpe=mpe, settings=settings
        )
        loss_rows += case_losses
        mc_checks += case_mc
        case_imp, case_rules, case_lr, sb7_gap = compute_impulses_and_rules(
            system=system, mpe=mpe, settings=settings
        )
        impulse_rows += case_imp
        rule_rows += case_rules
        long_run += case_lr
        sb7_gaps[system.case_name] = sb7_gap

    sign_scan_rows, sign_scan_summary = compute_sign_scan(
        parameters=parameters,
        continuation=continuation,
        steady=steady,
        settings=settings,
    )

    record = save_results(
        output_directory=output_directory,
        loaded_config=loaded_config,
        config_paths={
            "parameters.yaml": parameters_path,
            "initial-conditions.yaml": initial_conditions_path,
            "exogenous-path.yaml": exogenous_path_path,
            "steady-state.yaml": steady_state_path,
            "second-best.yaml": second_best_path,
        },
        steady_state=steady,
        riccati_summary=riccati_summary,
        path_checks=path_checks,
        time_consistency_checks=time_consistency_checks,
        loss_rows=loss_rows,
        mc_checks=mc_checks,
        impulse_rows=impulse_rows,
        rule_rows=rule_rows,
        long_run=long_run,
        sb7_gaps=sb7_gaps,
        sign_scan_rows=sign_scan_rows,
        sign_scan_summary=sign_scan_summary,
    )
    return {
        "losses": loss_rows,
        "impulses": impulse_rows,
        "first_date_rules": rule_rows,
        "sign_scan": sign_scan_rows,
        "run_record": record,
    }
