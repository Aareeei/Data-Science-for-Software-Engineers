"""
wf_visualization.py
SERX94 - Exploratory Data Munging and Visualization

Reads processed data from data_processed/, computes:
  - summary statistics for 5 meaningful features (>=3 quantitative, >=1 qualitative)
  - correlation matrix for chosen quantitative features
  - scatter plots for all numeric pairs
  - histograms for categorical features

Outputs:
  data_processed/summary.txt
  data_processed/correlations.txt
  visuals/*.png
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import List, Tuple, Optional

import pandas as pd
import matplotlib.pyplot as plt


PROJECT_ROOT = Path(__file__).resolve().parent
DATA_PROCESSED_DIR = PROJECT_ROOT / "data_processed"
VISUALS_DIR = PROJECT_ROOT / "visuals"


def load_processed_csv(processed_path: Path) -> pd.DataFrame:
    if not processed_path.exists():
        raise FileNotFoundError(
            f"Processed file not found: {processed_path}. Run wf_dataprocessing.py first."
        )
    return pd.read_csv(processed_path)


def auto_select_features(df: pd.DataFrame) -> Tuple[List[str], List[str]]:
    numeric_cols = df.select_dtypes(include=["number"]).columns.tolist()
    categorical_cols = [c for c in df.columns if c not in numeric_cols]

    # Aim: 3 numeric + 2 categorical (or whatever exists)
    chosen_numeric = numeric_cols[:3]
    chosen_categorical = categorical_cols[:2]

    return chosen_numeric, chosen_categorical


def write_summary(df: pd.DataFrame, numeric_features: List[str], categorical_features: List[str], out_path: Path) -> None:
    lines: List[str] = []
    lines.append("Summary Statistics\n")
    lines.append("Quantitative Features (min, max, median)\n")

    for col in numeric_features:
        if col not in df.columns:
            continue
        lines.append(f"- {col}: min={df[col].min()}, max={df[col].max()}, median={df[col].median()}\n")

    lines.append("\nQualitative Features (num_categories, most_frequent, least_frequent)\n")
    for col in categorical_features:
        if col not in df.columns:
            continue
        value_counts = df[col].astype(str).value_counts(dropna=False)
        num_categories = int(value_counts.shape[0])
        most_freq = value_counts[value_counts == value_counts.max()].index.tolist()
        least_freq = value_counts[value_counts == value_counts.min()].index.tolist()
        lines.append(
            f"- {col}: categories={num_categories}, most_frequent={most_freq}, least_frequent={least_freq}\n"
        )

    out_path.write_text("".join(lines))


def write_correlations(df: pd.DataFrame, numeric_features: List[str], out_path: Path) -> None:
    numeric_features = [c for c in numeric_features if c in df.columns]
    corr = df[numeric_features].corr(numeric_only=True)

    # Keep upper triangle (including diagonal) to avoid redundancy
    lines = ["Pairwise Correlations (upper triangle)\n\n"]
    for i, row_name in enumerate(corr.index):
        for j, col_name in enumerate(corr.columns):
            if j < i:
                continue
            lines.append(f"{row_name} vs {col_name}: {corr.iloc[i, j]:.4f}\n")
    out_path.write_text("".join(lines))


def make_scatter_plots(df: pd.DataFrame, numeric_features: List[str], visuals_dir: Path) -> List[str]:
    visuals_dir.mkdir(parents=True, exist_ok=True)
    saved = []

    for i in range(len(numeric_features)):
        for j in range(i + 1, len(numeric_features)):
            x_col, y_col = numeric_features[i], numeric_features[j]
            if x_col not in df.columns or y_col not in df.columns:
                continue

            plt.figure()
            plt.scatter(df[x_col], df[y_col])
            plt.xlabel(x_col)
            plt.ylabel(y_col)
            plt.title(f"{y_col} vs {x_col}")
            filename = f"scatter_{x_col}_vs_{y_col}.png"
            out_path = visuals_dir / filename
            plt.savefig(out_path, dpi=150, bbox_inches="tight")
            plt.close()
            saved.append(filename)

    return saved


def make_histograms(df: pd.DataFrame, categorical_features: List[str], visuals_dir: Path) -> List[str]:
    visuals_dir.mkdir(parents=True, exist_ok=True)
    saved = []

    for col in categorical_features:
        if col not in df.columns:
            continue
        series = df[col].astype(str)
        counts = series.value_counts().head(20)  # top 20 so labels don't explode

        plt.figure()
        plt.bar(counts.index, counts.values)
        plt.xticks(rotation=45, ha="right")
        plt.xlabel(col)
        plt.ylabel("count")
        plt.title(f"Distribution of {col} (top 20 categories)")
        filename = f"hist_{col}.png"
        out_path = visuals_dir / filename
        plt.savefig(out_path, dpi=150, bbox_inches="tight")
        plt.close()
        saved.append(filename)

    return saved


def main() -> None:
    parser = argparse.ArgumentParser(description="Compute summary/correlations and generate visuals.")
    parser.add_argument("--processed", type=str, default=str(DATA_PROCESSED_DIR / "processed.csv"))
    parser.add_argument("--numeric", type=str, default="", help="Comma-separated numeric features (optional).")
    parser.add_argument("--categorical", type=str, default="", help="Comma-separated categorical features (optional).")
    args = parser.parse_args()

    df = load_processed_csv(Path(args.processed))

    if args.numeric.strip():
        numeric_features = [c.strip() for c in args.numeric.split(",") if c.strip()]
    else:
        numeric_features, _ = auto_select_features(df)

    if args.categorical.strip():
        categorical_features = [c.strip() for c in args.categorical.split(",") if c.strip()]
    else:
        _, categorical_features = auto_select_features(df)

    DATA_PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    VISUALS_DIR.mkdir(parents=True, exist_ok=True)

    write_summary(df, numeric_features, categorical_features, DATA_PROCESSED_DIR / "summary.txt")
    write_correlations(df, numeric_features, DATA_PROCESSED_DIR / "correlations.txt")

    scatter_files = make_scatter_plots(df, numeric_features, VISUALS_DIR)
    hist_files = make_histograms(df, categorical_features, VISUALS_DIR)

    print(f"Summary written: {DATA_PROCESSED_DIR / 'summary.txt'}")
    print(f"Correlations written: {DATA_PROCESSED_DIR / 'correlations.txt'}")
    print(f"Saved {len(scatter_files) + len(hist_files)} figure(s) in {VISUALS_DIR}")


if __name__ == "__main__":
    main()
