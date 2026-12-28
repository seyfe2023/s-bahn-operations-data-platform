from pathlib import Path
from src.ingestion.upload_s3 import upload_file_to_s3
from src.transformations.filter_sbahn import (
    load_gtfs_data,
    filter_sbahn_routes,
    filter_sbahn_trips,
    add_transport_mode,
)


def build_curated_trips():
    """Build the curated S-Bahn Berlin trips dataset."""

    agency, routes, trips = load_gtfs_data()

    sbahn_routes = filter_sbahn_routes(agency, routes)

    sbahn_trips = filter_sbahn_trips(
        sbahn_routes,
        trips
    )

    curated_trips = add_transport_mode(sbahn_trips)

    selected_columns = [
        "route_id",
        "route_short_name",
        "route_type",
        "transport_mode",
        "trip_id",
        "service_id",
        "trip_headsign",
        "direction_id",
    ]

    curated_trips = curated_trips[selected_columns].copy()

    curated_trips = curated_trips.sort_values(
        ["route_short_name", "transport_mode", "trip_id"]
    )

    return curated_trips

def save_curated_trips(df):
    """Save curated trips as a CSV file."""

    project_root = Path(__file__).resolve().parents[2]

    output_dir = project_root / "data" / "curated"
    output_dir.mkdir(parents=True, exist_ok=True)

    output_file = output_dir / "s_bahn_trips.csv"

    df.to_csv(output_file, index=False, encoding="utf-8")

    print(f"Dataset saved: {output_file}")
    print(f"Rows saved: {len(df)}")

    return output_file

