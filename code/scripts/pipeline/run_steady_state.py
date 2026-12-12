from pathlib import Path

from full_information_equilibrium import steady_state_equilibrium


def main():
    code_root = Path(__file__).resolve().parents[2]
    steady_state_equilibrium(
        parameters_path=code_root / "config" / "parameters.yaml",
        initial_conditions_path=code_root / "config" / "initial-conditions.yaml",
        exogenous_path_path=code_root / "config" / "exogenous-path.yaml",
        steady_state_path=code_root / "config" / "steady-state.yaml",
        output_directory=code_root / "output" / "steady_state",
    )


if __name__ == "__main__":
    main()
