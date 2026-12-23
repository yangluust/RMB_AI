from pathlib import Path

from bloomberg_t173_alignment import replicate_bloomberg_t173_alignment


def main():
    code_root = Path(__file__).resolve().parents[2]
    replicate_bloomberg_t173_alignment(
        config_path=code_root / "config" / "bloomberg-t173-alignment.yaml",
        base_directory=code_root,
    )


if __name__ == "__main__":
    main()
