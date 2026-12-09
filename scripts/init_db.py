import logging

from services.order_service.app.database import engine
from services.order_service.app.db_models import Base

logger = logging.getLogger(__name__)


def main() -> None:
    Base.metadata.create_all(bind=engine)
    logger.info("Database schema initialized successfully")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main()