import duckdb
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DB_PATH = PROJECT_ROOT / "data" / "bizpulse.duckdb"


def get_connection():
    return duckdb.connect(str(DB_PATH))