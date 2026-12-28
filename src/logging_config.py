import logging
from contextvars import ContextVar
from logging.handlers import RotatingFileHandler
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
LOG_DIR = PROJECT_ROOT / "logs"
LOG_FILE = LOG_DIR / "pipeline.log"

pipeline_run_id = ContextVar("pipeline_run_id", default="-")


class PipelineRunFilter(logging.Filter):
    """Add the current pipeline run ID to every log record."""

    def filter(self, record):
        record.run_id = pipeline_run_id.get()
        return True


def set_pipeline_run_id(run_id):
    """Set the ID for the current pipeline execution."""

    return pipeline_run_id.set(run_id)


def reset_pipeline_run_id(token):
    """Restore the previous pipeline run ID."""

    pipeline_run_id.reset(token)


def configure_logging():
    """Configure application-wide logging with file rotation."""

    LOG_DIR.mkdir(parents=True, exist_ok=True)

    log_filter = PipelineRunFilter()

    file_handler = RotatingFileHandler(
        LOG_FILE,
        maxBytes=2 * 1024 * 1024,
        backupCount=3,
        encoding="utf-8",
    )

    console_handler = logging.StreamHandler()

    file_handler.addFilter(log_filter)
    console_handler.addFilter(log_filter)

    logging.basicConfig(
        level=logging.INFO,
        format=(
            "%(asctime)s | %(levelname)s | "
            "run_id=%(run_id)s | %(name)s | %(message)s"
        ),
        datefmt="%Y-%m-%d %H:%M:%S",
        handlers=[
            console_handler,
            file_handler,
        ],
        force=True,
    )