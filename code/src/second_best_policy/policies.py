import numpy as np

from full_information_equilibrium.equilibrium import stop_unless

INFORMATION_SETS = ("prices", "oracle")
POLICIES = ("SB-0", "SB-C", "MPE")
CLEARING_KEYS = (
    "y",
    "n",
    "mu",
    "Y",
    "B_now",
    "B_prev",
    "M_now",
    "d_f_prev",
    "n_prev",
    "Rd_prev",
    "departure",
    "fi_belief",
)
SETTINGS_KEYS = (
    "target",
    "y",
    "n",
    "mu",
    "Y",
    "B_prev",
    "d_f_prev",
    "n_prev",
    "Rd_prev",
    "fi_belief",
)


def filter_step(*, state_space, mean, covariance, signal):
    predicted_mean = state_space.transition @ mean
    predicted = (
        state_space.transition @ covariance @ state_space.transition.T
        + state_space.innovation_covariance
    )
    innovation = signal - state_space.observation @ predicted_mean
    gain = predicted @ state_space.observation.T @ np.linalg.inv(
        state_space.observation @ predicted @ state_space.observation.T
    )
    updated = (np.eye(len(mean)) - gain @ state_space.observation) @ predicted
    return predicted_mean + gain @ innovation, 0.5 * (updated + updated.T), innovation, gain


def solve_policy_plan(
    *, system, mpe, signal_surprise, surplus_revision, target_revision, policy, basis_weight
):
    """Compute the one-date surprise response for policy in (SB-0, SB-C, MPE)."""
    stop_unless(check=policy in POLICIES, name=f"known policy: {policy}")
    m = system
    u_D, u_B = signal_surprise
    news = u_B + surplus_revision

    if policy == "MPE":
        right_side = np.array(
            [-mpe.phi * (m.R - 1.0) * news + (mpe.phi - 1.0) * target_revision, u_B, m.chi * u_D],
            dtype=float,
        )
        consumption, z_hat, basis = np.linalg.solve(mpe.surprise_matrix, right_side)
        c_p_surprise = (m.R - 1.0) * (news - (1.0 + m.theta_0) * consumption - m.Rd * m.kappa * basis)
        state_surprise = c_p_surprise - target_revision
        planned = mpe.phi * state_surprise + target_revision
        later = mpe.phi * mpe.lam * state_surprise + target_revision
        return {
            "consumption": float(consumption),
            "basis": float(basis),
            "planned": float(planned),
            "later": float(later),
            "departure": float(planned - later),
            "state_surprise": float(state_surprise),
            "z_hat": float(z_hat),
            "gaps": np.array(
                [
                    (consumption - target_revision) / m.c,
                    state_surprise / m.c,
                    basis,
                ],
                dtype=float,
            ),
        }

    balance, basis_row = m.surprise_matrix[1], m.surprise_matrix[2]
    impact_matrix = np.array(
        [[balance[0] + balance[1], balance[2]], [basis_row[0] + basis_row[1], basis_row[2]]],
        dtype=float,
    )
    impact_at_zero = np.linalg.solve(impact_matrix, np.array([u_B, m.chi * u_D], dtype=float))
    impact_slope = np.linalg.solve(impact_matrix, np.array([balance[1], basis_row[1]], dtype=float))
    revaluation = np.array([1.0 + m.theta_0, m.Rd * m.kappa], dtype=float)
    wealth_at_zero = news - revaluation @ impact_at_zero
    wealth_slope = -revaluation @ impact_slope
    later_at_zero = (m.R - 1.0) * m.R * wealth_at_zero
    later_slope = (m.R - 1.0) * (m.R * wealth_slope - 1.0)

    gaps_at_zero = np.array(
        [
            (impact_at_zero[0] - target_revision) / m.c,
            -target_revision / m.c,
            (later_at_zero - target_revision) / m.c,
            impact_at_zero[1],
        ],
        dtype=float,
    )
    gaps_slope = np.array(
        [impact_slope[0] / m.c, 1.0 / m.c, later_slope / m.c, impact_slope[1]], dtype=float
    )
    discount = np.array([1.0, m.beta, m.beta**2 / (1.0 - m.beta), basis_weight], dtype=float)

    if policy == "SB-0":
        planned = later_at_zero / (1.0 - later_slope)
    else:
        planned = -(discount * gaps_slope) @ gaps_at_zero / ((discount * gaps_slope) @ gaps_slope)

    consumption = impact_at_zero[0] + impact_slope[0] * planned
    basis = impact_at_zero[1] + impact_slope[1] * planned
    later = later_at_zero + later_slope * planned
    gaps = gaps_at_zero + gaps_slope * planned
    return {
        "consumption": float(consumption),
        "basis": float(basis),
        "planned": float(planned),
        "later": float(later),
        "departure": float(planned - later),
        "state_surprise": float(later - target_revision),
        "gaps": gaps,
        "impact_slope": impact_slope,
        "wealth_slope": float(wealth_slope),
    }


def first_order_conditions(*, system, unknowns, given):
    """Linearized (L9), (L10), and annuity condition at one date."""
    m = system
    consumption, basis, planned = unknowns
    S_hat = -consumption / m.c
    S_next = -planned / m.c
    x_dev = -(m.beta / m.phi_xx) * basis
    psi_dev = m.psi_x * x_dev
    Rd_dev = m.Rd * basis - m.R * psi_dev
    d_h_dev = given["mu"] / m.psi - m.d_h * (basis + psi_dev / m.psi)
    d_f_dev = m.d_f * (
        S_hat - basis + m.eta * (S_hat - S_next) - m.R / (m.R - m.Rd) * psi_dev
    )
    D_dev = d_h_dev + d_f_dev + given["n"]
    A_k = given["B_now"] - (m.d_f * (basis - S_hat) + d_f_dev) / m.S
    c_p = (m.R - 1.0) * (A_k + given["Y"])

    residuals = np.array(
        [
            m.D * x_dev - (given["M_now"] - m.x * D_dev),
            (given["y"] + m.c * S_hat)
            - (
                given["B_now"]
                - m.R * given["B_prev"]
                - (
                    (1.0 - m.Rd) * m.d_f * (basis - S_hat)
                    + (d_f_dev + given["n"])
                    - m.Rd * (given["d_f_prev"] + given["n_prev"])
                    - m.d_f * given["Rd_prev"]
                )
                / m.S
            ),
            planned - c_p,
        ],
        dtype=float,
    )
    variables = {
        "S_hat": S_hat,
        "S_next": S_next,
        "x_dev": x_dev,
        "Rd_dev": Rd_dev,
        "d_h_dev": d_h_dev,
        "d_f_dev": d_f_dev,
        "D_dev": D_dev,
        "A_k": A_k,
        "c_p": c_p,
    }
    return residuals, variables


def _policy_clearing_residuals(*, system, mpe, unknowns, given, policy):
    residuals, variables = first_order_conditions(system=system, unknowns=unknowns, given=given)
    if policy == "MPE":
        residuals[2] = unknowns[2] - (
            mpe.phi * variables["c_p"] - (mpe.phi - 1.0) * given["fi_belief"]
        )
    else:
        residuals[2] -= given["departure"] / system.R
    variables["G"] = variables["c_p"] - given["fi_belief"]
    return residuals, variables


def _policy_settings_residuals(*, system, mpe, unknowns, given, policy):
    dollar_reserves, cnh_reserves, later = unknowns
    clearing_given = {
        "y": given["y"],
        "n": given["n"],
        "mu": given["mu"],
        "Y": given["Y"],
        "B_now": dollar_reserves,
        "B_prev": given["B_prev"],
        "M_now": cnh_reserves,
        "d_f_prev": given["d_f_prev"],
        "n_prev": given["n_prev"],
        "Rd_prev": given["Rd_prev"],
        "departure": 0.0,
        "fi_belief": given["fi_belief"],
    }
    residuals, _variables = _policy_clearing_residuals(
        system=system,
        mpe=mpe,
        unknowns=np.array([given["target"], 0.0, later], dtype=float),
        given=clearing_given,
        policy=policy,
    )
    return residuals


def _affine_matrix(*, residual_fn):
    at_zero = residual_fn(np.zeros(3, dtype=float))
    return np.column_stack([residual_fn(unit) - at_zero for unit in np.eye(3, dtype=float)])


def build_policy_matrices(*, system, mpe, policy):
    clearing_zero = dict.fromkeys(CLEARING_KEYS, 0.0)
    settings_zero = dict.fromkeys(SETTINGS_KEYS, 0.0)
    return {
        "clearing": _affine_matrix(
            residual_fn=lambda unknowns: _policy_clearing_residuals(
                system=system, mpe=mpe, unknowns=unknowns, given=clearing_zero, policy=policy
            )[0]
        ),
        "settings": _affine_matrix(
            residual_fn=lambda unknowns: _policy_settings_residuals(
                system=system, mpe=mpe, unknowns=unknowns, given=settings_zero, policy=policy
            )
        ),
    }


def clear_markets(*, system, mpe, given, policy, clearing_matrix):
    at_zero, _ = _policy_clearing_residuals(
        system=system, mpe=mpe, unknowns=np.zeros(3, dtype=float), given=given, policy=policy
    )
    unknowns = np.linalg.solve(clearing_matrix, -at_zero)
    _, variables = _policy_clearing_residuals(
        system=system, mpe=mpe, unknowns=unknowns, given=given, policy=policy
    )
    return unknowns, variables


def solve_settings(*, system, mpe, given, policy, settings_matrix):
    at_zero = _policy_settings_residuals(
        system=system, mpe=mpe, unknowns=np.zeros(3, dtype=float), given=given, policy=policy
    )
    return np.linalg.solve(settings_matrix, -at_zero)


def reserve_rules(*, system, belief, signal_D, B_now, c_now, c_next, basis, step):
    """Closed-form dollar and CNH reserve settings (SB-3) and (SB-4) with step term."""
    m = system
    expected_surplus = m.rho_y * belief[0] - (m.Rd - m.rho_n) * belief[1] / m.S
    dollar = (
        m.R * B_now
        + expected_surplus
        - c_next
        + (m.theta_0 + m.Rd * m.Theta) * (c_now - c_next)
        + m.kappa * m.R * m.omega / m.psi * basis
        - m.Theta * step
    )
    cnh = (
        m.x * (m.rho_mu * signal_D + (m.rho_n - m.rho_mu) * belief[1] - m.d_f / m.c * c_next)
        - m.x * m.d_f * m.eta / m.c * step
    )
    return float(dollar), float(cnh)


def run_policy_path(
    *,
    system,
    mpe,
    draws,
    information,
    policy,
    basis_weight,
    deviation=None,
    initial=None,
    matrices=None,
):
    """Clear markets date by date along a sequence of innovation draws."""
    stop_unless(check=information in INFORMATION_SETS, name=f"known information: {information}")
    stop_unless(check=policy in POLICIES, name=f"known policy: {policy}")
    m = system
    augmented = m.augmented
    if matrices is None:
        matrices = build_policy_matrices(system=m, mpe=mpe, policy=policy)

    if initial is None:
        state = np.zeros(5, dtype=float)
        belief = np.zeros(5, dtype=float)
        mean = np.zeros(5, dtype=float)
        covariance = np.zeros((5, 5), dtype=float)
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
        mean, covariance, _innovation, _gain = filter_step(
            state_space=augmented, mean=mean, covariance=covariance, signal=signal
        )
        belief = mean if information == "prices" else state
        revision = belief - expected_belief
        response = solve_policy_plan(
            system=m,
            mpe=mpe,
            signal_surprise=signal_surprise,
            surplus_revision=float(m.surplus_weights @ revision[:4]),
            target_revision=float(revision[4]),
            policy=policy,
            basis_weight=basis_weight,
        )
        clearing_given = {
            "y": state[0],
            "n": state[1],
            "mu": state[2],
            "Y": float(m.surplus_weights @ belief[:4]),
            "B_now": dollar_reserves,
            "B_prev": previous_dollar_reserves,
            "M_now": cnh_reserves,
            "d_f_prev": d_f_prev,
            "n_prev": n_prev,
            "Rd_prev": Rd_prev,
            "departure": response["departure"] if policy != "MPE" else 0.0,
            "fi_belief": belief[4],
        }
        unknowns, variables = clear_markets(
            system=m,
            mpe=mpe,
            given=clearing_given,
            policy=policy,
            clearing_matrix=matrices["clearing"],
        )
        consumption, basis, planned = float(unknowns[0]), float(unknowns[1]), float(unknowns[2])
        G_now = float(variables["G"])

        target = planned
        if deviation is not None and deviation["date"] == date:
            target += deviation["consumption"]

        expected_state = augmented.transition @ belief
        settings_given = {
            "target": target,
            "y": expected_state[0],
            "n": expected_state[1],
            "mu": expected_state[2],
            "Y": float(m.surplus_weights @ expected_state[:4]),
            "B_prev": dollar_reserves,
            "d_f_prev": variables["d_f_dev"],
            "n_prev": belief[1],
            "Rd_prev": variables["Rd_dev"],
            "fi_belief": belief[4],
        }
        next_dollar_reserves, next_cnh_reserves, later = solve_settings(
            system=m,
            mpe=mpe,
            given=settings_given,
            policy=policy,
            settings_matrix=matrices["settings"],
        )
        next_dollar_reserves = float(next_dollar_reserves)
        next_cnh_reserves = float(next_cnh_reserves)
        later = float(later)

        expected_step = mpe.phi * (1.0 - mpe.lam) * G_now if policy == "MPE" else response["departure"]
        closed_dollar, closed_cnh = reserve_rules(
            system=m,
            belief=belief[:4],
            signal_D=signal[0],
            B_now=dollar_reserves,
            c_now=consumption,
            c_next=planned,
            basis=basis,
            step=expected_step,
        )

        next_expected_G = mpe.lam * G_now if policy == "MPE" else G_now
        snapshot = {
            "state": state.copy(),
            "belief": belief.copy(),
            "mean": mean.copy(),
            "covariance": covariance.copy(),
            "dollar_reserves": next_dollar_reserves,
            "previous_dollar_reserves": dollar_reserves,
            "cnh_reserves": next_cnh_reserves,
            "d_f_prev": float(variables["d_f_dev"]),
            "n_prev": float(state[1]),
            "Rd_prev": float(variables["Rd_dev"]),
            "expected_consumption": target,
            "expected_planned": later,
            "expected_G": next_expected_G,
        }
        gaps = {
            "consumption": (consumption - expected_consumption) - response["consumption"],
            "basis": basis - response["basis"],
            "planned": (planned - expected_planned) - response["planned"],
            "step": (planned - later) - expected_step,
            "dollar_reserves": next_dollar_reserves - closed_dollar,
            "cnh_reserves": next_cnh_reserves - closed_cnh,
        }
        if policy == "MPE":
            gaps["G_evolution"] = (G_now - expected_G) - response["state_surprise"]
        else:
            gaps["later"] = (later - expected_planned) - response["later"]

        records.append(
            {
                "consumption": consumption,
                "basis": basis,
                "S_hat": float(variables["S_hat"]),
                "planned": planned,
                "later": later,
                "c_p": float(variables["c_p"]),
                "G": G_now,
                "dollar_reserves": dollar_reserves,
                "cnh_reserves": cnh_reserves,
                "next_dollar_reserves": next_dollar_reserves,
                "next_cnh_reserves": next_cnh_reserves,
                "full_information": float(state[4]),
                "expected_full_information": float(belief[4]),
                "response": response,
                "snapshot": snapshot,
                "gaps": gaps,
            }
        )
        previous_dollar_reserves, dollar_reserves = dollar_reserves, next_dollar_reserves
        cnh_reserves = next_cnh_reserves
        expected_consumption, expected_planned = target, later
        expected_G = next_expected_G
        d_f_prev = float(variables["d_f_dev"])
        n_prev = float(state[1])
        Rd_prev = float(variables["Rd_dev"])
    return records


def compute_path_loss(*, system, records, basis_weight, target):
    """Discounted quadratic loss along one path against `target`."""
    return float(
        sum(
            system.beta**date
            * (
                ((record["consumption"] - record[target]) / system.c) ** 2
                + basis_weight * record["basis"] ** 2
            )
            for date, record in enumerate(records)
        )
    )
