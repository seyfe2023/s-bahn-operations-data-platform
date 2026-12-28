import logging
import os
from pathlib import Path

import boto3
from dotenv import load_dotenv


logger = logging.getLogger(__name__)


# Load project configuration
PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")

BUCKET_NAME = os.getenv("S3_BUCKET_NAME")
AWS_REGION = os.getenv("AWS_REGION")


def upload_file_to_s3(local_file, s3_key):
    """Upload a local file to the configured S3 bucket."""

    logger.info("Starting S3 upload: %s", s3_key)

    try:
        if not BUCKET_NAME:
            raise ValueError("S3_BUCKET_NAME is not configured.")

        if not AWS_REGION:
            raise ValueError("AWS_REGION is not configured.")

        local_path = Path(local_file)

        if not local_path.is_file():
            raise FileNotFoundError(
                f"File not found: {local_path}"
            )

        s3_client = boto3.client(
            "s3",
            region_name=AWS_REGION
        )

        s3_client.upload_file(
            str(local_path),
            BUCKET_NAME,
            s3_key
        )

        logger.info(
            "S3 upload successful: s3://%s/%s",
            BUCKET_NAME,
            s3_key,
        )

    except Exception:
        logger.exception("S3 upload failed: %s", s3_key)
        raise