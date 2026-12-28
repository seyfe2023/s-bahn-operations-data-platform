import logging
from pathlib import Path

import pandas as pd

from src.database.connection import get_db_connection


logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[2]

CURATED_FILE = (
    PROJECT_ROOT / "data" / "curated" / "s_bahn_trips.csv"
)


def _load_records(conn, route_records, trip_records):
    """Insert routes and trips using an existing connection."""

    with conn.cursor() as cur:
        # Clear existing records in foreign-key dependency order.
        cur.execute("DELETE FROM stop_times")
        cur.execute("DELETE FROM trips")
        cur.execute("DELETE FROM routes")

        cur.executemany(
            """
            INSERT INTO routes (
                route_id,
                route_short_name,
                route_type,
                transport_mode
            )
            VALUES (%s, %s, %s, %s)
            ON CONFLICT (route_id) DO UPDATE SET
                route_short_name = EXCLUDED.route_short_name,
                route_type = EXCLUDED.route_type,
                transport_mode = EXCLUDED.transport_mode;
            """,
            route_records,
        )

        cur.executemany(
            """
            INSERT INTO trips (
                trip_id,
                route_id,
                service_id,
                trip_headsign,
                direction_id
            )
            VALUES (%s, %s, %s, %s, %s)
            ON CONFLICT (trip_id) DO UPDATE SET
                route_id = EXCLUDED.route_id,
                service_id = EXCLUDED.service_id,
                trip_headsign = EXCLUDED.trip_headsign,
                direction_id = EXCLUDED.direction_id;
            """,
            trip_records,
        )


def load_curated_data(conn=None):
    """Load curated S-Bahn routes and trips into PostgreSQL."""

    logger.info("Starting routes and trips database loading.")

    try:
        if not CURATED_FILE.is_file():
            raise FileNotFoundError(
                f"Curated file not found: {CURATED_FILE}"
            )

        df = pd.read_csv(CURATED_FILE, dtype=str)

        # 1. Extract unique routes.
        routes_df = df[
            [
                "route_id",
                "route_short_name",
                "route_type",
                "transport_mode",
            ]
        ].drop_duplicates(subset=["route_id"])

        # 2. Prepare trip records.
        trips_df = df[
            [
                "trip_id",
                "route_id",
                "service_id",
                "trip_headsign",
                "direction_id",
            ]
        ]

        route_records = [
            tuple(
                None if pd.isna(value) else value
                for value in row
            )
            for row in routes_df.itertuples(
                index=False,
                name=None,
            )
        ]

        trip_records = [
            (
                trip_id,
                route_id,
                None if pd.isna(service_id) else service_id,
                None if pd.isna(headsign) else headsign,
                None if pd.isna(direction_id) else int(direction_id),
            )
            for trip_id, route_id, service_id, headsign, direction_id
            in trips_df.itertuples(index=False, name=None)
        ]

        logger.info(
            "Prepared database records: %s routes, %s trips.",
            len(route_records),
            len(trip_records),
        )

        # 3. Insert routes first, then trips.
        if conn is None:
            with get_db_connection() as db_conn:
                _load_records(
                    db_conn,
                    route_records,
                    trip_records,
                )
        else:
            _load_records(
                conn,
                route_records,
                trip_records,
            )

        logger.info(
            "Routes and trips database loading completed."
        )

    except Exception:
        logger.exception(
            "Routes and trips database loading failed."
        )
        raise


if __name__ == "__main__":
    load_curated_data()