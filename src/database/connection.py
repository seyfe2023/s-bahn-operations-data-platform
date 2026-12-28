
import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")


def get_db_connection(database_name=None):
    """Create and return a PostgreSQL database connection."""

    required_settings = [
        "DB_HOST",
        "DB_PORT",
        "DB_USER",
        "DB_PASSWORD",
    ]

    missing_settings = [
        setting for setting in required_settings
        if not os.getenv(setting)
    ]

    if missing_settings:
        raise ValueError(
            f"Missing database configuration: {missing_settings}"
        )

    dbname = database_name or os.getenv("DB_NAME")

    if not dbname:
        raise ValueError("Database name is not configured.")

    connection = psycopg.connect(
        host=os.getenv("DB_HOST"),
        port=os.getenv("DB_PORT"),
        dbname=dbname,
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
    )

    return connection
