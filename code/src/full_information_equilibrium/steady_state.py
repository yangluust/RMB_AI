from datetime import datetime, timezone
from pathlib import Path

from full_information_equilibrium.equilibrium import (
    file_hash,
    is_number,
    parity_point,
    read_yaml,
    report_residual,
    stop_unless,
    validate,
    write_record,
    write_table,
)

STEADY_STATE_COLUMNS = (
    "S",
    "c_T",
    "E",
    "x",
    "lambda",
    "psi",
    "R_d",
    "d_h",
    "d_f",
    "D",
    "M",
    "B_dollar",
    "A",
)


def steady_state_equilibrium(
    *,
    parameters_path,
    initial_conditions_path,
    exogenous_path_path,
    steady_state_path,
    output_directory,
):
    parameters, _initial_values, _paths, continuation, loaded_config = validate(
        parameters_path=parameters_path,
        initial_conditions_path=initial_conditions_path,
        exogenous_path_path=exogenous_path_path,
    )
    exchange_rate, loaded_target = steady_state_target(steady_state_path=steady_state_path)
    loaded_config["steady_state"] = loaded_target
    computed = compute_steady_state(
        exchange_rate=exchange_rate,
        reserve_ratio=parameters["x_bar"],
        endowment=continuation["y_T_bar"],
        liquidity_coefficient=continuation["mu_bar"],
        parameters=parameters,
    )
    return save_steady_state(
        steady_state_row=computed["steady_state"],
        residuals=computed["residuals"],
        parameters=parameters,
        loaded_config=loaded_config,
        config_paths={
            "parameters.yaml": parameters_path,
            "initial-conditions.yaml": initial_conditions_path,
            "exogenous-path.yaml": exogenous_path_path,
            "steady-state.yaml": steady_state_path,
        },
        output_directory=output_directory,
    )


def steady_state_target(*, steady_state_path):
    loaded = read_yaml(path=steady_state_path)
    exchange_rate = loaded.get("S")
    stop_unless(check=exchange_rate is not None, name="no required value is null: S")
    stop_unless(check=is_number(value=exchange_rate), name="required values are numbers: S")
    stop_unless(check=exchange_rate > 0, name="S>0")
    return exchange_rate, loaded


def compute_steady_state(
    *,
    exchange_rate,
    reserve_ratio,
    endowment,
    liquidity_coefficient,
    parameters,
):
    lambda_bar, psi_bar, deposit_return_bar, spending, _discount = parity_point_at(
        parameters=parameters,
        reserve_ratio=reserve_ratio,
    )
    return _allocation_and_checks(
        exchange_rate=exchange_rate,
        reserve_ratio=reserve_ratio,
        endowment=endowment,
        liquidity_coefficient=liquidity_coefficient,
        parameters=parameters,
        lambda_bar=lambda_bar,
        psi_bar=psi_bar,
        deposit_return_bar=deposit_return_bar,
        spending=spending,
    )


def compute_steady_state_given_dollar_reserves(
    *,
    dollar_reserves,
    reserve_ratio,
    endowment,
    liquidity_coefficient,
    parameters,
):
    lambda_bar, psi_bar, deposit_return_bar, spending, _discount = parity_point_at(
        parameters=parameters,
        reserve_ratio=reserve_ratio,
    )
    exchange_rate = exchange_rate_for_dollar_reserves(
        dollar_reserves=dollar_reserves,
        endowment=endowment,
        parameters=parameters,
        deposit_return_bar=deposit_return_bar,
        spending=spending,
    )
    return _allocation_and_checks(
        exchange_rate=exchange_rate,
        reserve_ratio=reserve_ratio,
        endowment=endowment,
        liquidity_coefficient=liquidity_coefficient,
        parameters=parameters,
        lambda_bar=lambda_bar,
        psi_bar=psi_bar,
        deposit_return_bar=deposit_return_bar,
        spending=spending,
    )


def parity_point_at(*, parameters, reserve_ratio):
    at_reserve_ratio = dict(parameters)
    at_reserve_ratio["x_bar"] = reserve_ratio
    return parity_point(parameters=at_reserve_ratio)


def steady_state(
    *,
    exchange_rate,
    reserve_ratio,
    endowment,
    liquidity_coefficient,
    parameters,
    psi_bar,
    deposit_return_bar,
    spending,
):
    kappa = foreign_deposit_dollar_value(
        parameters=parameters,
        deposit_return_bar=deposit_return_bar,
    )
    consumption = spending / exchange_rate
    foreign_deposits = kappa * exchange_rate
    household_deposits = liquidity_coefficient / psi_bar
    aggregate_deposits = household_deposits + foreign_deposits
    narrow_money = reserve_ratio * aggregate_deposits
    dollar_reserves = (consumption - endowment + (deposit_return_bar - 1) * kappa) / (
        parameters["R_dollar"] - 1
    )
    net_assets = dollar_reserves - foreign_deposits / exchange_rate
    return {
        "c_T": consumption,
        "d_f": foreign_deposits,
        "d_h": household_deposits,
        "D": aggregate_deposits,
        "M": narrow_money,
        "B_dollar": dollar_reserves,
        "A": net_assets,
    }


def exchange_rate_for_dollar_reserves(
    *,
    dollar_reserves,
    endowment,
    parameters,
    deposit_return_bar,
    spending,
):
    kappa = foreign_deposit_dollar_value(
        parameters=parameters,
        deposit_return_bar=deposit_return_bar,
    )
    consumption = (
        endowment
        + (parameters["R_dollar"] - 1) * dollar_reserves
        - (deposit_return_bar - 1) * kappa
    )
    stop_unless(check=consumption > 0, name="y_T_bar+(R$-1)B$-(R^d_bar-1)kappa>0")
    return spending / consumption


def foreign_deposit_dollar_value(*, parameters, deposit_return_bar):
    dollar_return = parameters["R_dollar"]
    stop_unless(check=dollar_return > deposit_return_bar, name="R$>R^d_bar")
    return parameters["gamma"] * dollar_return / (dollar_return - deposit_return_bar)


def steady_state_checks(
    *,
    allocation,
    exchange_rate,
    endowment,
    parameters,
    deposit_return_bar,
    spending,
):
    dollar_return = parameters["R_dollar"]
    residuals = [
        report_residual(
            lhs=1 / exchange_rate - deposit_return_bar / (dollar_return * exchange_rate),
            rhs=parameters["gamma"] / allocation["d_f"],
            absolute_tolerance=parameters["absolute_residual_tolerance"],
            scaled_tolerance=parameters["scaled_residual_tolerance"],
            equation="(M-5) in the form (FI-2) at a constant exchange rate",
        ),
        report_residual(
            lhs=exchange_rate * endowment - spending,
            rhs=exchange_rate * (allocation["B_dollar"] - dollar_return * allocation["B_dollar"])
            - (allocation["d_f"] - deposit_return_bar * allocation["d_f"]),
            absolute_tolerance=parameters["absolute_residual_tolerance"],
            scaled_tolerance=parameters["scaled_residual_tolerance"],
            equation="source (7), which is (M-13) with E=1, at constant stocks",
        ),
    ]
    failed = [item["equation"] for item in residuals if not item["passed"]]
    for symbol, value in (
        ("c", allocation["c_T"]),
        ("S", exchange_rate),
        ("d_h", allocation["d_h"]),
        ("d_f", allocation["d_f"]),
        ("D", allocation["D"]),
        ("M", allocation["M"]),
    ):
        if not value > 0:
            failed.append(symbol + ">0")
    stop_unless(
        check=not failed,
        name="every steady-state residual passes and positivity holds: " + "; ".join(failed),
    )
    return residuals


def save_steady_state(
    *,
    steady_state_row,
    residuals,
    parameters,
    loaded_config,
    config_paths,
    output_directory,
):
    output_directory = Path(output_directory)
    output_directory.mkdir(parents=True, exist_ok=True)
    write_table(
        path=output_directory / "steady_state.csv",
        columns=STEADY_STATE_COLUMNS,
        rows=[steady_state_row],
    )
    run_record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "cost_option": parameters["family"],
        "config_hashes": {
            name: file_hash(path=path) for name, path in config_paths.items()
        },
        "config": loaded_config,
        "residuals": residuals,
    }
    write_record(path=output_directory / "run_record.json", record=run_record)
    return {"steady_state": steady_state_row, "run_record": run_record}


def _allocation_and_checks(
    *,
    exchange_rate,
    reserve_ratio,
    endowment,
    liquidity_coefficient,
    parameters,
    lambda_bar,
    psi_bar,
    deposit_return_bar,
    spending,
):
    allocation = steady_state(
        exchange_rate=exchange_rate,
        reserve_ratio=reserve_ratio,
        endowment=endowment,
        liquidity_coefficient=liquidity_coefficient,
        parameters=parameters,
        psi_bar=psi_bar,
        deposit_return_bar=deposit_return_bar,
        spending=spending,
    )
    residuals = steady_state_checks(
        allocation=allocation,
        exchange_rate=exchange_rate,
        endowment=endowment,
        parameters=parameters,
        deposit_return_bar=deposit_return_bar,
        spending=spending,
    )
    steady_state_row = {
        "S": exchange_rate,
        "c_T": allocation["c_T"],
        "E": 1.0,
        "x": reserve_ratio,
        "lambda": lambda_bar,
        "psi": psi_bar,
        "R_d": deposit_return_bar,
        "d_h": allocation["d_h"],
        "d_f": allocation["d_f"],
        "D": allocation["D"],
        "M": allocation["M"],
        "B_dollar": allocation["B_dollar"],
        "A": allocation["A"],
    }
    return {"steady_state": steady_state_row, "residuals": residuals}
