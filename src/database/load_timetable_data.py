import logging
from pathlib import Path

import pandas as pd


logger = logging.getLogger(__name__)


PROJECT_ROOT = Path(__file__).resolve().parents[2]

PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"

STOPS_FILE = PROCESSED_DIR / "s_bahn_stops.csv"
STOP_TIMES_FILE = PROCESSED_DIR / "s_bahn_stop_times.csv"

BATCH_SIZE = 5_000


def load_timetable_data(conn):
    """Load stops and stop times using an existing PostgreSQL connection."""

    logger.info("Starting timetable database loading.")

    try:
        if not STOPS_FILE.is_file():
            raise FileNotFoundError(STOPS_FILE)

        if not STOP_TIMES_FILE.is_file():
            raise FileNotFoundError(STOP_TIMES_FILE)

        # Read the smaller stops dataset.
        stops_df = pd.read_csv(STOPS_FILE, dtype=str)

        stop_records = [
            (
                stop_id,
                stop_name,
                None if pd.isna(stop_lat) else float(stop_lat),
                None if pd.isna(stop_lon) else float(stop_lon),
                None if pd.isna(location_type) else int(location_type),
                None if pd.isna(parent_station) else parent_station,
                None if pd.isna(platform_code) else platform_code,
            )
            for (
                stop_id,
                stop_name,
                stop_lat,
                stop_lon,
                location_type,
                parent_station,
                platform_code,
            ) in stops_df[
                [
                    "stop_id",
                    "stop_name",
                    "stop_lat",
                    "stop_lon",
                    "location_type",
                    "parent_station",
                    "platform_code",
                ]
            ].itertuples(index=False, name=None)
        ]

        # Clear previous timetable data.
        with conn.cursor() as cur:
            cur.execute("DELETE FROM stop_times")
            cur.execute("DELETE FROM stops")

            # Parent stations are ordered before their platforms.
            cur.executemany(
                """
                INSERT INTO stops (
                    stop_id,
                    stop_name,
                    stop_lat,
                    stop_lon,
                    location_type,
                    parent_station,
                    platform_code
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                stop_records,
            )

        logger.info(
            "Stops loaded: %s records.",
            len(stop_records),
        )

        # Stream the large stop_times CSV in batches.
        total_records = 0

        for chunk in pd.read_csv(
            STOP_TIMES_FILE,
            dtype=str,
            chunksize=BATCH_SIZE,
        ):

            records = [
                (
                    trip_id,
                    stop_id,
                    int(stop_sequence),
                    arrival_time,
                    departure_time,
                    None if pd.isna(pickup_type) else int(pickup_type),
                    None if pd.isna(drop_off_type) else int(drop_off_type),
                    None if pd.isna(stop_headsign) else stop_headsign,
                )
                for (
                    trip_id,
                    stop_id,
                    stop_sequence,
                    arrival_time,
                    departure_time,
                    pickup_type,
                    drop_off_type,
                    stop_headsign,
                ) in chunk[
                    [
                        "trip_id",
                        "stop_id",
                        "stop_sequence",
                        "arrival_time",
                        "departure_time",
                        "pickup_type",
                        "drop_off_type",
                        "stop_headsign",
                    ]
                ].itertuples(index=False, name=None)
            ]

            with conn.cursor() as cur:
                cur.executemany(
                    """
                    INSERT INTO stop_times (
                        trip_id,
                        stop_id,
                        stop_sequence,
                        arrival_time,
                        departure_time,
                        pickup_type,
                        drop_off_type,
                        stop_headsign
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                    """,
                    records,
                )

            total_records += len(records)

            logger.info(
                "Stop-time records loaded so far: %s",
                total_records,
            )

        logger.info("Timetable database loading completed.")

        return {
            "stops_loaded": len(stop_records),
            "stop_times_loaded": total_records,
        }

    except Exception:
        logger.exception("Timetable database loading failed.")
        raise