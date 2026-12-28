
import pytest
from unittest.mock import patch
import pandas as pd

from src.run_pipeline import run_pipeline


def test_pipeline_runs_all_steps(tmp_path):
    """The pipeline should execute all stages."""

    fake_data = pd.DataFrame({
    "route_id": ["route_1", "route_1", "route_2"],
    "trip_id": ["trip_1", "trip_2", "trip_3"],
    })

    fake_trips = tmp_path / "s_bahn_trips.csv"
    fake_stops = tmp_path / "s_bahn_stops.csv"
    fake_stop_times = tmp_path / "s_bahn_stop_times.csv"
    pd.DataFrame({
        "stop_id": ["stop_1", "stop_2"],
    }).to_csv(fake_stops, index=False)

    pd.DataFrame({
        "trip_id": ["trip_1", "trip_1"],
        "stop_sequence": [1, 2],
    }).to_csv(fake_stop_times, index=False)

    fake_connection = object()

    with patch(
        "src.run_pipeline.build_curated_trips",
        return_value=fake_data,
    ) as mock_build:

        with patch(
            "src.run_pipeline.validate_curated_trips",
        ) as mock_validate:

            with patch(
                "src.run_pipeline.save_curated_trips",
                return_value=fake_trips,
            ) as mock_save:

                with patch(
                    "src.run_pipeline.build_curated_timetable",
                    return_value=(fake_stops, fake_stop_times),
                ) as mock_build_timetable:

                    with patch(
                        "src.run_pipeline.validate_curated_timetable",
                    ) as mock_validate_timetable:

                        with patch(
                            "src.run_pipeline.upload_file_to_s3",
                        ) as mock_upload:

                            with patch(
                                "src.run_pipeline.get_db_connection",
                            ) as mock_connection:

                                with patch(
                                    "src.run_pipeline.load_curated_data",
                                ) as mock_load_trips:

                                    with patch(
                                        "src.run_pipeline.load_timetable_data",
                                    ) as mock_load_timetable:

                                        mock_connection.return_value.__enter__.return_value = (
                                            fake_connection
                                        )

                                        result = run_pipeline()

    assert result == {
        "trips_file": fake_trips,
        "stops_file": fake_stops,
        "stop_times_file": fake_stop_times,
    }

    mock_build.assert_called_once()
    mock_validate.assert_called_once_with(fake_data)
    mock_save.assert_called_once_with(fake_data)

    mock_build_timetable.assert_called_once()
    mock_validate_timetable.assert_called_once()

    assert mock_upload.call_count == 3

    uploaded_calls = mock_upload.call_args_list

    snapshot_prefixes = set()

    for call in uploaded_calls:
        s3_key = call.args[1]

        assert s3_key.startswith("snapshots/")

        snapshot_prefixes.add("/".join(s3_key.split("/")[:3]))

    assert len(snapshot_prefixes) == 1

    snapshot_prefix = snapshot_prefixes.pop()

    assert snapshot_prefix.startswith("snapshots/")

    mock_upload.assert_any_call(
        fake_trips,
        f"{snapshot_prefix}/curated/s_bahn_trips.csv",
    )

    mock_load_trips.assert_called_once_with(fake_connection)
    mock_load_timetable.assert_called_once_with(fake_connection)


def test_pipeline_stops_when_validation_fails(tmp_path):
    """The pipeline must not save or upload invalid data."""

    fake_data = object()

    with patch(
        "src.run_pipeline.build_curated_trips",
        return_value=fake_data,
    ):

        with patch(
            "src.run_pipeline.validate_curated_trips",
            side_effect=ValueError("Duplicate trip IDs found."),
        ):

            with patch(
                "src.run_pipeline.save_curated_trips",
            ) as mock_save:

                with patch(
                    "src.run_pipeline.upload_file_to_s3",
                ) as mock_upload:

                    with pytest.raises(
                        ValueError,
                        match="Duplicate trip IDs",
                    ):
                        run_pipeline()

    mock_save.assert_not_called()
    mock_upload.assert_not_called()
