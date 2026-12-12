from pathlib import Path

from full_information_equilibrium import shock_responses


def main():
    code_root = Path(__file__).resolve().parents[2]
    shock_responses(
        parameters_path=code_root / "config" / "parameters.yaml",
        initial_conditions_path=code_root / "config" / "initial-conditions.yaml",
        exogenous_path_path=code_root / "config" / "exogenous-path.yaml",
        steady_state_path=code_root / "config" / "steady-state.yaml",
        shock_responses_path=code_root / "config" / "shock-responses.yaml",
        output_directory=code_root / "output" / "shock_responses",
    )


if __name__ == "__main__":
    main()
