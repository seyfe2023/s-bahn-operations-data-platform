import logging
from contextlib import contextmanager
from time import perf_counter


logger = logging.getLogger(__name__)


@contextmanager
def track_stage(stage_name, metrics):
    """Measure and record the execution time of a pipeline stage."""

    start_time = perf_counter()

    try:
        yield

    except Exception:
        duration = perf_counter() - start_time
        metrics[stage_name] = round(duration, 2)

        logger.exception(
            "Stage '%s' failed after %.2f seconds.",
            stage_name,
            duration,
        )
        raise

    else:
        duration = perf_counter() - start_time
        metrics[stage_name] = round(duration, 2)

        logger.info(
            "Stage '%s' completed in %.2f seconds.",
            stage_name,
            duration,
        )