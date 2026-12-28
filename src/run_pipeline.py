import logging
import uuid
import pandas as pd
from time import perf_counter
from datetime import datetime
from zoneinfo import ZoneInfo

from src.metrics import track_stage

from src.logging_config import (
    configure_logging,
    set_pipeline_run_id,
    reset_pipeline_run_id,
)

from src.transformations.build_curated import (
    build_curated_trips,
    save_curated_trips,
)
from src.transformations.build_curated_timetable import (
    build_curated_timetable,
)
from src.validation.gtfs_checks import validate_curated_trips
from src.validation.timetable_checks import validate_curated_timetable
from src.ingestion.upload_s3 import upload_file_to_s3
from src.database.connection import get_db_connection
from src.database.load_curated_data import load_curated_data
from src.database.load_timetable_data import load_timetable_data


logger = logging.getLogger(__name__)



def run_pipeline(database_name="sbahn_ops_test"):
    """Run the complete S-Bahn data pipeline."""

    configure_logging()

    run_id = uuid.uuid4().hex[:12]
    token = set_pipeline_run_id(run_id)
    snapshot_date = datetime.now(
        ZoneInfo("Europe/Berlin")
    ).strftime("%Y-%m-%d")

    snapshot_prefix = f"snapshots/{snapshot_date}/{run_id}"

    pipeline_start = perf_counter()
    metrics = {}
    pipeline_status = "FAILED"

    logger.info("Starting S-Bahn data pipeline.")

    try:
        # 1. Build and validate curated trips.
        with track_stage("build_and_validate_trips", metrics):
            curated_trips = build_curated_trips()
            validate_curated_trips(curated_trips)
            metrics["routes_processed"] = int(curated_trips["route_id"].nunique())
            metrics["trips_processed"] = int(len(curated_trips))

        logger.info("Trips validation passed.")

        # 2. Save curated trips locally.
        with track_stage("save_curated_trips", metrics):
            trips_file = save_curated_trips(curated_trips)

        logger.info("Curated trips saved: %s", trips_file)

        # 3. Build and validate timetable datasets.
        with track_stage("build_and_validate_timetable", metrics):
            stops_file, stop_times_file = build_curated_timetable()
            validate_curated_timetable()
            stops_count = len(pd.read_csv(stops_file))
            stop_times_count = sum(
                len(chunk)
                for chunk in pd.read_csv(stop_times_file, chunksize=50_000)
        )

            metrics["stops_processed"] = stops_count
            metrics["stop_times_processed"] = stop_times_count

        logger.info("Timetable validation passed.")

        # 4. Upload datasets to S3.
        with track_stage("upload_to_s3", metrics):
            upload_file_to_s3(
                trips_file,
                f"{snapshot_prefix}/curated/s_bahn_trips.csv",
            )

            upload_file_to_s3(
                stops_file,
                f"{snapshot_prefix}/processed/s_bahn_stops.csv",
            )

            upload_file_to_s3(
                stop_times_file,
                f"{snapshot_prefix}/processed/s_bahn_stop_times.csv",
            )

        logger.info("All datasets uploaded to S3.")

        # 5. Load datasets into PostgreSQL.
        with track_stage("load_postgresql", metrics):
            with get_db_connection(database_name) as conn:
                load_curated_data(conn)
                load_timetable_data(conn)

        logger.info("PostgreSQL loading completed.")

        pipeline_status = "SUCCESS"
        logger.info("S-Bahn data pipeline finished successfully.")

        return {
            "trips_file": trips_file,
            "stops_file": stops_file,
            "stop_times_file": stop_times_file,
        }

    except Exception:
        logger.exception("S-Bahn data pipeline failed.")
        raise

    finally:
        total_duration = perf_counter() - pipeline_start

        logger.info(
            "PIPELINE METRICS | run_id=%s | status=%s | "
            "total_duration_seconds=%.2f | metrics=%s",
            run_id,
            pipeline_status,
            total_duration,
            metrics,
        )

        reset_pipeline_run_id(token)
if __name__ == "__main__":
    run_pipeline(database_name="sbahn_ops_test")