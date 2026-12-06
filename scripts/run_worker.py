import logging
import time

from sqlalchemy.exc import SQLAlchemyError

from app.services.event_processor import (
    process_next_event
)


POLL_INTERVAL_SECONDS = 2


def main():

    logging.basicConfig(
        level=logging.INFO,
        format=(
            "%(asctime)s | %(levelname)s | %(message)s"
        )
    )

    logger = logging.getLogger(__name__)

    logger.info("WooCommerce event worker started")

    try:

        while True:

            try:

                processed = process_next_event()

            except SQLAlchemyError:

                logger.error(
                    "Worker database operation failed"
                )

                time.sleep(5)
                continue

            if not processed:
                time.sleep(POLL_INTERVAL_SECONDS)

    except KeyboardInterrupt:

        logger.info("Worker stopped")


if __name__ == "__main__":
    main()