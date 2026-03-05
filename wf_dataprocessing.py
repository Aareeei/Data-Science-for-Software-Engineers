"""
wf_dataprocessing.py
SERX94 - Exploratory Data Munging and Visualization

This module reads raw data from data_original/, performs light, defensible cleaning,
and writes processed outputs into data_processed/.

Designed to be rerunnable and path-safe (no machine-specific hardcoding).
"""

from __future__ import annotations

import argparse
import json
import hashlib
from pathlib import Path
from typing import Optional, Tuple, Dict, Any, List

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parent
DATA_ORIGINAL_DIR = PROJECT_ROOT / "data_original"
DATA_PROCESSED_DIR = PROJECT_ROOT / "data_processed"


def compute_md5(file_path: Path, chunk_size: int = 1024 * 1024) -> str:
    hasher = hashlib.md5()
    with file_path.open("rb") as f:
        for chunk in iter(lambda: f.read(chunk_size), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def pick_default_input(data_original_dir: Path) -> Path:
    candidates = []
    for ext in (".csv", ".tsv", ".json", ".xlsx"):
        candidates.extend(sorted(data_original_dir.glob(f"*{ext}")))
    if not candidates:
        raise FileNotFoundError(
            f"No input files found in {data_original_dir}. Put at least one CSV/TSV/JSON/XLSX there."
        )
    return candidates[0]


def load_dataframe(file_path: Path) -> pd.DataFrame:
    suffix = file_path.suffix.lower()
    if suffix == ".csv":
        return pd.read_csv(file_path)
    if suffix == ".tsv":
        return pd.read_csv(file_path, sep="\t")
    if suffix == ".json":
        return pd.read_json(file_path)
    if suffix == ".xlsx":
        return pd.read_excel(file_path)
    raise ValueError(f"Unsupported file type: {file_path.name}")


def normalize_column_names(dataframe: pd.DataFrame) -> pd.DataFrame:
    new_columns = []
    for col in dataframe.columns:
        clean = str(col).strip().lower().replace(" ", "_")
        clean = "".join(ch for ch in clean if ch.isalnum() or ch == "_")
        if not clean:
            clean = "col"
        new_columns.append(clean)
    dataframe = dataframe.copy()
    dataframe.columns = new_columns
    return dataframe


def basic_munging(dataframe: pd.DataFrame) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """
    Conservative transformations:
      - normalize column names
      - drop fully empty columns
      - drop duplicate rows
      - impute missing numeric values with median
      - impute missing categorical values with mode (or 'unknown' if all missing)
    """
    report: Dict[str, Any] = {}

    df = normalize_column_names(dataframe)

    original_shape = df.shape
    df = df.dropna(axis=1, how="all")
    report["dropped_all_null_columns"] = int(original_shape[1] - df.shape[1])

    before_dupes = df.shape[0]
    df = df.drop_duplicates()
    report["dropped_duplicate_rows"] = int(before_dupes - df.shape[0])

    numeric_cols = df.select_dtypes(include=["number"]).columns.tolist()
    categorical_cols = [c for c in df.columns if c not in numeric_cols]

    numeric_imputed = 0
    for col in numeric_cols:
        if df[col].isna().any():
            median_val = df[col].median()
            df[col] = df[col].fillna(median_val)
            numeric_imputed += int(df[col].isna().sum() == 0)  # not perfect but fine for quick report
    report["numeric_columns"] = numeric_cols
    report["numeric_imputation_strategy"] = "median"
    report["numeric_cols_touched"] = numeric_imputed

    categorical_imputed = 0
    for col in categorical_cols:
        if df[col].isna().any():
            series = df[col].dropna()
            if series.empty:
                fill_val = "unknown"
            else:
                fill_val = series.mode().iloc[0]
            df[col] = df[col].fillna(fill_val)
            categorical_imputed += 1
    report["categorical_columns"] = categorical_cols
    report["categorical_imputation_strategy"] = "mode_or_unknown"
    report["categorical_cols_touched"] = categorical_imputed

    report["final_shape"] = {"rows": int(df.shape[0]), "cols": int(df.shape[1])}

    return df, report


def write_provenance(input_file: Path, output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    md5_hash = compute_md5(input_file)
    provenance = {
        "input_file": str(input_file.name),
        "md5": md5_hash,
        "bytes": input_file.stat().st_size,
    }
    (output_dir / "provenance.json").write_text(json.dumps(provenance, indent=2))


def main() -> None:
    parser = argparse.ArgumentParser(description="Run data munging and write processed data files.")
    parser.add_argument("--input", type=str, default=None, help="Path to a raw data file in data_original/")
    parser.add_argument(
        "--output_name",
        type=str,
        default="processed.csv",
        help="Output filename inside data_processed/ (default: processed.csv)",
    )
    args = parser.parse_args()

    input_path = Path(args.input).resolve() if args.input else pick_default_input(DATA_ORIGINAL_DIR)
    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    df_raw = load_dataframe(input_path)
    df_processed, munging_report = basic_munging(df_raw)

    DATA_PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    output_path = DATA_PROCESSED_DIR / args.output_name
    df_processed.to_csv(output_path, index=False)

    (DATA_PROCESSED_DIR / "munging_report.json").write_text(json.dumps(munging_report, indent=2))
    write_provenance(input_path, DATA_PROCESSED_DIR)

    print(f"Processed data saved: {output_path}")
    print(f"Munging report saved: {DATA_PROCESSED_DIR / 'munging_report.json'}")
    print(f"Provenance saved: {DATA_PROCESSED_DIR / 'provenance.json'}")


if __name__ == "__main__":
    main()
