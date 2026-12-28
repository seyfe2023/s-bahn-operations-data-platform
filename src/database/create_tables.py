from pathlib import Path

from src.database.connection import get_db_connection


PROJECT_ROOT = Path(__file__).resolve().parents[2]
SCHEMA_FILE = PROJECT_ROOT / "src" / "database" / "schema.sql"


def create_tables():
    """Create the database tables using the SQL schema."""

    if not SCHEMA_FILE.is_file():
        raise FileNotFoundError(
            f"Schema file not found: {SCHEMA_FILE}"
        )

    schema_sql = SCHEMA_FILE.read_text(encoding="utf-8")

    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(schema_sql)

    print("Database tables created successfully.")


if __name__ == "__main__":
    create_tables()