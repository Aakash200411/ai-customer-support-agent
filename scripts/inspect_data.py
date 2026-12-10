
from pathlib import Path
import pandas as pd

# Project's main data folder
DATA_DIR = Path("data/raw")

# Dataset folders we want to inspect
DATASETS = ["olist", "bitext", "helpdesk"]


def read_csv_safely(file_path):
    """Read a CSV file, trying common encodings."""
    try:
        return pd.read_csv(file_path, low_memory=False)
    except UnicodeDecodeError:
        return pd.read_csv(
            file_path,
            encoding="latin1",
            low_memory=False
        )


def inspect_csv(file_path):
    """Print basic information about one CSV file."""
    print("\n" + "=" * 70)
    print(f"FILE: {file_path.name}")
    print("=" * 70)

    try:
        df = read_csv_safely(file_path)

        print(f"Rows: {df.shape[0]:,}")
        print(f"Columns: {df.shape[1]:,}")

        print("\nColumn names:")
        for column in df.columns:
            print(f"  - {column}")

        print("\nData types:")
        print(df.dtypes.to_string())

        print("\nMissing values (top 10 columns):")
        missing = df.isnull().sum()
        missing = missing[missing > 0].sort_values(ascending=False)

        if missing.empty:
            print("  No missing values")
        else:
            print(missing.head(10).to_string())

        print(f"\nDuplicate rows: {df.duplicated().sum():,}")

    except Exception as error:
        print(f"Could not inspect this file: {error}")


def main():
    for dataset in DATASETS:
        folder = DATA_DIR / dataset

        print("\n\n")
        print("#" * 70)
        print(f"DATASET FOLDER: {dataset.upper()}")
        print("#" * 70)

        if not folder.exists():
            print(f"Folder not found: {folder}")
            continue

        csv_files = list(folder.rglob("*.csv"))

        if not csv_files:
            print("No CSV files found.")
            continue

        print(f"CSV files found: {len(csv_files)}")

        for file_path in sorted(csv_files):
            inspect_csv(file_path)


if __name__ == "__main__":
    main()
