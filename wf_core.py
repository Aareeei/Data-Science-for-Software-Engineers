"""
wf_core.py
SERX94 - Exploratory Data Munging and Visualization

Orchestrates:
  1) wf_dataprocessing (munging)
  2) wf_visualization (stats + plots)
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

import wf_dataprocessing
import wf_visualization


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the full workflow end-to-end.")
    parser.add_argument(
        "--input",
        type=str,
        default=None,
        help="Raw data file path (defaults to first in data_original/).",
    )
    parser.add_argument(
        "--output_name",
        type=str,
        default="processed.csv",
        help="Processed CSV name in data_processed/.",
    )
    args = parser.parse_args()

    # Step 1: data munging
    input_path = Path(args.input).resolve() if args.input else None
    if input_path:
        df_raw = wf_dataprocessing.load_dataframe(input_path)
        df_processed, munging_report = wf_dataprocessing.basic_munging(df_raw)

        wf_dataprocessing.DATA_PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
        out_csv = wf_dataprocessing.DATA_PROCESSED_DIR / args.output_name
        df_processed.to_csv(out_csv, index=False)

        (wf_dataprocessing.DATA_PROCESSED_DIR / "munging_report.json").write_text(
            json.dumps(munging_report, indent=2)
        )
        wf_dataprocessing.write_provenance(input_path, wf_dataprocessing.DATA_PROCESSED_DIR)
    else:
        wf_dataprocessing.main()

    # Step 2: visualization
    old_argv = sys.argv
    try:
        sys.argv = ["wf_visualization.py", "--processed", str(wf_visualization.DATA_PROCESSED_DIR / "processed.csv")]
        wf_visualization.main()
    finally:
        sys.argv = old_argv


if __name__ == "__main__":
    main()
