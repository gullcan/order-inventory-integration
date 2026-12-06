import logging
import time

import requests


CRON_URL = "http://127.0.0.1:8080/wp-cron.php"
INTERVAL_SECONDS = 60


def main():

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s"
    )

    logger = logging.getLogger(__name__)

    logger.info("WordPress cron runner started")

    try:

        while True:

            try:

                response = requests.get(
                    CRON_URL,
                    params={"doing_wp_cron": ""},
                    timeout=(5, 60)
                )

                response.raise_for_status()

                logger.info(
                    "WP-Cron triggered | HTTP %s",
                    response.status_code
                )

            except requests.RequestException as exc:

                logger.warning(
                    "WP-Cron request failed | %s",
                    type(exc).__name__
                )

            time.sleep(INTERVAL_SECONDS)

    except KeyboardInterrupt:

        logger.info("WordPress cron runner stopped")


if __name__ == "__main__":
    main()