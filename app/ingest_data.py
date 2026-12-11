
from pathlib import Path
from app.database import get_connection

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DATA_PATH = PROJECT_ROOT / "data" / "raw"

CSV_FILES = {
    "calendar": "calendar.csv",
    "data_dictionary": "data_dictionary.csv",
    "inventory": "inventory.csv",
    "products": "products.csv",
    "sales": "sales.csv",
    "stores": "stores.csv",
}


def ingest_data():
    con = get_connection()

    try:
        for table_name, file_name in CSV_FILES.items():
            file_path = RAW_DATA_PATH / file_name

            if not file_path.exists():
                raise FileNotFoundError(f"Missing file: {file_path}")

            con.execute(
                f"""
                CREATE OR REPLACE TABLE {table_name} AS
                SELECT * FROM read_csv_auto(?)
                """,
                [str(file_path)]
            )

            row_count = con.execute(
                f"SELECT COUNT(*) FROM {table_name}"
            ).fetchone()[0]

            print(f"{table_name}: {row_count:,} rows loaded")

    finally:
        con.close()


if __name__ == "__main__":
    ingest_data()
