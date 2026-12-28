from pathlib import Path
import re

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[2]

PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
CURATED_DIR = PROJECT_ROOT / "data" / "curated"


def validate_curated_timetable():
    """Validate extracted S-Bahn stops and stop times."""

    stops = pd.read_csv(
        PROCESSED_DIR / "s_bahn_stops.csv",
        dtype=str,
    )

    stop_times = pd.read_csv(
        PROCESSED_DIR / "s_bahn_stop_times.csv",
        dtype=str,
    )

    trips = pd.read_csv(
        CURATED_DIR / "s_bahn_trips.csv",
        dtype=str,
        usecols=["trip_id"],
    )

    # Check required columns.
    required_stop_columns = [
        "stop_id", "stop_name", "parent_station"
    ]

    required_time_columns = [
        "trip_id", "stop_id", "stop_sequence",
        "arrival_time", "departure_time",
    ]

    if not set(required_stop_columns).issubset(stops.columns):
        raise ValueError("Missing required stop columns.")

    if not set(required_time_columns).issubset(stop_times.columns):
        raise ValueError("Missing required stop-time columns.")

    # Check unique identifiers.
    if stops["stop_id"].duplicated().any():
        raise ValueError("Duplicate stop IDs found.")

    if stop_times.duplicated(
        subset=["trip_id", "stop_sequence"]
    ).any():
        raise ValueError("Duplicate trip/sequence combinations.")

    # Check foreign-key relationships.
    stop_ids = set(stops["stop_id"])
    trip_ids = set(trips["trip_id"])

    missing_stops = set(stop_times["stop_id"]) - stop_ids
    missing_trips = set(stop_times["trip_id"]) - trip_ids

    if missing_stops:
        raise ValueError("Stop-time records reference missing stops.")

    if missing_trips:
        raise ValueError("Stop-time records reference missing trips.")

    parent_ids = set(stops["parent_station"].dropna())
    missing_parents = parent_ids - stop_ids

    if missing_parents:
        raise ValueError("Missing parent station records.")

    # Validate GTFS time format, including extended hours.
    time_pattern = re.compile(r"^\d{1,2}:[0-5]\d:[0-5]\d$")

    for column in ["arrival_time", "departure_time"]:
        invalid = ~stop_times[column].str.match(time_pattern)

        if invalid.any():
            raise ValueError(f"Invalid values in {column}.")

    print("Timetable validation passed.")
    print(f"Stops: {len(stops)}")
    print(f"Stop-time records: {len(stop_times)}")
    print(f"Trips represented: {stop_times['trip_id'].nunique()}")
    print(f"Unique stops used: {stop_times['stop_id'].nunique()}")

    return True


if __name__ == "__main__":
    validate_curated_timetable()