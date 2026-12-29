import os
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parents[2]

load_dotenv(PROJECT_ROOT / ".env")

GTFS_DIR = Path(
    os.getenv("GTFS_DIR", str(PROJECT_ROOT / "data" / "raw" / "gtfs"))
)

PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
CURATED_TRIPS_FILE = PROJECT_ROOT / "data" / "curated" / "s_bahn_trips.csv"

CHUNK_SIZE = 200_000


def build_curated_timetable():
    """Extract S-Bahn stop times and their required stop records."""

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    stop_times_source = GTFS_DIR / "stop_times.txt"
    stops_source = GTFS_DIR / "stops.txt"

    stop_times_output = (
        PROCESSED_DIR / "s_bahn_stop_times.csv"
    )

    stops_output = (
        PROCESSED_DIR / "s_bahn_stops.csv"
    )

    # 1. Load S-Bahn trip IDs.
    trip_ids = set(
        pd.read_csv(
            CURATED_TRIPS_FILE,
            usecols=["trip_id"],
            dtype=str,
        )["trip_id"]
    )

    print(f"S-Bahn trips identified: {len(trip_ids)}")

    # 2. Filter stop_times in chunks.
    used_stop_ids = set()
    total_records = 0

    first_chunk = True

    for chunk in pd.read_csv(
        stop_times_source,
        dtype=str,
        chunksize=CHUNK_SIZE,
    ):

        matching = chunk[
            chunk["trip_id"].isin(trip_ids)
        ].copy()

        if matching.empty:
            continue

        used_stop_ids.update(
            matching["stop_id"].dropna()
        )

        matching.to_csv(
            stop_times_output,
            mode="w" if first_chunk else "a",
            header=first_chunk,
            index=False,
        )

        first_chunk = False
        total_records += len(matching)

    # 3. Load the smaller stops source file.
    stops = pd.read_csv(
        stops_source,
        dtype=str,
    )

    # 4. Identify parent stations of used stops.
    used_stops = stops[
        stops["stop_id"].isin(used_stop_ids)
    ]

    parent_ids = set(
        used_stops["parent_station"].dropna()
    )

    required_stop_ids = used_stop_ids | parent_ids

    # 5. Keep used stops and their parent stations.
    curated_stops = stops[
        stops["stop_id"].isin(required_stop_ids)
    ].copy()

    missing_stops = required_stop_ids - set(
        curated_stops["stop_id"]
    )

    if missing_stops:
        raise ValueError(
            f"Missing stop records: {len(missing_stops)}"
        )

    # 6. Put parent stations before their child platforms.
    curated_stops["_is_child"] = (
        curated_stops["parent_station"].notna()
    )

    curated_stops = curated_stops.sort_values(
        "_is_child"
    ).drop(columns=["_is_child"])

    curated_stops.to_csv(
        stops_output,
        index=False,
    )

    print("\nTimetable extraction completed.")
    print(f"Stop-time records: {total_records}")
    print(f"Stops used by trips: {len(used_stop_ids)}")
    print(f"Parent stations: {len(parent_ids)}")
    print(f"Total stop records: {len(curated_stops)}")

    print(f"\nStop times saved: {stop_times_output}")
    print(f"Stops saved: {stops_output}")

    return stops_output, stop_times_output