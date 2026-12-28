import os
from pathlib import Path

import pandas as pd
import psycopg
import pytest
from dotenv import load_dotenv

import src.database.load_timetable_data as timetable_loader
import src.database.load_curated_data as loader


PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env")

SCHEMA_FILE = PROJECT_ROOT / "src" / "database" / "schema.sql"


@pytest.fixture
def test_db_config():
    """Prepare the dedicated PostgreSQL test database."""

    config = {
        "host": os.getenv("DB_HOST"),
        "port": int(os.getenv("DB_PORT", "5432")),
        "dbname": "sbahn_ops_test",
        "user": os.getenv("DB_USER"),
        "password": os.getenv("DB_PASSWORD"),
    }

    with psycopg.connect(**config) as conn:

        # Safety check: never modify the main project database.
        current_db = conn.execute(
            "SELECT current_database()"
        ).fetchone()[0]

        assert current_db == "sbahn_ops_test"

        conn.execute("DROP TABLE IF EXISTS stop_times CASCADE")
        conn.execute("DROP TABLE IF EXISTS trips CASCADE")
        conn.execute("DROP TABLE IF EXISTS stops CASCADE")
        conn.execute("DROP TABLE IF EXISTS routes CASCADE")
        schema_sql = SCHEMA_FILE.read_text(encoding="utf-8")
        conn.execute(schema_sql)

    return config


def test_real_postgresql_data_loading(
    test_db_config,
    tmp_path,
    monkeypatch,
):
    """Test data loading against the real PostgreSQL test database."""

    test_file = tmp_path / "test_trips.csv"

    test_data = pd.DataFrame({
        "route_id": ["route_1", "route_1", "route_2"],
        "route_short_name": ["S1", "S1", "S2"],
        "route_type": ["109", "109", "109"],
        "transport_mode": [
            "suburban_railway",
            "suburban_railway",
            "suburban_railway",
        ],
        "trip_id": ["trip_1", "trip_2", "trip_3"],
        "service_id": ["service_1", "service_1", "service_2"],
        "trip_headsign": ["Berlin", "Potsdam", "Spandau"],
        "direction_id": ["0", "1", "0"],
    })

    test_data.to_csv(test_file, index=False)

    # Redirect the loader to the temporary CSV.
    monkeypatch.setattr(loader, "CURATED_FILE", test_file)

    # Redirect the loader to the test database.
    monkeypatch.setattr(
        loader,
        "get_db_connection",
        lambda: psycopg.connect(**test_db_config),
    )

    # Execute the actual database loader.
    loader.load_curated_data()

    # Verify the records using real SQL queries.
    with psycopg.connect(**test_db_config) as conn:

        route_count = conn.execute(
            "SELECT COUNT(*) FROM routes"
        ).fetchone()[0]

        trip_count = conn.execute(
            "SELECT COUNT(*) FROM trips"
        ).fetchone()[0]

        joined_count = conn.execute(
            """
            SELECT COUNT(*)
            FROM trips t
            JOIN routes r ON t.route_id = r.route_id
            """
        ).fetchone()[0]

    assert route_count == 2
    assert trip_count == 3
    assert joined_count == 3

def test_real_postgresql_timetable_loading(
    test_db_config,
    tmp_path,
    monkeypatch,
):
    """Test timetable loading against real PostgreSQL."""

    stops_file = tmp_path / "stops.csv"
    stop_times_file = tmp_path / "stop_times.csv"

    # Small test dataset: parent station and platform.
    stops_data = pd.DataFrame({
        "stop_id": ["station_1", "platform_1"],
        "stop_name": ["Berlin Station", "Berlin Platform 1"],
        "stop_lat": ["52.5200", "52.5201"],
        "stop_lon": ["13.4050", "13.4051"],
        "location_type": ["1", "0"],
        "parent_station": [None, "station_1"],
        "platform_code": [None, "1"],
    })

    stop_times_data = pd.DataFrame({
        "trip_id": ["trip_1", "trip_1"],
        "stop_id": ["station_1", "platform_1"],
        "stop_sequence": ["0", "1"],
        "arrival_time": ["08:00:00", "08:05:00"],
        "departure_time": ["08:00:00", "08:05:00"],
        "pickup_type": ["0", "0"],
        "drop_off_type": ["0", "0"],
        "stop_headsign": [None, None],
    })

    stops_data.to_csv(stops_file, index=False)
    stop_times_data.to_csv(stop_times_file, index=False)

    # Redirect loader input files to our small test datasets.
    monkeypatch.setattr(
        timetable_loader, "STOPS_FILE", stops_file
    )
    monkeypatch.setattr(
        timetable_loader, "STOP_TIMES_FILE", stop_times_file
    )

    # Connect to the dedicated test database.
    with psycopg.connect(**test_db_config) as conn:
        current_db = conn.execute(
            "SELECT current_database()"
        ).fetchone()[0]

        assert current_db == "sbahn_ops_test"

        # Insert parent route first because trips references routes.
        conn.execute("""
            INSERT INTO routes (
                route_id, route_short_name, route_type, transport_mode
            )
            VALUES (
                'route_1', 'S1', '109', 'suburban_railway'
            )
        """)

        # Insert a trip because stop_times references trips.
        conn.execute("""
            INSERT INTO trips (
                trip_id, route_id, service_id,
                trip_headsign, direction_id
            )
            VALUES (
                'trip_1', 'route_1', 'service_1',
                'Berlin', 0
            )
        """)

        result = timetable_loader.load_timetable_data(conn)

        assert result["stops_loaded"] == 2
        assert result["stop_times_loaded"] == 2

        stop_count = conn.execute(
            "SELECT COUNT(*) FROM stops"
        ).fetchone()[0]

        stop_time_count = conn.execute(
            "SELECT COUNT(*) FROM stop_times"
        ).fetchone()[0]

        assert stop_count == 2
        assert stop_time_count == 2    