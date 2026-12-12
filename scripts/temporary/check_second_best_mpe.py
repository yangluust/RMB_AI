"""Temporary check: linear Markov-perfect (time-consistent) equilibrium.

Not part of the pipeline. Tests the hand-derived Markov-perfect policy
under the quadratic loss (SB-L) when the liquidity leg of (SB-0) is kept
(expected basis equal to one), and compares it with (SB-0) and (SB-C).

1. Riccati solution: solves the quadratic equation for the decay factor
   lambda, feedback coefficient phi, and continuation value coefficient P,
   and verifies the first-order and value-function identities.
2. Market-clearing check: simulates the MPE over 2,000 dates by clearing
   markets date by date for both price and oracle information, and checks
   the closed-form surprise system, state law of motion, and reserve rules.
3. Time-consistency check: injects an unannounced one-dollar deviation at
   a random date and verifies that the first derivative of the continuation
   loss is zero (and the second derivative is positive).
4. Loss and impulse comparison: computes exact expected discounted losses
   for (SB-0), (SB-C), and MPE across basis weights w in (0, 1, 10),
   confirms the MPE loss by Monte Carlo, and reports date-0 impulse
   responses and first-date price-rule coefficients.

Run from code/:
    uv run python ../scripts/temporary/check_second_best_mpe.py
"""

from types import SimpleNamespace

import numpy as np

import check_second_best as base
import check_second_best_loss as loss

BASIS_WEIGHTS = loss.BASIS_WEIGHTS
REPORT_BASIS_WEIGHT = 0.0
PATH_CHECK = {"periods": 2000, "seed": 20261212}
LOSS_PERIODS = loss.LOSS_PERIODS
MONTE_CARLO = {
    "paths": 150, "periods": 150, "seed": 29, "basis_weight": 1.0, "standard_errors": 4.0,
}
DEVIATION = {"random_periods": 50, "quiet_periods": 1500, "seed": 17, "size": 1.0e-3}
REPORT_DATES = 4
GAP_TOLERANCE = 1.0e-11
MPE_CLEARING_KEYS = (
    "y", "n", "mu", "Y", "B_now", "B_prev", "M_now", "d_f_prev", "n_prev", "Rd_prev", "fi_belief",
)
MPE_SETTINGS_KEYS = (
    "target", "y", "n", "mu", "Y", "B_prev", "d_f_prev", "n_prev", "Rd_prev", "fi_belief",
)


def solve_mpe(*, model):
    """Solve for the unique stable linear Markov-perfect equilibrium.

    State is G_t = c^p_t - E_t[c^FI_t]; control is u_t = E_t[c_{t+1}] - E_t[c^FI_t]
    = phi * G_t; expected law of motion is E_t[G_{t+1}] = lam * G_t with
    lam = R - (R - 1) * phi in (0, 1).
    """
    m = model
    discriminant = ((1 + m.theta_0) * m.R) ** 2 - 4 * m.theta_0 * m.R
    if discriminant <= 0:
        raise ValueError("Riccati quadratic has no real roots")
    roots = [
        ((1 + m.theta_0) * m.R - np.sqrt(discriminant)) / (2 * m.theta_0),
        ((1 + m.theta_0) * m.R + np.sqrt(discriminant)) / (2 * m.theta_0),
    ]
    lam = roots[0]
    unstable_root = roots[1]
    if not (0.0 < lam < 1.0 < np.sqrt(m.R) < unstable_root):
        raise ValueError(f"unexpected Riccati roots: {roots}")
    phi = (m.R - lam) / (m.R - 1)
    value_coef = m.beta * phi**2 / (1 - m.beta * lam**2)
    foc_residual = phi - value_coef * (m.R - 1) * (1 + m.theta_0) * lam
    bellman_residual = value_coef - m.beta * (phi**2 + lam**2 * value_coef)
    if max(abs(foc_residual), abs(bellman_residual)) > GAP_TOLERANCE:
        raise ValueError(
            f"Riccati identities failed: foc={foc_residual:.2e}, bellman={bellman_residual:.2e}"
        )
    surprise_matrix = m.surprise_matrix.copy()
    surprise_matrix[0] = np.array(
        [-(1 + phi * (m.R - 1) * (1 + m.theta_0)), 1.0, -phi * (m.R - 1) * m.Rd * m.kappa]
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


def mpe_surprises(*, model, mpe, signal_surprise, surplus_revision, target_revision):
    """Date-t surprises (a_t, z_hat_t, E_hat_t) and G-state surprise under MPE."""
    m = model
    u_D, u_B = signal_surprise
    news = u_B + surplus_revision
    right_side = np.array(
        [-mpe.phi * (m.R - 1) * news + (mpe.phi - 1) * target_revision, u_B, m.chi * u_D]
    )
    a, z_hat, basis = np.linalg.solve(mpe.surprise_matrix, right_side)
    c_p_surprise = (m.R - 1) * (news - (1 + m.theta_0) * a - m.Rd * m.kappa * basis)
    state_surprise = c_p_surprise - target_revision
    planned_surprise = mpe.phi * state_surprise + target_revision
    return {
        "consumption": a,
        "z_hat": z_hat,
        "basis": basis,
        "c_p_surprise": c_p_surprise,
        "state_surprise": state_surprise,
        "planned_surprise": planned_surprise,
    }


def mpe_clearing_residuals(*, model, mpe, unknowns, given):
    """(L9), (L10) and the MPE planned-consumption rule at one date."""
    m = model
    c, basis, planned = unknowns
    residuals, variables = base.first_order_conditions(
        model=m, unknowns=np.array([c, basis, planned]), given=given
    )
    c_p = (m.R - 1) * (variables["A_k"] + given["Y"])
    residuals[2] = planned - (mpe.phi * c_p - (mpe.phi - 1) * given["fi_belief"])
    variables["c_p"] = c_p
    variables["G"] = c_p - given["fi_belief"]
    return residuals, variables


def mpe_settings_residuals(*, model, mpe, unknowns, given):
    """Expected market clearing at t+1 under MPE with expected basis equal to one."""
    dollar_reserves, cnh_reserves, later = unknowns
    residuals, _variables = mpe_clearing_residuals(
        model=model,
        mpe=mpe,
        unknowns=np.array([given["target"], 0.0, later]),
        given={
            "y": given["y"], "n": given["n"], "mu": given["mu"], "Y": given["Y"],
            "B_now": dollar_reserves, "B_prev": given["B_prev"], "M_now": cnh_reserves,
            "d_f_prev": given["d_f_prev"], "n_prev": given["n_prev"], "Rd_prev": given["Rd_prev"],
            "fi_belief": given["fi_belief"],
        },
    )
    return residuals


def mpe_system_matrices(*, model, mpe):
    clearing_zero = dict.fromkeys(MPE_CLEARING_KEYS, 0.0)
    settings_zero = dict.fromkeys(MPE_SETTINGS_KEYS, 0.0)
    return {
        "clearing": loss.system_matrix(
            residuals=lambda unknowns: mpe_clearing_residuals(
                model=model, mpe=mpe, unknowns=unknowns, given=clearing_zero
            )[0]
        ),
        "settings": loss.system_matrix(
            residuals=lambda unknowns: mpe_settings_residuals(
                model=model, mpe=mpe, unknowns=unknowns, given=settings_zero
            )
        ),
    }


def run_mpe_path(
    *, model, augmented, mpe, matrices, draws, information, deviation, initial=None
):
    """Clear markets date by date under the linear Markov-perfect rule."""
    if information not in base.INFORMATION:
        raise ValueError(f"unknown information: {information}")
    m = model
    if initial is None:
        state, belief, mean, covariance = np.zeros(5), np.zeros(5), np.zeros(5), np.zeros((5, 5))
        dollar_reserves = previous_dollar_reserves = cnh_reserves = 0.0
        d_f_prev = n_prev = Rd_prev = 0.0
        expected_consumption = expected_planned = expected_G = 0.0
    else:
        state = initial["state"].copy()
        belief = initial["belief"].copy()
        mean = initial["mean"].copy()
        covariance = initial["covariance"].copy()
        dollar_reserves = initial["dollar_reserves"]
        previous_dollar_reserves = initial["previous_dollar_reserves"]
        cnh_reserves = initial["cnh_reserves"]
        d_f_prev = initial["d_f_prev"]
        n_prev = initial["n_prev"]
        Rd_prev = initial["Rd_prev"]
        expected_consumption = initial["expected_consumption"]
        expected_planned = initial["expected_planned"]
        expected_G = initial["expected_G"]

    records = []
    for date, draw in enumerate(draws):
        state = augmented.transition @ state + augmented.loading @ draw
        signal = augmented.observation @ state
        expected_belief = augmented.transition @ belief
        signal_surprise = signal - augmented.observation @ expected_belief
        mean, covariance, _innovation, _gain = base.filter_step(
            model=augmented, mean=mean, covariance=covariance, signal=signal
        )
        belief = mean if information == "prices" else state
        revision = belief - expected_belief
        surprises = mpe_surprises(
            model=m,
            mpe=mpe,
            signal_surprise=signal_surprise,
            surplus_revision=m.surplus_weights @ revision[:4],
            target_revision=revision[4],
        )
        given = {
            "y": state[0], "n": state[1], "mu": state[2], "Y": m.surplus_weights @ belief[:4],
            "B_now": dollar_reserves, "B_prev": previous_dollar_reserves, "M_now": cnh_reserves,
            "d_f_prev": d_f_prev, "n_prev": n_prev, "Rd_prev": Rd_prev, "fi_belief": belief[4],
        }
        at_zero, _ = mpe_clearing_residuals(
            model=m, mpe=mpe, unknowns=np.zeros(3), given=given
        )
        unknowns = np.linalg.solve(matrices["clearing"], -at_zero)
        _, variables = mpe_clearing_residuals(model=m, mpe=mpe, unknowns=unknowns, given=given)
        consumption, basis, planned = unknowns
        G_now = variables["G"]

        target = planned
        if deviation is not None and deviation["date"] == date:
            target += deviation["consumption"]
        expected_state = augmented.transition @ belief
        settings_given = {
            "target": target, "y": expected_state[0], "n": expected_state[1],
            "mu": expected_state[2], "Y": m.surplus_weights @ expected_state[:4],
            "B_prev": dollar_reserves, "d_f_prev": variables["d_f_dev"], "n_prev": belief[1],
            "Rd_prev": variables["Rd_dev"], "fi_belief": belief[4],
        }
        next_dollar_reserves, next_cnh_reserves, later = np.linalg.solve(
            matrices["settings"],
            -mpe_settings_residuals(
                model=m, mpe=mpe, unknowns=np.zeros(3), given=settings_given
            ),
        )
        expected_step = mpe.phi * (1 - mpe.lam) * G_now
        closed_form_dollar = (
            base.dollar_reserve_rule(
                model=m, B_now=dollar_reserves, belief=belief[:4], c_p=planned,
                z=consumption - planned, E_hat=basis,
            )
            - m.Theta * expected_step
        )
        closed_form_cnh = (
            base.cnh_reserve_rule(model=m, v_D=signal[0], belief=belief[:4], c_p=planned)
            - m.x * m.d_f * m.eta / m.c * expected_step
        )
        snapshot = {
            "state": state.copy(), "belief": belief.copy(), "mean": mean.copy(),
            "covariance": covariance.copy(),
            "dollar_reserves": next_dollar_reserves, "previous_dollar_reserves": dollar_reserves,
            "cnh_reserves": next_cnh_reserves,
            "d_f_prev": variables["d_f_dev"], "n_prev": state[1], "Rd_prev": variables["Rd_dev"],
            "expected_consumption": target, "expected_planned": later,
            "expected_G": mpe.lam * G_now,
        }
        records.append(
            {
                "consumption": consumption, "basis": basis, "planned": planned, "later": later,
                "c_p": variables["c_p"], "G": G_now,
                "dollar_reserves": dollar_reserves, "next_dollar_reserves": next_dollar_reserves,
                "next_cnh_reserves": next_cnh_reserves,
                "full_information": state[4], "expected_full_information": belief[4],
                "snapshot": snapshot,
                "gaps": {
                    "consumption surprise": (consumption - expected_consumption)
                    - surprises["consumption"],
                    "basis": basis - surprises["basis"],
                    "planned surprise": (planned - expected_planned)
                    - surprises["planned_surprise"],
                    "G evolution": (G_now - expected_G) - surprises["state_surprise"],
                    "expected step": (planned - later) - expected_step,
                    "dollar reserves": next_dollar_reserves - closed_form_dollar,
                    "CNH reserves": next_cnh_reserves - closed_form_cnh,
                },
            }
        )
        previous_dollar_reserves, dollar_reserves = dollar_reserves, next_dollar_reserves
        cnh_reserves = next_cnh_reserves
        expected_consumption, expected_planned = target, later
        expected_G = mpe.lam * G_now
        d_f_prev, n_prev, Rd_prev = variables["d_f_dev"], state[1], variables["Rd_dev"]
    return records


def expected_mpe_loss(*, model, augmented, mpe, information, basis_weight, periods):
    """Exact expected discounted loss under MPE over `periods` dates from a known state.

    Returns (policy_part, estimation_part, impact_part, continuation_part).
    """
    m = model
    impact_part = continuation_part = estimation_part = 0.0
    distributions = loss.surprise_distributions(
        model=m, augmented=augmented, information=information, periods=periods
    )
    for date, (revision_map, covariance, target_variance) in enumerate(distributions):
        columns = []
        for column in revision_map.T:
            surprises = mpe_surprises(
                model=m,
                mpe=mpe,
                signal_surprise=augmented.observation @ column,
                surplus_revision=m.surplus_weights @ column[:4],
                target_revision=column[4],
            )
            columns.append(
                np.array(
                    [
                        (surprises["consumption"] - column[4]) / m.c,
                        surprises["state_surprise"] / m.c,
                        surprises["basis"],
                    ]
                )
            )
        gap_map = np.column_stack(columns)
        at_date, state_var, basis_var = np.einsum("ij,jk,ik->i", gap_map, covariance, gap_map)
        remaining = periods - 1 - date
        continuation_weight = (
            mpe.value_coef * (1 - (m.beta * mpe.lam**2) ** remaining) if remaining >= 1 else 0.0
        )
        impact_part += m.beta**date * (at_date + basis_weight * basis_var)
        continuation_part += m.beta**date * continuation_weight * state_var
        estimation_part += m.beta**date * target_variance / m.c**2
    return impact_part + continuation_part, estimation_part, impact_part, continuation_part


def check_mpe_paths(*, model, augmented, mpe, matrices):
    failures = []
    settings = PATH_CHECK
    draws = (
        np.random.default_rng(settings["seed"]).standard_normal((settings["periods"], 3))
        * model.sd
    )
    print(f"  largest gap between market clearing and closed forms over {settings['periods']} dates")
    for information in base.INFORMATION:
        records = run_mpe_path(
            model=model, augmented=augmented, mpe=mpe, matrices=matrices, draws=draws,
            information=information, deviation=None,
        )
        largest = {
            name: max(abs(record["gaps"][name]) for record in records)
            for name in records[0]["gaps"]
        }
        worst = max(largest, key=largest.get)
        print(f"    {information + ', mpe':<22}{largest[worst]:.2e}  ({worst})")
        failures += [
            f"{information}, mpe: {name}"
            for name, value in largest.items()
            if value > GAP_TOLERANCE
        ]
    return failures


def check_mpe_monte_carlo(*, model, augmented, mpe, matrices, information):
    settings = MONTE_CARLO
    generator = np.random.default_rng(settings["seed"])
    simulated = {target: [] for target in loss.LOSS_TARGETS}
    for _ in range(settings["paths"]):
        draws = generator.standard_normal((settings["periods"], 3)) * model.sd
        records = run_mpe_path(
            model=model, augmented=augmented, mpe=mpe, matrices=matrices, draws=draws,
            information=information, deviation=None,
        )
        for target in loss.LOSS_TARGETS:
            simulated[target].append(
                loss.path_loss(
                    model=model, records=records,
                    basis_weight=settings["basis_weight"], target=target,
                )
            )
    policy_part, estimation_part, _impact, _cont = expected_mpe_loss(
        model=model, augmented=augmented, mpe=mpe, information=information,
        basis_weight=settings["basis_weight"], periods=settings["periods"],
    )
    failures = []
    print(
        f"  {information}, mpe Monte Carlo ({settings['paths']} paths, {settings['periods']} dates, "
        f"w={settings['basis_weight']:g}), times 1e6:"
    )
    for target, description in loss.LOSS_TARGETS.items():
        sample = np.array(simulated[target])
        mean = sample.mean()
        se = sample.std(ddof=1) / np.sqrt(len(sample))
        predicted = policy_part + (estimation_part if target == "full_information" else 0.0)
        print(f"    against {description:<34}{1e6 * mean:>10.4f} ({1e6 * se:.4f})  expected {1e6 * predicted:>10.4f}")
        if abs(mean - predicted) > settings["standard_errors"] * se:
            failures.append(f"{information}, mpe against {description}: MC and expected disagree")
    return failures


def check_time_consistency(*, model, augmented, mpe, matrices):
    """Verify zero first derivative and positive second derivative of continuation loss."""
    m = model
    settings = DEVIATION
    random_periods, quiet, size = settings["random_periods"], settings["quiet_periods"], settings["size"]
    draws = np.zeros((random_periods + quiet, 3))
    draws[:random_periods] = (
        np.random.default_rng(settings["seed"]).standard_normal((random_periods, 3)) * m.sd
    )
    last = random_periods - 1
    failures = []

    for information in base.INFORMATION[::-1]:
        paths = {
            delta: run_mpe_path(
                model=m, augmented=augmented, mpe=mpe, matrices=matrices, draws=draws,
                information=information,
                deviation=None if delta == 0.0 else {"date": last, "consumption": delta},
            )
            for delta in (-size, 0.0, size)
        }
        # Deterministic effect of delta on future consumption along the actual path
        # (independent of estimation errors in the linear system).
        diff_c = np.array(
            [
                (up["consumption"] - down["consumption"]) / (2 * size)
                for up, down in zip(paths[size][last + 1 : last + 10], paths[-size][last + 1 : last + 10])
            ]
        )
        expected_diff = np.concatenate(
            [
                [1.0],
                -mpe.phi * (m.R - 1) * (1 + m.theta_0) * mpe.lam ** np.arange(8),
            ]
        )
        impulse_gap = np.max(np.abs(diff_c - expected_diff))
        if impulse_gap > GAP_TOLERANCE:
            failures.append(f"{information}: deviation consumption impulse gap {impulse_gap:.2e}")

        # Exact conditional expectation of the continuation loss given I_{last}:
        # zero-surprise path starting from the date-last belief and actual date-last reserves.
        G_last = paths[0.0][last]["G"]
        fi_last = paths[0.0][last]["expected_full_information"]
        if information == "oracle":
            cont_paths = {delta: paths[delta][last + 1 :] for delta in (-size, 0.0, size)}
        else:
            # Start at date last+1 with state = expected_state (zero future surprises).
            cont_paths = {}
            for delta in (-size, 0.0, size):
                snap = dict(paths[delta][last]["snapshot"])
                snap["state"] = snap["belief"].copy()
                snap["mean"] = snap["belief"].copy()
                snap["n_prev"] = snap["belief"][1]
                snap["covariance"] = np.zeros((5, 5))
                cont_paths[delta] = run_mpe_path(
                    model=m, augmented=augmented, mpe=mpe, matrices=matrices,
                    draws=np.zeros((quiet, 3)), information="oracle",
                    deviation=None, initial=snap,
                )

        def simulated_continuation(records):
            gaps = np.array([(r["consumption"] - fi_last) / m.c for r in records])
            weights = m.beta ** np.arange(1, len(records) + 1)
            return float(weights @ (gaps**2))

        losses_cont = {delta: simulated_continuation(cont_paths[delta]) for delta in (-size, 0.0, size)}
        analytic_cont = mpe.value_coef * (G_last / m.c) ** 2
        cont_gap = abs(losses_cont[0.0] - analytic_cont)
        first_deriv = (losses_cont[size] - losses_cont[-size]) / (2 * size)
        second_deriv = (losses_cont[size] - 2 * losses_cont[0.0] + losses_cont[-size]) / (size**2)
        expected_second = (
            2 * m.beta * (1 + mpe.value_coef * ((m.R - 1) * (1 + m.theta_0)) ** 2) / m.c**2
        )
        print(
            f"  {information}, time consistency at date {last} (G={G_last:.3e}): "
            f"dL/d(delta)={first_deriv:.2e}, d2L/d(delta)2={second_deriv:.6f} "
            f"(formula {expected_second:.6f}), cont. loss gap={cont_gap:.2e}, "
            f"impulse gap={impulse_gap:.2e}"
        )
        if cont_gap > 1.0e-10:
            failures.append(f"{information}: continuation loss gap {cont_gap:.2e}")
        if abs(first_deriv) > 1.0e-10:
            failures.append(f"{information}: non-zero first derivative {first_deriv:.2e}")
        if abs(second_deriv - expected_second) > 1.0e-6 * expected_second:
            failures.append(f"{information}: second derivative mismatch")
    return failures


def report_comparison(*, model, augmented, mpe, matrices, loss_matrices):
    m = model
    print(
        f"  expected discounted loss over {LOSS_PERIODS} dates, times 1e6 "
        "(policy-dependent part, by basis weight)"
    )
    print(
        "    weight |   oracle:  SB-0       SB-C        MPE    MPE/SB-0 | "
        "  prices:  SB-0       SB-C        MPE    MPE/SB-0"
    )
    for w in BASIS_WEIGHTS:
        row = f"    {w:>6g} |"
        for info in base.INFORMATION[::-1]:
            l_def, _ = loss.expected_loss(
                model=m, augmented=augmented, information=info, policy="definition",
                basis_weight=w, periods=LOSS_PERIODS,
            )
            l_com, _ = loss.expected_loss(
                model=m, augmented=augmented, information=info, policy="commitment",
                basis_weight=w, periods=LOSS_PERIODS,
            )
            l_mpe, est, mpe_imp, mpe_cont = expected_mpe_loss(
                model=m, augmented=augmented, mpe=mpe, information=info,
                basis_weight=w, periods=LOSS_PERIODS,
            )
            row += (
                f"  {1e6 * l_def:>9.4f} {1e6 * l_com:>9.4f} {1e6 * l_mpe:>9.4f} "
                f"{l_mpe / l_def:>9.4f} |"
            )
        print(row)
    print(f"    (prices estimation-variance floor, times 1e6: {1e6 * est:.4f})")
    print("  decomposition at w=0 (times 1e6): date-t impact vs continuation part")
    for info in base.INFORMATION[::-1]:
        l_mpe, _est, mpe_imp, mpe_cont = expected_mpe_loss(
            model=m, augmented=augmented, mpe=mpe, information=info,
            basis_weight=0.0, periods=LOSS_PERIODS,
        )
        # Same split for SB-0 (lambda=1, phi=1, P=1/(R-1)).
        sb0 = SimpleNamespace(
            lam=1.0, phi=1.0, value_coef=1 / (m.R - 1), surprise_matrix=m.surprise_matrix
        )
        l_sb0, _est0, sb0_imp, sb0_cont = expected_mpe_loss(
            model=m, augmented=augmented, mpe=sb0, information=info,
            basis_weight=0.0, periods=LOSS_PERIODS,
        )
        print(
            f"    {info:<8} SB-0: impact={1e6 * sb0_imp:.4f}, cont={1e6 * sb0_cont:.4f} (sum {1e6 * l_sb0:.4f}) | "
            f"MPE: impact={1e6 * mpe_imp:.4f}, cont={1e6 * mpe_cont:.4f} (sum {1e6 * l_mpe:.4f})"
        )

    print(
        f"  paths after one dollar innovation at date 0 (w={REPORT_BASIS_WEIGHT:g}): "
        "c_0..c_3, then B_1..B_3, basis E_hat_0"
    )
    for label, shock in base.unit_shocks(model=m).items():
        draws = np.zeros((REPORT_DATES, 3))
        draws[0] = shock[:3]
        fi_c = loss.full_information_loadings(model=m) @ shock[:3]
        print(f"    {label}: FI c = {fi_c:.5f}")
        for info in base.INFORMATION[::-1]:
            for name in ("definition", "commitment", "mpe"):
                if name == "mpe":
                    records = run_mpe_path(
                        model=m, augmented=augmented, mpe=mpe, matrices=matrices,
                        draws=draws, information=info, deviation=None,
                    )
                else:
                    records = loss.run_policy_path(
                        model=m, augmented=augmented, matrices=loss_matrices, draws=draws,
                        information=info, policy=name, basis_weight=REPORT_BASIS_WEIGHT,
                        deviation=None,
                    )
                vals = [r["consumption"] for r in records] + [r["dollar_reserves"] for r in records[1:]]
                print(
                    f"      {info + ', ' + name:<20}"
                    + "".join(f"{v:>10.5f}" for v in vals)
                    + f"  E0={records[0]['basis']:>8.5f}"
                )

    print("  first-date settings for date 1 as functions of (S_hat_0, E_hat_0), price information")
    signal_draws = (np.array([0.0, 0.0, m.psi]), np.array([1.0, 0.0, 0.0]))
    for name in ("definition", "commitment", "mpe"):
        unit = []
        for draw in signal_draws:
            if name == "mpe":
                rec = run_mpe_path(
                    model=m, augmented=augmented, mpe=mpe, matrices=matrices,
                    draws=draw[None, :], information="prices", deviation=None,
                )[0]
            else:
                rec = loss.run_policy_path(
                    model=m, augmented=augmented, matrices=loss_matrices,
                    draws=draw[None, :], information="prices", policy=name,
                    basis_weight=REPORT_BASIS_WEIGHT, deviation=None,
                )[0]
            unit.append(rec)
        prices = np.array([[-r["consumption"] / m.c for r in unit], [r["basis"] for r in unit]])
        inv_prices = np.linalg.inv(prices)
        for label, values in (
            ("B_1", [r["next_dollar_reserves"] for r in unit]),
            ("M_1", [r["next_cnh_reserves"] for r in unit]),
            ("E_0 S_hat_1", [-r["planned"] / m.c for r in unit]),
        ):
            on_S, on_E = np.array(values) @ inv_prices
            print(f"    {name + ', ' + label:<24}{on_S:+10.5f} * S_hat {on_E:+10.5f} * E_hat")


def main():
    parameters, continuation, steady = base.load_config()
    failures = []
    for persistence in base.PERSISTENCE_CASES:
        model = base.build_model(
            parameters=parameters, continuation=continuation, steady=steady,
            persistence=persistence, relative_sd=base.RELATIVE_SD,
        )
        augmented = loss.augment(model=model)
        mpe = solve_mpe(model=model)
        matrices = mpe_system_matrices(model=model, mpe=mpe)
        loss_matrices = loss.system_matrices(model=model)

        print(f"\ncase {persistence}")
        print(
            f"  Riccati: lambda={mpe.lam:.6f} (unstable {mpe.unstable_root:.6f}), "
            f"phi={mpe.phi:.6f}, P={mpe.value_coef:.6f} (vs SB-0: {1 / (model.R - 1):.6f}), "
            f"FOC res={mpe.foc_residual:.2e}"
        )
        case_failures = []
        case_failures += check_mpe_paths(
            model=model, augmented=augmented, mpe=mpe, matrices=matrices
        )
        case_failures += check_time_consistency(
            model=model, augmented=augmented, mpe=mpe, matrices=matrices
        )
        for info in base.INFORMATION:
            case_failures += check_mpe_monte_carlo(
                model=model, augmented=augmented, mpe=mpe, matrices=matrices, information=info
            )
        report_comparison(
            model=model, augmented=augmented, mpe=mpe, matrices=matrices,
            loss_matrices=loss_matrices,
        )
        failures += [f"{persistence}: {f}" for f in case_failures]

    if failures:
        raise SystemExit("FAILED: " + "; ".join(failures))
    print("\nall checks passed")


if __name__ == "__main__":
    main()
