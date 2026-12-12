"""Temporary check: does the second-best definition minimise a quadratic loss?

Not part of the pipeline. It tests hand reasoning, not the model. The
first-order system, the settings, and the illustrative persistence and
variances are those of check_second_best.py.

The definition (SB-0) of docs/intervention-incomplete-information-second-best.md
plans consumption at every later date at the annuity level of (SB-2). The
loss is the expected discounted sum of squared gaps from the
full-information allocation: consumption as a share of its steady state,
and the basis times a weight.

1. Commitment. Traders know the rule when they price at date t. After a
   surprise, a plan is a consumption level for the next date and a constant
   level afterwards. The script computes the plan that minimises the loss,
   with the liquidity leg as in the draft. It simulates both plans by
   clearing markets date by date, and compares the simulated paths with
   the plans and the simulated loss with the expected loss.
2. The restricted problem. At the plan of the definition, the script splits
   the derivative of the loss with respect to the consumption planned for
   the next date into its channels.
3. No commitment. The script computes what a change in the next date's
   consumption that traders did not expect does to the present value of
   consumption.

Run from code/:
    uv run python ../scripts/temporary/check_second_best_loss.py
"""

import itertools
from types import SimpleNamespace

import numpy as np

import check_second_best as base

POLICIES = ("definition", "commitment")
BASIS_WEIGHTS = (0.0, 1.0, 10.0)
REPORT_BASIS_WEIGHT = 0.0
PATH_CHECK = {"periods": 2000, "seed": 20261211, "basis_weight": 1.0}
LOSS_PERIODS = 2000  # dates in the expected loss; beta ** 2000 is below 1e-17
MONTE_CARLO = {
    "paths": 150, "periods": 150, "seed": 11, "basis_weight": 1.0, "standard_errors": 4.0,
}
DEVIATION = {"random_periods": 50, "quiet_periods": 6, "seed": 5, "consumption": 1.0}
REPORT_DATES = 4
GAP_TOLERANCE = 1.0e-11
# What the simulated loss measures consumption against. Under the oracle the two coincide.
LOSS_TARGETS = {
    "full_information": "full-information consumption",
    "expected_full_information": "its mean given the information",
}
CLEARING_KEYS = (
    "y", "n", "mu", "Y", "B_now", "B_prev", "M_now", "d_f_prev", "n_prev", "Rd_prev", "departure",
)
SETTINGS_KEYS = ("target", "y", "n", "mu", "Y", "B_prev", "d_f_prev", "n_prev", "Rd_prev")


def full_information_loadings(*, model):
    """(FI-19) to first order: full-information consumption per unit of each innovation."""
    m = model
    return np.array(
        [
            (m.R - 1) / ((m.R - m.rho_y) * (1 + m.theta)),
            (m.R - 1) * m.psi / ((m.R - m.rho_n) * (1 + m.theta) * m.S),
            0.0,
        ]
    )


def augment(*, model):
    """The filter's state with full-information consumption, a random walk, added."""
    m = model
    transition = np.zeros((5, 5))
    transition[:4, :4] = m.transition
    transition[4, 4] = 1.0
    loading = np.vstack([m.loading, full_information_loadings(model=m)])
    return SimpleNamespace(
        transition=transition,
        loading=loading,
        observation=np.hstack([m.observation, np.zeros((2, 1))]),
        innovation_covariance=loading @ np.diag(m.sd**2) @ loading.T,
    )


def plan(*, model, signal_surprise, surplus_revision, target_revision, policy, basis_weight):
    """The response to the surprises of one date, from a position with no earlier plan.

    Consumption and the basis at the date are affine in the consumption
    planned for the next date: rows two and three of (SB-5) with
    z = a - planned. The budget then gives the constant level afterwards.
    """
    m = model
    u_D, u_B = signal_surprise
    balance, basis_row = m.surprise_matrix[1], m.surprise_matrix[2]
    impact_matrix = np.array(
        [[balance[0] + balance[1], balance[2]], [basis_row[0] + basis_row[1], basis_row[2]]]
    )
    impact_at_zero = np.linalg.solve(impact_matrix, np.array([u_B, m.chi * u_D]))
    impact_slope = np.linalg.solve(impact_matrix, np.array([balance[1], basis_row[1]]))
    # Wealth after the date: the news less consumption and the revaluation of
    # the inherited foreign deposits, (SB-1).
    revaluation = np.array([1 + m.theta_0, m.Rd * m.kappa])
    wealth_at_zero = u_B + surplus_revision - revaluation @ impact_at_zero
    wealth_slope = -revaluation @ impact_slope
    # Consumption after the next date is (R - 1)(R * wealth - planned).
    later_at_zero = (m.R - 1) * m.R * wealth_at_zero
    later_slope = (m.R - 1) * (m.R * wealth_slope - 1)
    # Gaps from the full-information target: consumption at the date, at the
    # next date and afterwards, as shares of c_bar, and the basis at the date.
    gaps_at_zero = np.array(
        [
            (impact_at_zero[0] - target_revision) / m.c,
            -target_revision / m.c,
            (later_at_zero - target_revision) / m.c,
            impact_at_zero[1],
        ]
    )
    gaps_slope = np.array([impact_slope[0] / m.c, 1 / m.c, later_slope / m.c, impact_slope[1]])
    discount = np.array([1.0, m.beta, m.beta**2 / (1 - m.beta), basis_weight])
    if policy == "definition":
        planned = later_at_zero / (1 - later_slope)
    elif policy == "commitment":
        planned = -(discount * gaps_slope) @ gaps_at_zero / ((discount * gaps_slope) @ gaps_slope)
    else:
        raise ValueError(f"unknown policy: {policy}")
    gaps = gaps_at_zero + gaps_slope * planned
    later = later_at_zero + later_slope * planned
    return {
        "consumption": impact_at_zero[0] + impact_slope[0] * planned,
        "basis": impact_at_zero[1] + impact_slope[1] * planned,
        "planned": planned,
        "later": later,
        "departure": planned - later,
        "gaps": gaps,
        "loss": discount @ gaps**2,
        # The derivative of the loss with respect to the planned consumption.
        "channels": {
            "consumption at the date": 2 * discount[0] * gaps[0] * gaps_slope[0],
            "basis at the date": 2 * discount[3] * gaps[3] * gaps_slope[3],
            "wealth": 2 * discount[2] * gaps[2] * (m.R - 1) * m.R * wealth_slope / m.c,
            "outcome and budget given": 2 * (discount[1] * gaps[1] - discount[2] * gaps[2] * (m.R - 1))
            / m.c,
        },
        "impact_slope": impact_slope,
        "wealth_slope": wealth_slope,
    }


def departure_formula(*, model, response, basis_weight):
    """The departure of the commitment plan, from its first-order condition."""
    m = model
    gaps = response["gaps"]
    return -m.R * (
        response["impact_slope"][0] * m.c * gaps[0]
        + basis_weight * m.c**2 * response["impact_slope"][1] * gaps[3]
        + response["wealth_slope"] * m.c * gaps[2]
    )


def clearing_residuals(*, model, unknowns, given):
    """(L9), (L10) and the consumption rule at one date.

    The unknowns are consumption, the basis and the consumption planned for
    the next date.
    """
    residuals, variables = base.first_order_conditions(model=model, unknowns=unknowns, given=given)
    residuals[2] -= given["departure"] / model.R
    return residuals, variables


def settings_residuals(*, model, unknowns, given):
    """Expected market clearing at the next date with the basis at one.

    The unknowns are the dollar reserves and the CNH reserves for the next
    date and the consumption then planned for the date after.
    """
    dollar_reserves, cnh_reserves, later = unknowns
    residuals, _variables = base.first_order_conditions(
        model=model,
        unknowns=np.array([given["target"], 0.0, later]),
        given={
            "y": given["y"], "n": given["n"], "mu": given["mu"], "Y": given["Y"],
            "B_now": dollar_reserves, "B_prev": given["B_prev"], "M_now": cnh_reserves,
            "d_f_prev": given["d_f_prev"], "n_prev": given["n_prev"], "Rd_prev": given["Rd_prev"],
        },
    )
    return residuals


def system_matrix(*, residuals):
    """The matrix of three residuals that are affine in three unknowns."""
    at_zero = residuals(np.zeros(3))
    return np.column_stack([residuals(unit) - at_zero for unit in np.eye(3)])


def system_matrices(*, model):
    clearing_zero = dict.fromkeys(CLEARING_KEYS, 0.0)
    settings_zero = dict.fromkeys(SETTINGS_KEYS, 0.0)
    return {
        "clearing": system_matrix(
            residuals=lambda unknowns: clearing_residuals(
                model=model, unknowns=unknowns, given=clearing_zero
            )[0]
        ),
        "settings": system_matrix(
            residuals=lambda unknowns: settings_residuals(
                model=model, unknowns=unknowns, given=settings_zero
            )
        ),
    }


def run_policy_path(
    *, model, augmented, matrices, draws, information, policy, basis_weight, deviation
):
    """Clear markets date by date under a policy for planned consumption.

    At the end of each date the reserves for the next date are those at
    which markets are expected to clear with consumption at its planned
    level and the basis at one. `deviation` is None, or the date and the
    amount by which the reserves chosen at the end of that date aim above
    the consumption that the traders of that date expected.
    """
    if information not in base.INFORMATION:
        raise ValueError(f"unknown information: {information}")
    m = model
    state, belief, mean, covariance = np.zeros(5), np.zeros(5), np.zeros(5), np.zeros((5, 5))
    dollar_reserves = previous_dollar_reserves = cnh_reserves = 0.0
    d_f_prev = n_prev = Rd_prev = 0.0
    expected_consumption = expected_later = 0.0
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
        response = plan(
            model=m,
            signal_surprise=signal_surprise,
            surplus_revision=m.surplus_weights @ revision[:4],
            target_revision=revision[4],
            policy=policy,
            basis_weight=basis_weight,
        )
        given = {
            "y": state[0], "n": state[1], "mu": state[2], "Y": m.surplus_weights @ belief[:4],
            "B_now": dollar_reserves, "B_prev": previous_dollar_reserves, "M_now": cnh_reserves,
            "d_f_prev": d_f_prev, "n_prev": n_prev, "Rd_prev": Rd_prev,
            "departure": response["departure"],
        }
        at_zero, _ = clearing_residuals(model=m, unknowns=np.zeros(3), given=given)
        unknowns = np.linalg.solve(matrices["clearing"], -at_zero)
        _, variables = clearing_residuals(model=m, unknowns=unknowns, given=given)
        consumption, basis, planned = unknowns
        target = planned
        if deviation is not None and deviation["date"] == date:
            target += deviation["consumption"]
        expected_state = augmented.transition @ belief
        settings_given = {
            "target": target, "y": expected_state[0], "n": expected_state[1],
            "mu": expected_state[2], "Y": m.surplus_weights @ expected_state[:4],
            "B_prev": dollar_reserves, "d_f_prev": variables["d_f_dev"], "n_prev": belief[1],
            "Rd_prev": variables["Rd_dev"],
        }
        next_dollar_reserves, next_cnh_reserves, later = np.linalg.solve(
            matrices["settings"],
            -settings_residuals(model=m, unknowns=np.zeros(3), given=settings_given),
        )
        # (SB-3) and (SB-4) at the planned consumption, plus the terms in the departure.
        closed_form_dollar = (
            base.dollar_reserve_rule(
                model=m, B_now=dollar_reserves, belief=belief[:4], c_p=planned,
                z=consumption - planned, E_hat=basis,
            )
            - m.Theta * response["departure"]
        )
        closed_form_cnh = (
            base.cnh_reserve_rule(model=m, v_D=signal[0], belief=belief[:4], c_p=planned)
            - m.x * m.d_f * m.eta / m.c * response["departure"]
        )
        records.append(
            {
                "consumption": consumption, "basis": basis, "planned": planned, "later": later,
                "dollar_reserves": dollar_reserves, "next_dollar_reserves": next_dollar_reserves,
                "next_cnh_reserves": next_cnh_reserves, "full_information": state[4],
                "expected_full_information": belief[4], "response": response,
                "gaps": {
                    "consumption": (consumption - expected_consumption) - response["consumption"],
                    "basis": basis - response["basis"],
                    "plan for the next date": (planned - expected_later) - response["planned"],
                    "plan for later dates": (later - expected_later) - response["later"],
                    "dollar reserves": next_dollar_reserves - closed_form_dollar,
                    "CNH reserves": next_cnh_reserves - closed_form_cnh,
                },
            }
        )
        previous_dollar_reserves, dollar_reserves = dollar_reserves, next_dollar_reserves
        cnh_reserves = next_cnh_reserves
        expected_consumption, expected_later = planned, later
        d_f_prev, n_prev, Rd_prev = variables["d_f_dev"], state[1], variables["Rd_dev"]
    return records


def path_loss(*, model, records, basis_weight, target):
    """The discounted loss along one path, against one of LOSS_TARGETS."""
    return sum(
        model.beta**date
        * (
            ((record["consumption"] - record[target]) / model.c) ** 2
            + basis_weight * record["basis"] ** 2
        )
        for date, record in enumerate(records)
    )


def surprise_distributions(*, model, augmented, information, periods):
    """For each date from a known state: the map from the surprises to the
    revision of beliefs, the covariance of the surprises, and the posterior
    variance of full-information consumption."""
    if information == "oracle":
        for _ in range(periods):
            yield augmented.loading, np.diag(model.sd**2), 0.0
    elif information == "prices":
        covariance = np.zeros((5, 5))
        for _ in range(periods):
            predicted = (
                augmented.transition @ covariance @ augmented.transition.T
                + augmented.innovation_covariance
            )
            _mean, covariance, _innovation, gain = base.filter_step(
                model=augmented, mean=np.zeros(5), covariance=covariance, signal=np.zeros(2)
            )
            yield gain, augmented.observation @ predicted @ augmented.observation.T, covariance[4, 4]
    else:
        raise ValueError(f"unknown information: {information}")


def expected_loss(*, model, augmented, information, policy, basis_weight, periods):
    """The expected discounted loss over `periods` dates from a known state.

    Returns the part that depends on the policy and the part that is the
    posterior variance of full-information consumption.
    """
    m = model
    policy_part = estimation_part = 0.0
    distributions = surprise_distributions(
        model=m, augmented=augmented, information=information, periods=periods
    )
    for date, (revision_map, covariance, target_variance) in enumerate(distributions):
        gap_map = np.column_stack(
            [
                plan(
                    model=m,
                    signal_surprise=augmented.observation @ column,
                    surplus_revision=m.surplus_weights @ column[:4],
                    target_revision=column[4],
                    policy=policy,
                    basis_weight=basis_weight,
                )["gaps"]
                for column in revision_map.T
            ]
        )
        at_date, next_date, later, basis = np.einsum("ij,jk,ik->i", gap_map, covariance, gap_map)
        remaining = periods - 1 - date
        next_weight = m.beta if remaining >= 1 else 0.0
        later_weight = (
            m.beta**2 * (1 - m.beta ** (remaining - 1)) / (1 - m.beta) if remaining >= 2 else 0.0
        )
        policy_part += m.beta**date * (
            at_date + basis_weight * basis + next_weight * next_date + later_weight * later
        )
        estimation_part += m.beta**date * target_variance / m.c**2
    return policy_part, estimation_part


def check_paths(*, model, augmented, matrices):
    failures = []
    settings = PATH_CHECK
    draws = (
        np.random.default_rng(settings["seed"]).standard_normal((settings["periods"], 3))
        * model.sd
    )
    print(
        f"  largest gap between market clearing and the plans over {settings['periods']} dates, "
        f"basis weight {settings['basis_weight']}"
    )
    for information, policy in itertools.product(base.INFORMATION, POLICIES):
        records = run_policy_path(
            model=model, augmented=augmented, matrices=matrices, draws=draws,
            information=information, policy=policy, basis_weight=settings["basis_weight"],
            deviation=None,
        )
        largest = {
            name: max(abs(record["gaps"][name]) for record in records)
            for name in records[0]["gaps"]
        }
        if policy == "commitment":
            largest["departure formula"] = max(
                abs(
                    record["response"]["departure"]
                    - departure_formula(
                        model=model, response=record["response"],
                        basis_weight=settings["basis_weight"],
                    )
                )
                for record in records
            )
        worst = max(largest, key=largest.get)
        print(f"    {information + ', ' + policy:<22}{largest[worst]:.2e}  ({worst})")
        failures += [
            f"{information}, {policy}: {name}"
            for name, value in largest.items()
            if value > GAP_TOLERANCE
        ]
    return failures


def report_departure_sign(*, model, augmented, matrices):
    settings = PATH_CHECK
    draws = (
        np.random.default_rng(settings["seed"]).standard_normal((settings["periods"], 3))
        * model.sd
    )
    for information in base.INFORMATION[::-1]:
        records = run_policy_path(
            model=model, augmented=augmented, matrices=matrices, draws=draws,
            information=information, policy="commitment", basis_weight=REPORT_BASIS_WEIGHT,
            deviation=None,
        )
        opposite = np.mean(
            [record["response"]["departure"] * record["response"]["gaps"][0] < 0 for record in records]
        )
        print(
            f"  {information}, basis weight {REPORT_BASIS_WEIGHT:g}: the departure has the sign "
            f"opposite to the consumption gap of the date at {opposite:.3f} of "
            f"{settings['periods']} dates"
        )


def report_channels(*, model, augmented):
    print(
        "  derivative of the loss with respect to the consumption planned for the next date,\n"
        "  at the plan of the definition, oracle, per dollar of innovation, by channel"
    )
    names = ("consumption at the date", "basis at the date", "wealth", "outcome and budget given")
    print("  " + " " * 34 + "".join(f"{name:>26}" for name in names))
    for label, shock in base.unit_shocks(model=model).items():
        revision = augmented.loading @ shock[:3]
        for basis_weight in (0.0, 1.0):
            response = plan(
                model=model,
                signal_surprise=augmented.observation @ revision,
                surplus_revision=model.surplus_weights @ revision[:4],
                target_revision=revision[4],
                policy="definition",
                basis_weight=basis_weight,
            )
            print(
                f"  {label + f', weight {basis_weight:g}':<34}"
                + "".join(f"{response['channels'][name]:>26.5f}" for name in names)
            )
    print(
        "  effect of one more dollar of planned consumption on consumption and the basis "
        f"at the date: {response['impact_slope'][0]:.4f}, {response['impact_slope'][1]:.4f}"
    )


def report_first_date(*, model, augmented, matrices):
    m = model
    print(
        f"  paths after one innovation of one dollar at date 0, basis weight {REPORT_BASIS_WEIGHT:g}: "
        "consumption at dates 0 to 3, then dollar reserves in place at dates 1 to 3"
    )
    for label, shock in base.unit_shocks(model=m).items():
        draws = np.zeros((REPORT_DATES, 3))
        draws[0] = shock[:3]
        full_information = full_information_loadings(model=m) @ shock[:3]
        print(f"    {label}: full-information consumption {full_information:.5f}")
        for information, policy in itertools.product(base.INFORMATION[::-1], POLICIES):
            records = run_policy_path(
                model=m, augmented=augmented, matrices=matrices, draws=draws,
                information=information, policy=policy, basis_weight=REPORT_BASIS_WEIGHT,
                deviation=None,
            )
            values = [record["consumption"] for record in records] + [
                record["dollar_reserves"] for record in records[1:]
            ]
            print(
                f"      {information + ', ' + policy:<22}"
                + "".join(f"{value:>10.5f}" for value in values)
                + f"   basis at date 0 {records[0]['basis']:>9.5f}"
            )
    print("  settings for date 1 as functions of the two date-0 prices, price information")
    # Innovations that move one signal each: mu for deposit demand, y for the surplus.
    signal_draws = (np.array([0.0, 0.0, m.psi]), np.array([1.0, 0.0, 0.0]))
    for policy in POLICIES:
        unit = [
            run_policy_path(
                model=m, augmented=augmented, matrices=matrices, draws=draw[None, :],
                information="prices", policy=policy, basis_weight=REPORT_BASIS_WEIGHT,
                deviation=None,
            )[0]
            for draw in signal_draws
        ]
        prices = np.array(
            [[-record["consumption"] / m.c for record in unit], [record["basis"] for record in unit]]
        )
        rule = {
            "dollar reserves": [record["next_dollar_reserves"] for record in unit],
            "CNH reserves": [record["next_cnh_reserves"] for record in unit],
            "expected S_hat": [-record["planned"] / m.c for record in unit],
        }
        for name, values in rule.items():
            on_S, on_E = np.array(values) @ np.linalg.inv(prices)
            print(f"    {policy + ', ' + name:<30}{on_S:+10.5f} * S_hat {on_E:+10.5f} * E_hat")


def report_losses(*, model, augmented):
    print(
        f"  expected discounted loss from a known state over {LOSS_PERIODS} dates, times 1e6: "
        "the part that depends on policy, by basis weight"
    )
    print(
        "    weight   oracle def.   oracle com.     ratio   prices def.   prices com.     ratio"
    )
    for basis_weight in BASIS_WEIGHTS:
        losses = {
            (information, policy): expected_loss(
                model=model, augmented=augmented, information=information, policy=policy,
                basis_weight=basis_weight, periods=LOSS_PERIODS,
            )
            for information, policy in itertools.product(base.INFORMATION, POLICIES)
        }
        row = f"    {basis_weight:>6g}"
        for information in base.INFORMATION[::-1]:
            definition = losses[(information, "definition")][0]
            commitment = losses[(information, "commitment")][0]
            row += f"{1e6 * definition:>14.4f}{1e6 * commitment:>14.4f}{commitment / definition:>10.4f}"
        print(row)
    estimation = losses[("prices", "definition")][1]
    print(
        "    posterior variance of full-information consumption under price information, "
        f"the same for every policy, times 1e6: {1e6 * estimation:.4f}"
    )


def check_monte_carlo(*, model, augmented, matrices, information):
    """Simulated losses against the expected losses, on common draws for the two plans."""
    settings = MONTE_CARLO
    generator = np.random.default_rng(settings["seed"])
    simulated = {key: [] for key in itertools.product(LOSS_TARGETS, POLICIES)}
    for _ in range(settings["paths"]):
        draws = generator.standard_normal((settings["periods"], 3)) * model.sd
        for policy in POLICIES:
            records = run_policy_path(
                model=model, augmented=augmented, matrices=matrices, draws=draws,
                information=information, policy=policy,
                basis_weight=settings["basis_weight"], deviation=None,
            )
            for target in LOSS_TARGETS:
                simulated[(target, policy)].append(
                    path_loss(
                        model=model, records=records,
                        basis_weight=settings["basis_weight"], target=target,
                    )
                )
    expected = {
        policy: expected_loss(
            model=model, augmented=augmented, information=information, policy=policy,
            basis_weight=settings["basis_weight"], periods=settings["periods"],
        )
        for policy in POLICIES
    }
    print(
        f"  {information}: simulated loss over {settings['periods']} dates, times 1e6, "
        f"{settings['paths']} paths, basis weight {settings['basis_weight']:g}: "
        "simulated (standard error) and expected"
    )
    failures = []
    for target, description in LOSS_TARGETS.items():
        samples = {policy: np.array(simulated[(target, policy)]) for policy in POLICIES}
        samples["definition less commitment"] = samples["definition"] - samples["commitment"]
        # The loss against full-information consumption adds its posterior variance.
        predicted = {
            policy: expected[policy][0]
            + (expected[policy][1] if target == "full_information" else 0.0)
            for policy in POLICIES
        }
        predicted["definition less commitment"] = predicted["definition"] - predicted["commitment"]
        print(f"    against {description}")
        for name, sample in samples.items():
            mean = sample.mean()
            standard_error = sample.std(ddof=1) / np.sqrt(len(sample))
            print(
                f"      {name:<28}{1e6 * mean:>10.4f} ({1e6 * standard_error:.4f})"
                f"{1e6 * predicted[name]:>10.4f}"
            )
            if abs(mean - predicted[name]) > settings["standard_errors"] * standard_error:
                failures.append(
                    f"{information}, against {description}: simulated and expected {name} disagree"
                )
    return failures


def check_deviation(*, model, augmented, matrices, information):
    """A change in the next date's consumption that traders did not expect."""
    m = model
    settings = DEVIATION
    random_periods, size = settings["random_periods"], settings["consumption"]
    draws = np.zeros((random_periods + settings["quiet_periods"], 3))
    draws[:random_periods] = (
        np.random.default_rng(settings["seed"]).standard_normal((random_periods, 3)) * m.sd
    )
    last = random_periods - 1
    paths = {
        amount: run_policy_path(
            model=m, augmented=augmented, matrices=matrices, draws=draws,
            information=information, policy="definition", basis_weight=0.0,
            deviation=None if amount == 0.0 else {"date": last, "consumption": amount},
        )
        for amount in (-size, 0.0, size)
    }
    change = np.array(
        [
            (up["consumption"] - down["consumption"]) / (2 * size)
            for up, down in zip(paths[size][last + 1 :], paths[-size][last + 1 :])
        ]
    )
    present_value = change[0] + change[1] / (m.R - 1)
    print(
        f"  {information}: one dollar more consumption at the next date than traders expected "
        f"changes consumption at later dates by {change[1]:.6f} a date and the present value "
        f"of consumption by {present_value:.6f}; -theta_0 = {-m.theta_0:.6f}"
    )
    failures = []
    if abs(change[0] - 1) > GAP_TOLERANCE or np.max(np.abs(change[1:] - change[1])) > GAP_TOLERANCE:
        failures.append(f"{information}: the deviation does not give a constant later change")
    if abs(present_value + m.theta_0) > 1.0e-9:
        failures.append(f"{information}: the present value change is not -theta_0")
    if information == "oracle":
        # With no later innovations the oracle path is the expected path.
        target = paths[0.0][last]["full_information"]
        gap = (paths[0.0][last]["planned"] - target) / m.c

        def continuation_loss(records):
            next_gap = (records[last + 1]["consumption"] - target) / m.c
            later_gap = (records[last + 2]["consumption"] - target) / m.c
            return m.beta * next_gap**2 + m.beta**2 / (1 - m.beta) * later_gap**2

        derivative = (continuation_loss(paths[size]) - continuation_loss(paths[-size])) / (2 * size)
        formula = -2 * m.beta * m.theta_0 * gap / m.c
        print(
            f"    expected gap of consumption from full information, share of c_bar: {gap:.3e}; "
            f"derivative of the continuation loss with respect to the deviation: "
            f"{derivative:.6e}; -2 beta theta_0 gap / c_bar = {formula:.6e}"
        )
        if abs(derivative - formula) > 1.0e-9 * max(abs(formula), 1.0e-12):
            failures.append("oracle: the derivative of the continuation loss differs from its formula")
    return failures


def main():
    parameters, continuation, steady = base.load_config()
    failures = []
    for persistence in base.PERSISTENCE_CASES:
        model = base.build_model(
            parameters=parameters, continuation=continuation, steady=steady,
            persistence=persistence, relative_sd=base.RELATIVE_SD,
        )
        augmented = augment(model=model)
        matrices = system_matrices(model=model)
        print(f"\ncase {persistence}")
        case_failures = check_paths(model=model, augmented=augmented, matrices=matrices)
        report_departure_sign(model=model, augmented=augmented, matrices=matrices)
        report_channels(model=model, augmented=augmented)
        report_first_date(model=model, augmented=augmented, matrices=matrices)
        report_losses(model=model, augmented=augmented)
        for information in base.INFORMATION:
            case_failures += check_monte_carlo(
                model=model, augmented=augmented, matrices=matrices, information=information
            )
        for information in base.INFORMATION:
            case_failures += check_deviation(
                model=model, augmented=augmented, matrices=matrices, information=information
            )
        failures += [f"{persistence}: {failure}" for failure in case_failures]
    if failures:
        raise SystemExit("FAILED: " + "; ".join(failures))
    print("\nall checks passed")


if __name__ == "__main__":
    main()
