
import pytest
from unittest.mock import Mock, patch

from src.ingestion.upload_s3 import upload_file_to_s3


def test_missing_local_file_raises_error():
    """Uploading a nonexistent file should raise FileNotFoundError."""

    with (
        patch("src.ingestion.upload_s3.BUCKET_NAME", "test-bucket"),
        patch("src.ingestion.upload_s3.AWS_REGION", "eu-north-1"),
        pytest.raises(FileNotFoundError),
    ):
        upload_file_to_s3(
            "data/curated/nonexistent.csv",
            "curated/test.csv"
        )


def test_missing_bucket_configuration_raises_error(tmp_path):
    """Missing bucket configuration should raise ValueError."""

    test_file = tmp_path / "test.csv"
    test_file.write_text("id,name\n1,Alice\n")

    with patch("src.ingestion.upload_s3.BUCKET_NAME", None):
        with pytest.raises(ValueError, match="S3_BUCKET_NAME"):
            upload_file_to_s3(
                test_file,
                "curated/test.csv"
            )


def test_successful_s3_upload(tmp_path):
    """A valid file should be uploaded to the configured S3 bucket."""

    test_file = tmp_path / "test.csv"
    test_file.write_text("id,name\n1,Alice\n")

    mock_s3_client = Mock()

    with (
        patch("src.ingestion.upload_s3.BUCKET_NAME",
              "s-bahn-ops-data-seyfe-20261224"),
        patch("src.ingestion.upload_s3.AWS_REGION", "eu-north-1"),
        patch(
            "src.ingestion.upload_s3.boto3.client",
            return_value=mock_s3_client
        ) as mock_boto_client,
    ):
        upload_file_to_s3(
            test_file,
            "curated/test.csv"
        )

    mock_boto_client.assert_called_once_with(
        "s3",
        region_name="eu-north-1"
    )

    mock_s3_client.upload_file.assert_called_once_with(
        str(test_file),
        "s-bahn-ops-data-seyfe-20261224",
        "curated/test.csv"
    )
