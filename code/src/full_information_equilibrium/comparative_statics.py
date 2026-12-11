from pathlib import Path

from full_information_equilibrium.equilibrium import (
    OPTION_B,
    CheckFailed,
    stop_unless,
    validate,
)
from full_information_equilibrium.steady_state import (
    compute_steady_state,
    compute_steady_state_given_dollar_reserves,
    steady_state_target,
)

CONFIG_DIRECTORY = Path(__file__).resolve().parents[2] / "config"


def load_baseline(*, config_directory=CONFIG_DIRECTORY):
    config_directory = Path(config_directory)
    parameters, _initial_values, _paths, continuation, _loaded = validate(
        parameters_path=config_directory / "parameters.yaml",
        initial_conditions_path=config_directory / "initial-conditions.yaml",
        exogenous_path_path=config_directory / "exogenous-path.yaml",
    )
    exchange_rate, _loaded_target = steady_state_target(
        steady_state_path=config_directory / "steady-state.yaml",
    )
    computed = compute_steady_state(
        exchange_rate=exchange_rate,
        reserve_ratio=parameters["x_bar"],
        endowment=continuation["y_T_bar"],
        liquidity_coefficient=continuation["mu_bar"],
        parameters=parameters,
    )
    return {
        "parameters": parameters,
        "endowment": continuation["y_T_bar"],
        "liquidity_coefficient": continuation["mu_bar"],
        "steady_state": computed["steady_state"],
    }


def exchange_rate_against_reserves(*, baseline, reserve_ratios):
    return _curve(
        points=[
            _holding_dollar_reserves(
                baseline=baseline,
                reserve_ratio=reserve_ratio,
                rho=baseline["parameters"]["rho"],
            )
            for reserve_ratio in reserve_ratios
        ]
    )


def narrow_money_against_dollar_reserves(*, baseline, reserve_ratios):
    return _curve(
        points=[
            _holding_exchange_rate(
                baseline=baseline,
                reserve_ratio=reserve_ratio,
                rho=baseline["parameters"]["rho"],
            )
            for reserve_ratio in reserve_ratios
        ]
    )


def exchange_rate_against_rho(*, baseline, rhos):
    stop_unless(
        check=baseline["parameters"]["family"] == OPTION_B,
        name="the rho curve uses cost option B",
    )
    liquidity_scale = baseline["steady_state"]["lambda"]
    points = []
    for rho in rhos:
        reserve_ratio = _reserve_ratio_for_peg(
            baseline=baseline,
            rho=rho,
            liquidity_scale=liquidity_scale,
        )
        if reserve_ratio is None:
            continue
        points.append(
            _holding_dollar_reserves(
                baseline=baseline,
                reserve_ratio=reserve_ratio,
                rho=rho,
            )
        )
    return _curve(points=points)


def _curve(*, points):
    admissible = [point for point in points if point is not None]
    stop_unless(check=admissible, name="the curve has a steady state at some grid point")
    return admissible


def _holding_dollar_reserves(*, baseline, reserve_ratio, rho):
    try:
        computed = compute_steady_state_given_dollar_reserves(
            dollar_reserves=baseline["steady_state"]["B_dollar"],
            reserve_ratio=reserve_ratio,
            endowment=baseline["endowment"],
            liquidity_coefficient=baseline["liquidity_coefficient"],
            parameters=_parameters_at(baseline=baseline, rho=rho),
        )
    except CheckFailed:
        return None
    return _point(computed=computed, rho=rho)


def _holding_exchange_rate(*, baseline, reserve_ratio, rho):
    try:
        computed = compute_steady_state(
            exchange_rate=baseline["steady_state"]["S"],
            reserve_ratio=reserve_ratio,
            endowment=baseline["endowment"],
            liquidity_coefficient=baseline["liquidity_coefficient"],
            parameters=_parameters_at(baseline=baseline, rho=rho),
        )
    except CheckFailed:
        return None
    return _point(computed=computed, rho=rho)


def _parameters_at(*, baseline, rho):
    parameters = dict(baseline["parameters"])
    parameters["rho"] = rho
    return parameters


def _point(*, computed, rho):
    point = dict(computed["steady_state"])
    point["rho"] = rho
    return point


def _reserve_ratio_for_peg(*, baseline, rho, liquidity_scale):
    parameters = baseline["parameters"]
    lambda_1 = parameters["lambda_1"]
    one_minus_beta = 1 - parameters["beta"]
    peak = 1 / (1 + lambda_1)
    required = one_minus_beta / (rho * liquidity_scale)
    if required <= 0 or required >= _peg_shape(reserve_ratio=peak, lambda_1=lambda_1):
        return None
    low = peak
    high = 1.0
    tolerance = parameters["absolute_residual_tolerance"]
    while True:
        midpoint = 0.5 * (low + high)
        gap = (
            rho
            * liquidity_scale
            * _peg_shape(reserve_ratio=midpoint, lambda_1=lambda_1)
            - one_minus_beta
        )
        if abs(gap) <= tolerance:
            return midpoint
        stop_unless(
            check=low < midpoint < high,
            name="bisection on the reserve ratio reaches the absolute residual tolerance",
        )
        if gap > 0:
            low = midpoint
        else:
            high = midpoint


def _peg_shape(*, reserve_ratio, lambda_1):
    return reserve_ratio * (1 - reserve_ratio) ** lambda_1
