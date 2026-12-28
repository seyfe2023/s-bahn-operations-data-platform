from pathlib import Path

import pandas as pd


# Project directories
PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_DATA_DIR = PROJECT_ROOT / "data" / "raw"

def load_gtfs_data():
    """Load the required GTFS source files."""

    agency = pd.read_csv(RAW_DATA_DIR / "agency.txt", dtype=str)
    routes = pd.read_csv(RAW_DATA_DIR / "routes.txt", dtype=str)
    trips = pd.read_csv(RAW_DATA_DIR / "trips.txt", dtype=str)

    return agency, routes, trips

def filter_sbahn_routes(agency, routes):
    """Filter routes operated by S-Bahn Berlin GmbH."""

    sbahn_agency = agency.loc[
        agency["agency_name"] == "S-Bahn Berlin GmbH"
    ]

    if sbahn_agency.empty:
        raise ValueError("S-Bahn Berlin GmbH was not found.")

    agency_id = sbahn_agency.iloc[0]["agency_id"]

    sbahn_routes = routes.loc[
        routes["agency_id"] == agency_id
    ].copy()

    return sbahn_routes

def filter_sbahn_trips(sbahn_routes, trips):
    """Select scheduled trips belonging to S-Bahn Berlin routes."""

    route_columns = [
        "route_id",
        "route_short_name",
        "route_type"
    ]

    sbahn_trips = trips.merge(
        sbahn_routes[route_columns],
        on="route_id",
        how="inner",
        validate="many_to_one"
    )

    return sbahn_trips

def add_transport_mode(sbahn_trips):
    """Add a readable transport mode based on GTFS route type."""

    mode_mapping = {
        "109": "suburban_railway",
        "700": "bus"
    }

    sbahn_trips = sbahn_trips.copy()

    sbahn_trips["transport_mode"] = (
        sbahn_trips["route_type"].map(mode_mapping)
    )

    if sbahn_trips["transport_mode"].isna().any():
        unknown_types = (
            sbahn_trips.loc[
                sbahn_trips["transport_mode"].isna(),
                "route_type"
            ].unique()
        )
        raise ValueError(f"Unknown route types: {unknown_types}")

    return sbahn_trips
