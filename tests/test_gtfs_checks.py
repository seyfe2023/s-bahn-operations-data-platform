import pandas as pd
import pytest

from src.validation.gtfs_checks import validate_curated_trips


@pytest.fixture
def valid_trips():
    """Create a small valid dataset for testing."""

    return pd.DataFrame({
        "route_id": ["10141_109", "10141_109"],
        "route_short_name": ["S1", "S1"],
        "route_type": ["109", "109"],
        "transport_mode": ["suburban_railway", "suburban_railway"],
        "trip_id": ["trip_001", "trip_002"],
        "service_id": ["service_01", "service_01"],
        "trip_headsign": ["S Wannsee", "S Wannsee"],
        "direction_id": ["1", "1"],
    })


def test_valid_dataset_passes(valid_trips):
    assert validate_curated_trips(valid_trips) is True


def test_duplicate_trip_ids_fail(valid_trips):
    valid_trips.loc[1, "trip_id"] = "trip_001"

    with pytest.raises(ValueError, match="Duplicate trip IDs"):
        validate_curated_trips(valid_trips)


def test_missing_route_id_fails(valid_trips):
    valid_trips.loc[0, "route_id"] = None

    with pytest.raises(ValueError, match="Missing route IDs"):
        validate_curated_trips(valid_trips)


def test_missing_trip_id_fails(valid_trips):
    valid_trips.loc[0, "trip_id"] = None

    with pytest.raises(ValueError, match="Missing trip IDs"):
        validate_curated_trips(valid_trips)


def test_missing_transport_mode_fails(valid_trips):
    valid_trips.loc[0, "transport_mode"] = None

    with pytest.raises(ValueError, match="Missing transport modes"):
        validate_curated_trips(valid_trips)


def test_unexpected_transport_mode_fails(valid_trips):
    valid_trips.loc[0, "transport_mode"] = "unknown"

    with pytest.raises(ValueError, match="Unexpected transport modes"):
        validate_curated_trips(valid_trips)


def test_missing_required_column_fails(valid_trips):
    valid_trips.drop(columns=["trip_id"], inplace=True)

    with pytest.raises(ValueError, match="Missing columns"):
        validate_curated_trips(valid_trips)
