from pathlib import Path

from second_best_policy import second_best_policy


def main():
    code_root = Path(__file__).resolve().parents[2]
    config = code_root / "config"
    result = second_best_policy(
        parameters_path=config / "parameters.yaml",
        initial_conditions_path=config / "initial-conditions.yaml",
        exogenous_path_path=config / "exogenous-path.yaml",
        steady_state_path=config / "steady-state.yaml",
        second_best_path=config / "second-best.yaml",
        output_directory=code_root / "output" / "second_best",
    )
    record = result["run_record"]
    print("second_best_policy completed; all checks passed.")
    for case_name, riccati in record["riccati"].items():
        print(f"Riccati ({case_name}):", riccati)
    print("Sign scan:", record["sign_scan_summary"])


if __name__ == "__main__":
    main()
