import logging
from pathlib import Path


def configure_logging(
    service_name: str,
    log_file: str,
) -> logging.Logger:
    logger = logging.getLogger(service_name)
    logger.setLevel(logging.INFO)

    Path(log_file).parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    if not logger.handlers:
        handler = logging.FileHandler(log_file)
        handler.setFormatter(
            logging.Formatter("%(message)s")
        )
        logger.addHandler(handler)

    return logger