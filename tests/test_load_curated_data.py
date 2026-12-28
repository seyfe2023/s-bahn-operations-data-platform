from unittest.mock import MagicMock, patch

import pandas as pd
import pytest

from src.database.load_curated_data import load_curated_data


def test_load_curated_data_inserts_routes_and_trips(tmp_path):
    """Test that unique routes and all trips are inserted."""

    test_file = tmp_path / "s_bahn_trips.csv"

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

    mock_connection = MagicMock()
    mock_connection.__enter__.return_value = mock_connection

    mock_cursor = MagicMock()
    mock_connection.cursor.return_value.__enter__.return_value = mock_cursor

    with (
        patch(
            "src.database.load_curated_data.CURATED_FILE",
            test_file,
        ),
        patch(
            "src.database.load_curated_data.get_db_connection",
            return_value=mock_connection,
        ),
    ):
        load_curated_data()

    assert mock_cursor.executemany.call_count == 2

    routes_call = mock_cursor.executemany.call_args_list[0]
    trips_call = mock_cursor.executemany.call_args_list[1]

    assert "INSERT INTO routes" in routes_call.args[0]
    assert "INSERT INTO trips" in trips_call.args[0]

    assert len(routes_call.args[1]) == 2
    assert len(trips_call.args[1]) == 3


def test_load_curated_data_fails_if_file_missing(tmp_path):
    """Test that a missing CSV file raises FileNotFoundError."""

    missing_file = tmp_path / "missing.csv"

    with patch(
        "src.database.load_curated_data.CURATED_FILE",
        missing_file,
    ):
        with pytest.raises(FileNotFoundError):
            load_curated_data()