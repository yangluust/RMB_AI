import csv
import hashlib
import json
import math
from datetime import datetime, timezone
from pathlib import Path

import yaml

OPTION_A = "rational_zero_reserve_lambda"
OPTION_B = "reis_fitted"
PATH_COLUMNS = (
    "t",
    "c_T",
    "S",
    "E",
    "x",
    "lambda",
    "psi",
    "R_d",
    "d_h",
    "d_f",
    "n",
    "D",
    "M",
    "B_dollar",
    "A",
    "delta_B_dollar",
    "delta_M",
)


class CheckFailed(Exception):
    def __init__(self, *, check, date=None):
        self.check = check
        self.date = date
        if date is None:
            message = check
        else:
            message = f"{check} at date {date}"
        super().__init__(message)


def stop_unless(*, check, name, date=None):
    if not check:
        raise CheckFailed(check=name, date=date)


def report_residual(*, lhs, rhs, absolute_tolerance, scaled_tolerance, equation, date=None):
    absolute = abs(lhs - rhs)
    if lhs == 0 and rhs == 0:
        scaled = 0.0
    else:
        scaled = absolute / max(abs(lhs), abs(rhs))
    passed = absolute <= absolute_tolerance or scaled <= scaled_tolerance
    return {
        "equation": equation,
        "date": date,
        "absolute": absolute,
        "scaled": scaled,
        "passed": passed,
    }


def full_information_equilibrium(
    *,
    parameters_path,
    initial_conditions_path,
    exogenous_path_path,
    output_directory,
):
    parameters, initial_values, paths, continuation, loaded_config = validate(
        parameters_path=parameters_path,
        initial_conditions_path=initial_conditions_path,
        exogenous_path_path=exogenous_path_path,
    )
    computed = compute_equilibrium(
        parameters=parameters,
        initial_values=initial_values,
        paths=paths,
        continuation=continuation,
    )
    return save(
        paths=paths,
        consumption=computed["consumption"],
        prices_and_deposits=computed["prices_and_deposits"],
        reserves=computed["reserves"],
        parameters=parameters,
        continuation=continuation,
        lambda_bar=computed["lambda_bar"],
        psi_bar=computed["psi_bar"],
        deposit_return_bar=computed["deposit_return_bar"],
        wealth=computed["wealth"],
        omega=computed["omega"],
        budget_residual=computed["budget_residual"],
        residuals=computed["residuals"],
        loaded_config=loaded_config,
        config_paths={
            "parameters.yaml": parameters_path,
            "initial-conditions.yaml": initial_conditions_path,
            "exogenous-path.yaml": exogenous_path_path,
        },
        output_directory=output_directory,
    )


def compute_equilibrium(*, parameters, initial_values, paths, continuation):
    lambda_bar, psi_bar, deposit_return_bar, spending, discount = parity_point(
        parameters=parameters,
    )
    endowment_sum, noise_sum = tails(
        paths=paths,
        continuation=continuation,
        parameters=parameters,
        discount=discount,
    )
    wealth, omega, consumption = consumption_path(
        initial_values=initial_values,
        endowment_sum=endowment_sum,
        noise_sum=noise_sum,
        parameters=parameters,
        psi_bar=psi_bar,
        spending=spending,
        horizon=paths["horizon"],
    )
    prices_and_deposits = price_and_deposit_paths(
        consumption=consumption,
        paths=paths,
        parameters=parameters,
        psi_bar=psi_bar,
        spending=spending,
    )
    reserves = reserve_paths(
        initial_values=initial_values,
        paths=paths,
        consumption=consumption,
        prices_and_deposits=prices_and_deposits,
        parameters=parameters,
        deposit_return_bar=deposit_return_bar,
        spending=spending,
    )
    budget_residual, residuals = checks(
        initial_values=initial_values,
        paths=paths,
        consumption=consumption,
        prices_and_deposits=prices_and_deposits,
        reserves=reserves,
        parameters=parameters,
        deposit_return_bar=deposit_return_bar,
        spending=spending,
        discount=discount,
        wealth=wealth,
        continuation=continuation,
    )
    return {
        "lambda_bar": lambda_bar,
        "psi_bar": psi_bar,
        "deposit_return_bar": deposit_return_bar,
        "spending": spending,
        "discount": discount,
        "wealth": wealth,
        "omega": omega,
        "consumption": consumption,
        "prices_and_deposits": prices_and_deposits,
        "reserves": reserves,
        "budget_residual": budget_residual,
        "residuals": residuals,
    }


def validate(*, parameters_path, initial_conditions_path, exogenous_path_path):
    loaded_config = {
        "parameters": read_yaml(path=parameters_path),
        "initial_conditions": read_yaml(path=initial_conditions_path),
        "exogenous_path": read_yaml(path=exogenous_path_path),
    }
    parameters = loaded_config["parameters"]
    initial_values = loaded_config["initial_conditions"]
    exogenous = loaded_config["exogenous_path"]
    phi = parameters.get("phi") or {}
    solver = parameters.get("solver") or {}
    family = phi.get("family")
    missing = _missing_required(parameters=parameters, initial_values=initial_values, exogenous=exogenous)
    stop_unless(
        check=not missing,
        name="no required value is null: " + ", ".join(missing),
    )
    stop_unless(
        check=family in (OPTION_A, OPTION_B),
        name="phi.family is rational_zero_reserve_lambda or reis_fitted",
    )
    _stop_unless_numbers(
        parameters=parameters,
        initial_values=initial_values,
        exogenous=exogenous,
        family=family,
    )
    observations = sorted(exogenous["observations"], key=lambda entry: entry["t"])
    dates = [entry["t"] for entry in observations]
    horizon = max(dates) if dates else None
    stop_unless(
        check=dates == list(range(horizon + 1)),
        name="the listed dates are t=0,...,J with none missing",
    )
    continuation = exogenous["continuation"]
    parsed = {
        "beta": parameters["beta"],
        "iota": parameters["iota"],
        "y_NT": parameters["y_NT"],
        "gamma": parameters["gamma"],
        "R_dollar": parameters["R_dollar"],
        "x_bar": parameters["x_bar"],
        "family": family,
        "lambda_1": phi.get("lambda_1"),
        "lambda_3": phi.get("lambda_3"),
        "rho": phi.get("rho"),
        "absolute_residual_tolerance": solver["absolute_residual_tolerance"],
        "scaled_residual_tolerance": solver["scaled_residual_tolerance"],
    }
    stop_unless(
        check=(
            0 < parsed["beta"] < 1
            and parsed["iota"] > 0
            and parsed["y_NT"] > 0
            and parsed["gamma"] > 0
            and parsed["R_dollar"] > 0
            and 0 < parsed["x_bar"] < 1
        ),
        name="0<beta<1, iota,y_NT,gamma,R$>0, and 0<x_bar<1",
    )
    stop_unless(
        check=(
            parsed["absolute_residual_tolerance"] >= 0
            and parsed["scaled_residual_tolerance"] >= 0
        ),
        name="the residual tolerances are nonnegative",
    )
    stop_unless(
        check=(
            initial_values["d_foreign_minus_1"] > 0
            and initial_values["R_deposit_minus_1"] > 0
            and initial_values["M_minus_1"] > 0
        ),
        name="d^f_{-1}>0, R^d_{-1}>0, and M_{-1}>0",
    )
    y_T = [entry["y_T"] for entry in observations]
    noise = [entry["n"] for entry in observations]
    mu = [entry["mu"] for entry in observations]
    stop_unless(
        check=all(value > 0 for value in y_T) and all(value > 0 for value in mu),
        name="y_{T,t}>0 and mu_t>0 at every listed date",
    )
    stop_unless(
        check=(
            0 <= continuation["rho_y"] < 1
            and 0 <= continuation["rho_n"] < 1
            and 0 <= continuation["rho_mu"] < 1
            and continuation["y_T_bar"] > 0
            and continuation["mu_bar"] > 0
        ),
        name="0<=rho_y,rho_n,rho_mu<1, y_T_bar>0, and mu_bar>0",
    )
    if family == OPTION_B:
        stop_unless(
            check=all(phi.get(key) is not None for key in ("lambda_1", "lambda_3", "rho")),
            name="lambda_1, lambda_3, and rho are supplied",
        )
        stop_unless(
            check=(
                parsed["lambda_1"] > 0
                and parsed["lambda_3"] > 0
                and parsed["rho"] > 0
                and parsed["x_bar"] > 1 / (1 + parsed["lambda_1"])
            ),
            name="lambda_1,lambda_3,rho>0 and x_bar>1/(1+lambda_1)",
        )
    paths = {"y_T": y_T, "n": noise, "mu": mu, "horizon": horizon}
    return parsed, initial_values, paths, continuation, loaded_config


def parity_point(*, parameters):
    beta = parameters["beta"]
    x_bar = parameters["x_bar"]
    family = parameters["family"]
    if family == OPTION_A:
        sqrt_beta = math.sqrt(beta)
        lambda_bar = (1 - sqrt_beta) / (1 - x_bar * sqrt_beta)
        phi = (1 - sqrt_beta) * (1 - x_bar)
        psi_bar = (1 - sqrt_beta) * (1 + x_bar * sqrt_beta)
        marginal = _option_a_marginal(x=x_bar, liquidity_scale=lambda_bar)
    else:
        rho = parameters["rho"]
        lambda_1 = parameters["lambda_1"]
        lambda_3 = parameters["lambda_3"]
        one_minus_x = 1 - x_bar
        lambda_bar = (1 - beta) / (rho * x_bar * one_minus_x**lambda_1)
        phi = (1 - beta) * one_minus_x ** (lambda_3 - lambda_1) / (rho * x_bar)
        psi_bar = (1 - beta) * (
            x_bar + one_minus_x ** (lambda_3 - lambda_1) / (rho * x_bar)
        )
        marginal = -rho * lambda_bar * x_bar * one_minus_x**lambda_1
    gross_return = 1 / beta
    deposit_return_bar = gross_return * (1 - psi_bar)
    tolerance_absolute = parameters["absolute_residual_tolerance"]
    tolerance_scaled = parameters["scaled_residual_tolerance"]
    marginal_residual = report_residual(
        lhs=-marginal,
        rhs=1 - beta,
        absolute_tolerance=tolerance_absolute,
        scaled_tolerance=tolerance_scaled,
        equation="(FI-0) -phi_x(x_bar, lambda_bar)=1-beta",
    )
    wedge_residual = report_residual(
        lhs=psi_bar,
        rhs=phi - x_bar * marginal,
        absolute_tolerance=tolerance_absolute,
        scaled_tolerance=tolerance_scaled,
        equation="(FI-0) psi_bar=phi(x_bar, lambda_bar)-x_bar phi_x(x_bar, lambda_bar)",
    )
    stop_unless(
        check=marginal_residual["passed"] and wedge_residual["passed"] and 0 < psi_bar < 1,
        name="both residuals pass and 0<psi_bar<1",
    )
    if family == OPTION_B:
        lambda_1 = parameters["lambda_1"]
        stop_unless(
            check=1 / (1 + lambda_1) < x_bar < 1 and 0 < lambda_bar < 1,
            name="1/(1+lambda_1)<x_bar<1 and 0<lambda_bar<1",
        )
        peak = (
            parameters["rho"]
            * lambda_bar
            * lambda_1**lambda_1
            / (1 + lambda_1) ** (1 + lambda_1)
        )
        stop_unless(
            check=peak <= 1,
            name="rho*lambda_bar*lambda_1^lambda_1/(1+lambda_1)^(1+lambda_1)<=1",
        )
    spending = parameters["iota"] * parameters["y_NT"]
    discount = 1 / parameters["R_dollar"]
    stop_unless(check=parameters["R_dollar"] > 1, name="R$>1")
    return lambda_bar, psi_bar, deposit_return_bar, spending, discount


def tails(*, paths, continuation, parameters, discount):
    horizon = paths["horizon"]
    beta = parameters["beta"]
    gamma = parameters["gamma"]
    rho_y = continuation["rho_y"]
    y_bar = continuation["y_T_bar"]
    rho_n = continuation["rho_n"]
    endowment_sum = 0.0
    for date, endowment in enumerate(paths["y_T"]):
        endowment_sum += discount**date * (endowment + gamma)
    last_endowment = paths["y_T"][horizon]
    endowment_sum += discount**horizon * (
        discount * (y_bar + gamma) / (1 - discount)
        + discount * rho_y * (last_endowment - y_bar) / (1 - discount * rho_y)
    )
    noise_sum = 0.0
    for date, noise in enumerate(paths["n"]):
        noise_sum += beta**date * noise
    noise_sum += (
        beta ** (horizon + 1) * rho_n * paths["n"][horizon] / (1 - beta * rho_n)
    )
    return endowment_sum, noise_sum


def consumption_path(
    *,
    initial_values,
    endowment_sum,
    noise_sum,
    parameters,
    psi_bar,
    spending,
    horizon,
):
    wealth = parameters["R_dollar"] * initial_values["B_dollar_minus_1"] + endowment_sum
    inherited_foreign = initial_values["d_foreign_minus_1"] + initial_values["n_minus_1"]
    omega = (
        1 / (1 - parameters["beta"])
        + initial_values["R_deposit_minus_1"] * inherited_foreign / spending
        - (psi_bar / spending) * noise_sum
    )
    stop_unless(check=wealth > 0 and omega > 0, name="W>0 and Omega>0")
    c_0 = wealth / omega
    growth = parameters["beta"] * parameters["R_dollar"]
    consumption = [c_0 * growth**date for date in range(horizon + 1)]
    return wealth, omega, consumption


def price_and_deposit_paths(*, consumption, paths, parameters, psi_bar, spending):
    prices_and_deposits = {"S": [], "d_f": [], "d_h": [], "D": [], "M": []}
    for date, c_t in enumerate(consumption):
        exchange_rate = spending / c_t
        foreign_deposits = parameters["gamma"] * spending / (psi_bar * c_t)
        household_deposits = paths["mu"][date] / psi_bar
        aggregate_deposits = household_deposits + foreign_deposits + paths["n"][date]
        stop_unless(check=aggregate_deposits > 0, name="D_t>0", date=date)
        prices_and_deposits["S"].append(exchange_rate)
        prices_and_deposits["d_f"].append(foreign_deposits)
        prices_and_deposits["d_h"].append(household_deposits)
        prices_and_deposits["D"].append(aggregate_deposits)
        prices_and_deposits["M"].append(parameters["x_bar"] * aggregate_deposits)
    return prices_and_deposits


def reserve_paths(
    *,
    initial_values,
    paths,
    consumption,
    prices_and_deposits,
    parameters,
    deposit_return_bar,
    spending,
):
    foreign_position_previous = (
        initial_values["d_foreign_minus_1"] + initial_values["n_minus_1"]
    )
    dollar_reserves_previous = initial_values["B_dollar_minus_1"]
    narrow_money_previous = initial_values["M_minus_1"]
    reserves = {"B_dollar": [], "A": [], "delta_B_dollar": [], "delta_M": []}
    for date, c_t in enumerate(consumption):
        foreign_position = prices_and_deposits["d_f"][date] + paths["n"][date]
        previous_return = _previous_deposit_return(
            date=date,
            deposit_return_bar=deposit_return_bar,
            inherited_deposit_return=initial_values["R_deposit_minus_1"],
        )
        dollar_reserves = (
            parameters["R_dollar"] * dollar_reserves_previous
            + paths["y_T"][date]
            - c_t
            + (c_t / spending) * (foreign_position - previous_return * foreign_position_previous)
        )
        net_assets = dollar_reserves - foreign_position / prices_and_deposits["S"][date]
        reserves["B_dollar"].append(dollar_reserves)
        reserves["A"].append(net_assets)
        reserves["delta_B_dollar"].append(dollar_reserves - dollar_reserves_previous)
        reserves["delta_M"].append(prices_and_deposits["M"][date] - narrow_money_previous)
        foreign_position_previous = foreign_position
        dollar_reserves_previous = dollar_reserves
        narrow_money_previous = prices_and_deposits["M"][date]
    return reserves


def checks(
    *,
    initial_values,
    paths,
    consumption,
    prices_and_deposits,
    reserves,
    parameters,
    deposit_return_bar,
    spending,
    discount,
    wealth,
    continuation,
):
    horizon = paths["horizon"]
    weights = _weights(
        initial_values=initial_values,
        paths=paths,
        deposit_return_bar=deposit_return_bar,
        spending=spending,
    )
    next_exchange_rate = spending / (
        consumption[0] * (parameters["beta"] * parameters["R_dollar"]) ** (horizon + 1)
    )
    residuals = []
    positivity_failures = []
    for date in range(horizon + 1):
        exchange_rate_ahead = (
            prices_and_deposits["S"][date + 1] if date < horizon else next_exchange_rate
        )
        residuals.append(
            report_residual(
                lhs=1 / prices_and_deposits["S"][date]
                - deposit_return_bar / (parameters["R_dollar"] * exchange_rate_ahead),
                rhs=parameters["gamma"] / prices_and_deposits["d_f"][date],
                absolute_tolerance=parameters["absolute_residual_tolerance"],
                scaled_tolerance=parameters["scaled_residual_tolerance"],
                equation="(M-5) in the form (FI-2)",
                date=date,
            )
        )
        residuals.append(
            _source_7_residual(
                date=date,
                initial_values=initial_values,
                paths=paths,
                prices_and_deposits=prices_and_deposits,
                reserves=reserves,
                parameters=parameters,
                deposit_return_bar=deposit_return_bar,
            )
        )
        if date >= 1:
            residuals.append(
                _asset_identity_residual(
                    date=date,
                    paths=paths,
                    consumption=consumption,
                    prices_and_deposits=prices_and_deposits,
                    reserves=reserves,
                    parameters=parameters,
                    deposit_return_bar=deposit_return_bar,
                )
            )
        residuals.append(
            _present_value_residual(
                end_date=date,
                discount=discount,
                weights=weights,
                consumption=consumption,
                paths=paths,
                reserves=reserves,
                prices_and_deposits=prices_and_deposits,
                parameters=parameters,
                initial_values=initial_values,
            )
        )
        for symbol, value in (
            ("c_t", consumption[date]),
            ("S_t", prices_and_deposits["S"][date]),
            ("d_h_t", prices_and_deposits["d_h"][date]),
            ("d_f_t", prices_and_deposits["d_f"][date]),
            ("D_t", prices_and_deposits["D"][date]),
            ("M_t", prices_and_deposits["M"][date]),
        ):
            if not value > 0:
                positivity_failures.append(f"{symbol} at date {date}")
    weight_sum = _discounted_weight_sum(
        weights=weights,
        parameters=parameters,
        deposit_return_bar=deposit_return_bar,
        spending=spending,
        continuation=continuation,
        paths=paths,
    )
    budget_residual = report_residual(
        lhs=wealth,
        rhs=consumption[0] * weight_sum,
        absolute_tolerance=parameters["absolute_residual_tolerance"],
        scaled_tolerance=parameters["scaled_residual_tolerance"],
        equation="the budget (FI-8), W=c_0 times the sum of weights",
    )
    residuals.append(budget_residual)
    failed = [item["equation"] + _date_suffix(date=item["date"]) for item in residuals if not item["passed"]]
    failed.extend(positivity_failures)
    stop_unless(
        check=not failed,
        name="every residual passes and positivity holds at every date: " + "; ".join(failed),
    )
    return budget_residual, residuals


def save(
    *,
    paths,
    consumption,
    prices_and_deposits,
    reserves,
    parameters,
    continuation,
    lambda_bar,
    psi_bar,
    deposit_return_bar,
    wealth,
    omega,
    budget_residual,
    residuals,
    loaded_config,
    config_paths,
    output_directory,
):
    output_directory = Path(output_directory)
    output_directory.mkdir(parents=True, exist_ok=True)
    rows = []
    for date, c_t in enumerate(consumption):
        rows.append(
            {
                "t": date,
                "c_T": c_t,
                "S": prices_and_deposits["S"][date],
                "E": 1.0,
                "x": parameters["x_bar"],
                "lambda": lambda_bar,
                "psi": psi_bar,
                "R_d": deposit_return_bar,
                "d_h": prices_and_deposits["d_h"][date],
                "d_f": prices_and_deposits["d_f"][date],
                "n": paths["n"][date],
                "D": prices_and_deposits["D"][date],
                "M": prices_and_deposits["M"][date],
                "B_dollar": reserves["B_dollar"][date],
                "A": reserves["A"][date],
                "delta_B_dollar": reserves["delta_B_dollar"][date],
                "delta_M": reserves["delta_M"][date],
            }
        )
    write_table(path=output_directory / "paths.csv", columns=PATH_COLUMNS, rows=rows)
    run_record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "cost_option": parameters["family"],
        "config_hashes": {
            name: file_hash(path=path) for name, path in config_paths.items()
        },
        "config": loaded_config,
        "horizon": paths["horizon"],
        "continuation": continuation,
        "W": wealth,
        "Omega": omega,
        "budget_residual": budget_residual,
        "residuals": residuals,
    }
    write_record(path=output_directory / "run_record.json", record=run_record)
    return {"paths": rows, "run_record": run_record}


def write_table(*, path, columns, rows):
    with Path(path).open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        for row in rows:
            writer.writerow({key: csv_value(value=value) for key, value in row.items()})


def write_record(*, path, record):
    with Path(path).open("w", encoding="utf-8") as handle:
        json.dump(record, handle, indent=2)
        handle.write("\n")


def _missing_required(*, parameters, initial_values, exogenous):
    missing = []
    for key in ("beta", "iota", "y_NT", "gamma", "R_dollar", "x_bar"):
        if parameters.get(key) is None:
            missing.append(key)
    phi = parameters.get("phi") or {}
    family = phi.get("family")
    if family is None:
        missing.append("phi.family")
    solver = parameters.get("solver") or {}
    for key in ("absolute_residual_tolerance", "scaled_residual_tolerance"):
        if solver.get(key) is None:
            missing.append("solver." + key)
    if family == OPTION_B:
        for key in ("lambda_1", "lambda_3", "rho"):
            if phi.get(key) is None:
                missing.append("phi." + key)
    for key in (
        "B_dollar_minus_1",
        "d_foreign_minus_1",
        "n_minus_1",
        "R_deposit_minus_1",
        "M_minus_1",
    ):
        if initial_values.get(key) is None:
            missing.append(key)
    observations = exogenous.get("observations")
    if not observations:
        missing.append("observations")
    else:
        for index, entry in enumerate(observations):
            for key in ("t", "y_T", "n", "mu"):
                if entry.get(key) is None:
                    missing.append(f"observations[{index}].{key}")
    continuation = exogenous.get("continuation") or {}
    for key in ("rho_y", "y_T_bar", "rho_n", "rho_mu", "mu_bar"):
        if continuation.get(key) is None:
            missing.append("continuation." + key)
    return missing


def _stop_unless_numbers(*, parameters, initial_values, exogenous, family):
    named_values = {
        "beta": parameters.get("beta"),
        "iota": parameters.get("iota"),
        "y_NT": parameters.get("y_NT"),
        "gamma": parameters.get("gamma"),
        "R_dollar": parameters.get("R_dollar"),
        "x_bar": parameters.get("x_bar"),
        "solver.absolute_residual_tolerance": (parameters.get("solver") or {}).get(
            "absolute_residual_tolerance"
        ),
        "solver.scaled_residual_tolerance": (parameters.get("solver") or {}).get(
            "scaled_residual_tolerance"
        ),
        "B_dollar_minus_1": initial_values.get("B_dollar_minus_1"),
        "d_foreign_minus_1": initial_values.get("d_foreign_minus_1"),
        "n_minus_1": initial_values.get("n_minus_1"),
        "R_deposit_minus_1": initial_values.get("R_deposit_minus_1"),
        "M_minus_1": initial_values.get("M_minus_1"),
    }
    if family == OPTION_B:
        phi = parameters.get("phi") or {}
        for key in ("lambda_1", "lambda_3", "rho"):
            named_values["phi." + key] = phi.get(key)
    continuation = exogenous.get("continuation") or {}
    for key in ("rho_y", "y_T_bar", "rho_n", "rho_mu", "mu_bar"):
        named_values["continuation." + key] = continuation.get(key)
    for index, entry in enumerate(exogenous.get("observations") or []):
        for key in ("t", "y_T", "n", "mu"):
            named_values[f"observations[{index}].{key}"] = entry.get(key)
    bad = [name for name, value in named_values.items() if not is_number(value=value)]
    stop_unless(check=not bad, name="required values are numbers: " + ", ".join(bad))


def is_number(*, value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _option_a_marginal(*, x, liquidity_scale):
    ratio = (1 - liquidity_scale) / (1 - liquidity_scale * x)
    return -(1 - ratio**2)


def _previous_deposit_return(*, date, deposit_return_bar, inherited_deposit_return):
    if date == 0:
        return inherited_deposit_return
    return deposit_return_bar


def _weights(*, initial_values, paths, deposit_return_bar, spending):
    inherited_foreign = initial_values["d_foreign_minus_1"] + initial_values["n_minus_1"]
    weights = [
        1 + (initial_values["R_deposit_minus_1"] * inherited_foreign - paths["n"][0]) / spending
    ]
    for date in range(1, paths["horizon"] + 1):
        weights.append(
            1 + (deposit_return_bar * paths["n"][date - 1] - paths["n"][date]) / spending
        )
    return weights


def _source_7_residual(
    *,
    date,
    initial_values,
    paths,
    prices_and_deposits,
    reserves,
    parameters,
    deposit_return_bar,
):
    if date == 0:
        previous_foreign = initial_values["d_foreign_minus_1"] + initial_values["n_minus_1"]
        previous_reserves = initial_values["B_dollar_minus_1"]
    else:
        previous_foreign = prices_and_deposits["d_f"][date - 1] + paths["n"][date - 1]
        previous_reserves = reserves["B_dollar"][date - 1]
    previous_return = _previous_deposit_return(
        date=date,
        deposit_return_bar=deposit_return_bar,
        inherited_deposit_return=initial_values["R_deposit_minus_1"],
    )
    foreign_position = prices_and_deposits["d_f"][date] + paths["n"][date]
    exchange_rate = prices_and_deposits["S"][date]
    lhs = exchange_rate * paths["y_T"][date] - parameters["iota"] * parameters["y_NT"]
    rhs = exchange_rate * (
        reserves["B_dollar"][date] - parameters["R_dollar"] * previous_reserves
    ) - (foreign_position - previous_return * previous_foreign)
    return report_residual(
        lhs=lhs,
        rhs=rhs,
        absolute_tolerance=parameters["absolute_residual_tolerance"],
        scaled_tolerance=parameters["scaled_residual_tolerance"],
        equation="source (7), which is (M-13) with E_t=1",
        date=date,
    )


def _asset_identity_residual(
    *,
    date,
    paths,
    consumption,
    prices_and_deposits,
    reserves,
    parameters,
    deposit_return_bar,
):
    previous_foreign = prices_and_deposits["d_f"][date - 1] + paths["n"][date - 1]
    rhs = (
        parameters["R_dollar"] * reserves["A"][date - 1]
        + paths["y_T"][date]
        - consumption[date]
        + previous_foreign
        * (
            parameters["R_dollar"] / prices_and_deposits["S"][date - 1]
            - deposit_return_bar / prices_and_deposits["S"][date]
        )
    )
    return report_residual(
        lhs=reserves["A"][date],
        rhs=rhs,
        absolute_tolerance=parameters["absolute_residual_tolerance"],
        scaled_tolerance=parameters["scaled_residual_tolerance"],
        equation="the asset identity (FI-5)",
        date=date,
    )


def _present_value_residual(
    *,
    end_date,
    discount,
    weights,
    consumption,
    paths,
    reserves,
    prices_and_deposits,
    parameters,
    initial_values,
):
    cn_price = 1 / prices_and_deposits["S"][end_date]
    lhs = discount**end_date * (
        reserves["A"][end_date] + cn_price * paths["n"][end_date] + parameters["gamma"]
    )
    rhs = parameters["R_dollar"] * initial_values["B_dollar_minus_1"]
    for date in range(end_date + 1):
        rhs += discount**date * (
            paths["y_T"][date] + parameters["gamma"] - weights[date] * consumption[date]
        )
    return report_residual(
        lhs=lhs,
        rhs=rhs,
        absolute_tolerance=parameters["absolute_residual_tolerance"],
        scaled_tolerance=parameters["scaled_residual_tolerance"],
        equation="the present value check (FI-7)",
        date=end_date,
    )


def _discounted_weight_sum(
    *,
    weights,
    parameters,
    deposit_return_bar,
    spending,
    continuation,
    paths,
):
    beta = parameters["beta"]
    horizon = paths["horizon"]
    finite_sum = 0.0
    for date, weight in enumerate(weights):
        finite_sum += beta**date * weight
    rho_n = continuation["rho_n"]
    tail = beta ** (horizon + 1) * (
        1 / (1 - beta)
        + (deposit_return_bar - rho_n)
        * paths["n"][horizon]
        / (spending * (1 - beta * rho_n))
    )
    return finite_sum + tail


def _date_suffix(*, date):
    if date is None:
        return ""
    return f" at date {date}"


def csv_value(*, value):
    if isinstance(value, float):
        return repr(value)
    return value


def file_hash(*, path):
    digest = hashlib.sha256()
    digest.update(Path(path).read_bytes())
    return digest.hexdigest()


def read_yaml(*, path):
    with Path(path).open(encoding="utf-8") as handle:
        loaded = yaml.safe_load(handle)
    if not isinstance(loaded, dict):
        stop_unless(check=False, name=f"{Path(path).name} is a mapping")
    return loaded
