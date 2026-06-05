"""Convert CoSim Excel workbook to CSV for the dashboard."""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd


def _clean_column_name(name: object) -> str:
    text = str(name).replace("\n", " ").replace("\r", " ")
    return " ".join(text.split()).strip()


def convert_excel_to_csv(
    excel_path: Path,
    output_path: Path,
    sheet_name: str | int = 0,
) -> None:
    df = pd.read_excel(excel_path, sheet_name=sheet_name, engine="openpyxl")
    df = df.rename(columns={c: _clean_column_name(c) for c in df.columns})
    output_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_path, index=False)
    print(f"Wrote {len(df)} rows x {len(df.columns)} cols to {output_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Convert CoSim Excel to CSV")
    parser.add_argument(
        "excel_path",
        type=Path,
        help="Path to Databricks_Input_* Excel file",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=Path(__file__).resolve().parent.parent / "data" / "release_tracking.csv",
    )
    parser.add_argument(
        "-s",
        "--sheet",
        default=0,
        help="Sheet name or index (default: 0)",
    )
    args = parser.parse_args()
    sheet = int(args.sheet) if str(args.sheet).isdigit() else args.sheet
    convert_excel_to_csv(args.excel_path, args.output, sheet)


if __name__ == "__main__":
    main()
