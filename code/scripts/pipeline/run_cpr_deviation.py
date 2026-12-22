from pathlib import Path

from cpr_deviation import replicate_cpr_deviation


def main():
    code_root = Path(__file__).resolve().parents[2]
    replicate_cpr_deviation(
        config_path=code_root / "config" / "cpr-deviation.yaml",
        base_directory=code_root,
    )


if __name__ == "__main__":
    main()
