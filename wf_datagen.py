"""
wf_datagen.py (OPTIONAL)
Only needed if you are scraping or simulating data instead of using an existing dataset.

Expected behavior:
  - fetch/generate raw data
  - write raw files into data_original/
  - print out the URL/source/tool you used (for provenance)
"""

from __future__ import annotations

from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent
DATA_ORIGINAL_DIR = PROJECT_ROOT / "data_original"


def main() -> None:
    DATA_ORIGINAL_DIR.mkdir(parents=True, exist_ok=True)

    # TODO: implement if you are scraping/simulating.
    # Example pattern:
    #   - download a CSV with requests
    #   - save it to DATA_ORIGINAL_DIR / "my_dataset.csv"
    #   - print the download URL

    print("wf_datagen.py is optional. Use it only if you are scraping or simulating data.")


if __name__ == "__main__":
    main()
