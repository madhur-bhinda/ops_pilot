import logging
from pathlib import Path


def configure_logging() -> logging.Logger:
    logger = logging.getLogger("payment_service")
    logger.setLevel(logging.INFO)

    Path("logs").mkdir(exist_ok=True)

    if not logger.handlers:
        file_handler = logging.FileHandler(
            "logs/payment_service.jsonl"
        )
        file_handler.setFormatter(
            logging.Formatter("%(message)s")
        )
        logger.addHandler(file_handler)

    return logger