from pathlib import Path

from pillar_construction import replicate_pillar_construction


def main():
    code_root = Path(__file__).resolve().parents[2]
    replicate_pillar_construction(
        config_path=code_root / "config" / "pillar-construction.yaml",
        base_directory=code_root,
    )


if __name__ == "__main__":
    main()
