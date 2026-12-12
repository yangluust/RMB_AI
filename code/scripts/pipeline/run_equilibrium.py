from pathlib import Path

from full_information_equilibrium import full_information_equilibrium


def main():
    code_root = Path(__file__).resolve().parents[2]
    full_information_equilibrium(
        parameters_path=code_root / "config" / "parameters.yaml",
        initial_conditions_path=code_root / "config" / "initial-conditions.yaml",
        exogenous_path_path=code_root / "config" / "exogenous-path.yaml",
        output_directory=code_root / "output" / "equilibrium",
    )


if __name__ == "__main__":
    main()
