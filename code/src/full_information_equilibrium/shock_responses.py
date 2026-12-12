from datetime import datetime, timezone
from pathlib import Path

from full_information_equilibrium.equilibrium import (
    compute_equilibrium,
    file_hash,
    is_number,
    read_yaml,
    report_residual,
    stop_unless,
    validate,
    write_record,
    write_table,
)
from full_information_equilibrium.steady_state import (
    compute_steady_state,
    steady_state_target,
)

SHOCKS = ("y_T", "n", "mu")
PERSISTENCE_KEYS = {"y_T": "rho_y", "n": "rho_n", "mu": "rho_mu"}
RESPONSE_VARIABLES = (
    "c_T",
    "S",
    "d_h",
    "d_f",
    "D",
    "M",
    "B_dollar",
    "A",
    "delta_B_dollar",
    "delta_M",
)
RESPONSE_COLUMNS = ("shock", "persistence", "innovation", "t", *SHOCKS, *RESPONSE_VARIABLES)


def shock_responses(
    *,
    parameters_path,
    initial_conditions_path,
    exogenous_path_path,
    steady_state_path,
    shock_responses_path,
    output_directory,
):
    parameters, _initial_values, _paths, continuation, loaded_config = validate(
        parameters_path=parameters_path,
        initial_conditions_path=initial_conditions_path,
        exogenous_path_path=exogenous_path_path,
    )
    exchange_rate, loaded_target = steady_state_target(steady_state_path=steady_state_path)
    loaded_config["steady_state"] = loaded_target
    steady_state_row = compute_steady_state(
        exchange_rate=exchange_rate,
        reserve_ratio=parameters["x_bar"],
        endowment=continuation["y_T_bar"],
        liquidity_coefficient=continuation["mu_bar"],
        parameters=parameters,
    )["steady_state"]
    settings, loaded_settings = shock_settings(shock_responses_path=shock_responses_path)
    loaded_config["shock_responses"] = loaded_settings
    cases = compute_shock_responses(
        settings=settings,
        steady_state_row=steady_state_row,
        continuation=continuation,
        parameters=parameters,
    )
    return save_shock_responses(
        cases=cases,
        steady_state_row=steady_state_row,
        parameters=parameters,
        loaded_config=loaded_config,
        config_paths={
            "parameters.yaml": parameters_path,
            "initial-conditions.yaml": initial_conditions_path,
            "exogenous-path.yaml": exogenous_path_path,
            "steady-state.yaml": steady_state_path,
            "shock-responses.yaml": shock_responses_path,
        },
        output_directory=output_directory,
    )


def shock_settings(*, shock_responses_path):
    loaded = read_yaml(path=shock_responses_path)
    horizon = loaded.get("horizon")
    persistence = loaded.get("persistence")
    relative_innovation = loaded.get("relative_innovation")
    missing = []
    if horizon is None:
        missing.append("horizon")
    if persistence is None:
        missing.append("persistence")
    if relative_innovation is None:
        missing.append("relative_innovation")
    stop_unless(check=not missing, name="no required value is null: " + ", ".join(missing))
    stop_unless(
        check=isinstance(persistence, list) and len(persistence) > 0,
        name="persistence is a nonempty list",
    )
    stop_unless(
        check=isinstance(relative_innovation, dict),
        name="relative_innovation is a mapping",
    )
    missing = [
        "relative_innovation." + shock
        for shock in SHOCKS
        if relative_innovation.get(shock) is None
    ]
    stop_unless(check=not missing, name="no required value is null: " + ", ".join(missing))
    named_values = {"horizon": horizon}
    for index, value in enumerate(persistence):
        named_values[f"persistence[{index}]"] = value
    for shock in SHOCKS:
        named_values["relative_innovation." + shock] = relative_innovation[shock]
    bad = [name for name, value in named_values.items() if not is_number(value=value)]
    stop_unless(check=not bad, name="required values are numbers: " + ", ".join(bad))
    stop_unless(
        check=isinstance(horizon, int) and horizon >= 0,
        name="the horizon J is a nonnegative integer",
    )
    stop_unless(
        check=all(0 <= value < 1 for value in persistence),
        name="0<=persistence<1 at every listed value",
    )
    settings = {
        "horizon": horizon,
        "persistence": persistence,
        "relative_innovation": {shock: relative_innovation[shock] for shock in SHOCKS},
    }
    return settings, loaded


def compute_shock_responses(*, settings, steady_state_row, continuation, parameters):
    stationary = report_residual(
        lhs=parameters["beta"] * parameters["R_dollar"],
        rhs=1.0,
        absolute_tolerance=parameters["absolute_residual_tolerance"],
        scaled_tolerance=parameters["scaled_residual_tolerance"],
        equation="beta R$=1",
    )
    stop_unless(check=stationary["passed"], name="beta R$=1")
    innovation_bases = {
        "y_T": continuation["y_T_bar"],
        "n": steady_state_row["D"],
        "mu": continuation["mu_bar"],
    }
    cases = []
    for shock in SHOCKS:
        for persistence in settings["persistence"]:
            cases.append(
                shock_response(
                    shock=shock,
                    innovation=settings["relative_innovation"][shock] * innovation_bases[shock],
                    persistence=persistence,
                    horizon=settings["horizon"],
                    steady_state_row=steady_state_row,
                    continuation=continuation,
                    parameters=parameters,
                )
            )
    failed = [
        item["equation"] + f" at date {item['date']}"
        for case in cases
        for item in case["residuals"]
        if not item["passed"]
    ]
    stop_unless(
        check=not failed,
        name="every closed form of Section 2.7 matches the computed response: " + "; ".join(failed),
    )
    return cases


def shock_response(
    *,
    shock,
    innovation,
    persistence,
    horizon,
    steady_state_row,
    continuation,
    parameters,
):
    innovations = {name: innovation if name == shock else 0.0 for name in SHOCKS}
    shocked_continuation = dict(continuation)
    shocked_continuation[PERSISTENCE_KEYS[shock]] = persistence
    paths = shocked_paths(
        innovations=innovations,
        continuation=shocked_continuation,
        horizon=horizon,
    )
    computed = compute_equilibrium(
        parameters=parameters,
        initial_values=steady_state_positions(steady_state_row=steady_state_row),
        paths=paths,
        continuation=shocked_continuation,
    )
    response = computed_response(
        computed=computed,
        paths=paths,
        steady_state_row=steady_state_row,
        continuation=shocked_continuation,
    )
    closed_form = closed_form_response(
        innovations=innovations,
        continuation=shocked_continuation,
        horizon=horizon,
        steady_state_row=steady_state_row,
        parameters=parameters,
        spending=computed["spending"],
    )
    residuals = response_residuals(
        response=response,
        closed_form=closed_form["response"],
        shock=shock,
        persistence=persistence,
        parameters=parameters,
    )
    return {
        "shock": shock,
        "persistence": persistence,
        "innovation": innovation,
        "horizon": horizon,
        "response": response,
        "theta_0": closed_form["theta_0"],
        "W": computed["wealth"],
        "Omega": computed["omega"],
        "budget_residual": computed["budget_residual"],
        "residuals": residuals,
    }


def shocked_paths(*, innovations, continuation, horizon):
    dates = range(horizon + 1)
    paths = {
        "y_T": [
            continuation["y_T_bar"] + continuation["rho_y"] ** date * innovations["y_T"]
            for date in dates
        ],
        "n": [continuation["rho_n"] ** date * innovations["n"] for date in dates],
        "mu": [
            continuation["mu_bar"] + continuation["rho_mu"] ** date * innovations["mu"]
            for date in dates
        ],
        "horizon": horizon,
    }
    stop_unless(
        check=paths["y_T"][0] > 0 and paths["mu"][0] > 0,
        name="y_{T,0}>0 and mu_0>0 after the innovation",
    )
    return paths


def steady_state_positions(*, steady_state_row):
    return {
        "B_dollar_minus_1": steady_state_row["B_dollar"],
        "d_foreign_minus_1": steady_state_row["d_f"],
        "n_minus_1": 0.0,
        "R_deposit_minus_1": steady_state_row["R_d"],
        "M_minus_1": steady_state_row["M"],
    }


def computed_response(*, computed, paths, steady_state_row, continuation):
    prices_and_deposits = computed["prices_and_deposits"]
    reserves = computed["reserves"]
    response = {
        "y_T": [value - continuation["y_T_bar"] for value in paths["y_T"]],
        "n": list(paths["n"]),
        "mu": [value - continuation["mu_bar"] for value in paths["mu"]],
        "c_T": [value - steady_state_row["c_T"] for value in computed["consumption"]],
        "B_dollar": [value - steady_state_row["B_dollar"] for value in reserves["B_dollar"]],
        "A": [value - steady_state_row["A"] for value in reserves["A"]],
        "delta_B_dollar": list(reserves["delta_B_dollar"]),
        "delta_M": list(reserves["delta_M"]),
    }
    for variable in ("S", "d_h", "d_f", "D", "M"):
        response[variable] = [
            value - steady_state_row[variable] for value in prices_and_deposits[variable]
        ]
    return response


def closed_form_response(
    *,
    innovations,
    continuation,
    horizon,
    steady_state_row,
    parameters,
    spending,
):
    dollar_return = parameters["R_dollar"]
    psi_bar = steady_state_row["psi"]
    rho_y = continuation["rho_y"]
    rho_n = continuation["rho_n"]
    rho_mu = continuation["rho_mu"]
    theta_0 = steady_state_row["R_d"] * steady_state_row["d_f"] / spending
    omega_bar = dollar_return / (dollar_return - 1) + theta_0
    consumption = (
        steady_state_row["c_T"] * omega_bar
        + dollar_return * innovations["y_T"] / (dollar_return - rho_y)
    ) / (
        omega_bar
        - dollar_return * psi_bar * innovations["n"] / (spending * (dollar_return - rho_n))
    )
    exchange_rate = spending / consumption
    consumption_response = consumption - steady_state_row["c_T"]
    foreign_deposit_response = -steady_state_row["d_f"] * consumption_response / consumption
    response = {variable: [] for variable in RESPONSE_VARIABLES}
    dollar_reserves_previous = 0.0
    narrow_money_previous = 0.0
    for date in range(horizon + 1):
        noise = rho_n**date * innovations["n"]
        household_deposits = rho_mu**date * innovations["mu"] / psi_bar
        aggregate_deposits = household_deposits + foreign_deposit_response + noise
        narrow_money = steady_state_row["x"] * aggregate_deposits
        net_assets = (
            consumption_response / (dollar_return - 1)
            - rho_y ** (date + 1) * innovations["y_T"] / (dollar_return - rho_y)
            - dollar_return * psi_bar * noise / ((dollar_return - rho_n) * exchange_rate)
        )
        dollar_reserves = net_assets + noise / exchange_rate
        response["c_T"].append(consumption_response)
        response["S"].append(exchange_rate - steady_state_row["S"])
        response["d_h"].append(household_deposits)
        response["d_f"].append(foreign_deposit_response)
        response["D"].append(aggregate_deposits)
        response["M"].append(narrow_money)
        response["B_dollar"].append(dollar_reserves)
        response["A"].append(net_assets)
        response["delta_B_dollar"].append(dollar_reserves - dollar_reserves_previous)
        response["delta_M"].append(narrow_money - narrow_money_previous)
        dollar_reserves_previous = dollar_reserves
        narrow_money_previous = narrow_money
    return {"theta_0": theta_0, "response": response}


def response_residuals(*, response, closed_form, shock, persistence, parameters):
    residuals = []
    for variable in RESPONSE_VARIABLES:
        pairs = zip(response[variable], closed_form[variable], strict=True)
        for date, (computed_value, closed_form_value) in enumerate(pairs):
            residuals.append(
                report_residual(
                    lhs=computed_value,
                    rhs=closed_form_value,
                    absolute_tolerance=parameters["absolute_residual_tolerance"],
                    scaled_tolerance=parameters["scaled_residual_tolerance"],
                    equation=(
                        f"closed form of Section 2.7 for {variable}, "
                        f"{shock} shock at persistence {persistence}"
                    ),
                    date=date,
                )
            )
    return residuals


def save_shock_responses(
    *,
    cases,
    steady_state_row,
    parameters,
    loaded_config,
    config_paths,
    output_directory,
):
    output_directory = Path(output_directory)
    output_directory.mkdir(parents=True, exist_ok=True)
    rows = []
    for case in cases:
        for date in range(case["horizon"] + 1):
            row = {
                "shock": case["shock"],
                "persistence": case["persistence"],
                "innovation": case["innovation"],
                "t": date,
            }
            for variable in (*SHOCKS, *RESPONSE_VARIABLES):
                row[variable] = case["response"][variable][date]
            rows.append(row)
    write_table(path=output_directory / "responses.csv", columns=RESPONSE_COLUMNS, rows=rows)
    run_record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "cost_option": parameters["family"],
        "config_hashes": {
            name: file_hash(path=path) for name, path in config_paths.items()
        },
        "config": loaded_config,
        "steady_state": steady_state_row,
        "cases": [
            {
                key: case[key]
                for key in (
                    "shock",
                    "persistence",
                    "innovation",
                    "horizon",
                    "theta_0",
                    "W",
                    "Omega",
                    "budget_residual",
                    "residuals",
                )
            }
            for case in cases
        ],
    }
    write_record(path=output_directory / "run_record.json", record=run_record)
    return {"responses": rows, "cases": cases, "run_record": run_record}
