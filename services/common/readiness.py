from sqlalchemy import text

from fastapi import logger
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
import logging

logger = logging.getLogger(__name__)

def check_database(db: Session) -> bool:
    try:
        # Perform a simple database check
        db.execute(text("SELECT 1"))
        return True
    except SQLAlchemyError as e:
        logger.error("Database readiness check failed: %s", e)
        return False