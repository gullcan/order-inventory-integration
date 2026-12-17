import logging
import signal
from threading import Event

from sqlalchemy.exc import SQLAlchemyError

from app.services.event_processor import process_next_event


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
    logger = logging.getLogger(__name__)
    stopping = Event()

    def request_stop(signum, frame):
        stopping.set()

    signal.signal(signal.SIGTERM, request_stop)
    signal.signal(signal.SIGINT, request_stop)
    logger.info("WooCommerce event worker started")
    while not stopping.is_set():
        try:
            if not process_next_event():
                stopping.wait(2)
        except SQLAlchemyError:
            logger.error("Worker database operation failed")
            stopping.wait(5)
    logger.info("Worker stopped")


if __name__ == "__main__":
    main()
