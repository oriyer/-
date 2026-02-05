import argparse
from pathlib import Path

from app.merge import merge_zip_to_zip


def main() -> None:
    parser = argparse.ArgumentParser(description="Merge Genspark HTML export into a single presentation")
    parser.add_argument("input_zip", type=Path, help="Path to input ZIP")
    parser.add_argument("output_zip", type=Path, help="Path to output ZIP")
    args = parser.parse_args()

    merge_zip_to_zip(args.input_zip, args.output_zip)
    print(f"Wrote merged ZIP to {args.output_zip}")


if __name__ == "__main__":
    main()
