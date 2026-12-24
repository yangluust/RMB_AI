from pathlib import Path

from cnh_cny_cpr_spread import run_cnh_cny_spread_analysis


def main():
    code_root = Path(__file__).resolve().parents[2]
    run_cnh_cny_spread_analysis(
        config_path=code_root / "config" / "cnh-cny-cpr-spread.yaml",
        base_directory=code_root,
    )


if __name__ == "__main__":
    main()
