import os

import requests
from dotenv import load_dotenv
from requests_oauthlib import OAuth1

load_dotenv()

class WooCommerceAPIError(RuntimeError):
    pass

class WooCommerceClient:

    def __init__(self):

        self.base_url = os.environ["WC_BASE_URL"].rstrip("/")
        self.consumer_key = os.environ["WC_CONSUMER_KEY"]
        self.consumer_secret = os.environ["WC_CONSUMER_SECRET"]

        self.session = requests.Session()

        if self.base_url.startswith("https://"):
            self.session.auth = (
                self.consumer_key,
                self.consumer_secret
            )

        elif self.base_url in (
            "http://localhost:8080",
            "http://127.0.0.1:8080"
        ):
            self.session.auth = OAuth1(
                self.consumer_key,
                client_secret=self.consumer_secret,
                signature_method="HMAC-SHA256",
                signature_type="QUERY"
            )

        else:
            raise WooCommerceAPIError(
                "HTTPS is required outside the local sandbox"
            )

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.session.close()

    def _get_all(self, resource: str):

        url = (
            f"{self.base_url}/wp-json/wc/v3/{resource}"
        )

        records = []
        seen_ids = set()
        page = 1
        expected_total = None
        expected_pages = None

        while True:

            try:
                response = self.session.get(
                    url,
                    params={
                        "page": page,
                        "per_page": 100,
                        "orderby": "id",
                        "order": "asc"
                    },
                    timeout=(5, 20),
                    allow_redirects=False
                )

            except requests.RequestException:
                raise WooCommerceAPIError(
                    f"Connection failed: {resource}"
                ) from None

            if response.status_code != 200:
                raise WooCommerceAPIError(
                    f"{resource}: HTTP {response.status_code}"
                )

            try:
                data = response.json()

                total = int(
                    response.headers["X-WP-Total"]
                )

                total_pages = int(
                    response.headers["X-WP-TotalPages"]
                )

            except (ValueError, KeyError):
                raise WooCommerceAPIError(
                    "Invalid API response or pagination metadata"
                ) from None

            if not isinstance(data, list):
                raise WooCommerceAPIError(
                    "Expected a list of records"
                )

            if page == 1:
                expected_total = total
                expected_pages = total_pages

            elif (
                total != expected_total
                or total_pages != expected_pages
            ):
                raise WooCommerceAPIError(
                    "Dataset changed during pagination"
                )

            if total_pages > 100:
                raise WooCommerceAPIError(
                    "Sandbox pagination limit exceeded"
                )

            for record in data:

                if (
                    not isinstance(record, dict)
                    or type(record.get("id")) is not int
                ):
                    raise WooCommerceAPIError(
                        "Invalid external record"
                    )

                record_id = record["id"]

                if record_id in seen_ids:
                    raise WooCommerceAPIError(
                        "Duplicate record during pagination"
                    )

                seen_ids.add(record_id)
                records.append(record)

            if page >= total_pages:
                break

            page += 1

        if len(records) != expected_total:
            raise WooCommerceAPIError(
                "Incomplete API dataset"
            )

        return records

    def get_products(self):
        return self._get_all("products")

    def get_orders(self):
        return self._get_all("orders")