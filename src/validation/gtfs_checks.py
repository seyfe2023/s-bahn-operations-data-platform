def validate_curated_trips(df):
    """Validate the curated S-Bahn trips dataset."""

    required_columns = [
        "route_id",
        "route_short_name",
        "route_type",
        "transport_mode",
        "trip_id",
        "service_id",
        "trip_headsign",
        "direction_id",
    ]

    missing_columns = [
        column for column in required_columns
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(f"Missing columns: {missing_columns}")

    if df["trip_id"].duplicated().any():
        raise ValueError("Duplicate trip IDs found.")

    if df["route_id"].isna().any():
        raise ValueError("Missing route IDs found.")

    if df["trip_id"].isna().any():
        raise ValueError("Missing trip IDs found.")

    if df["transport_mode"].isna().any():
        raise ValueError("Missing transport modes found.")

    allowed_modes = {"suburban_railway", "bus"}

    unexpected_modes = set(df["transport_mode"].unique()) - allowed_modes

    if unexpected_modes:
        raise ValueError(f"Unexpected transport modes: {unexpected_modes}")

    return True
