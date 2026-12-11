
from pathlib import Path
import pandas as pd

DATA_DIR = Path(__file__).resolve().parents[1] / "data" / "raw"

files = [
    "calendar.csv",
    "data_dictionary.csv",
    "inventory.csv",
    "products.csv",
    "sales.csv",
    "stores.csv"
]

for filename in files:
    file_path = DATA_DIR / filename

    df = pd.read_csv(file_path)

    print("\n" + "=" * 60)
    print(f"FILE: {filename}")
    print("=" * 60)

    print(f"Rows: {df.shape[0]:,}")
    print(f"Columns: {df.shape[1]}")

    print("\nColumn names:")
    print(df.columns.tolist())

    print("\nData types:")
    print(df.dtypes)

    print("\nMissing values:")
    print(df.isnull().sum())

    print(f"\nDuplicate rows: {df.duplicated().sum():,}")
