import os
import json

import requests 
from requests_oauthlib import OAuth1
from dotenv import load_dotenv

load_dotenv()

base_url = os.environ["WC_BASE_URL"].rstrip("/")
consumer_key = os.environ["WC_CONSUMER_KEY"]
consumer_secret = os.environ["WC_CONSUMER_SECRET"]

auth = OAuth1(
    consumer_key, 
    consumer_secret,
    signature_method='HMAC-SHA256',
    signature_type="QUERY"
    )

url = f"{base_url}/wp-json/wc/v3/orders"

try:
    response = requests.get(
        url,
        auth=auth,
        timeout=15,
        allow_redirects=False
    )

    print("HTTP Status Code:", response.status_code)

    if response.status_code != 200:
        print("WooCommerce API request failed.")
        raise SystemExit(1)

    orders = response.json()

    for order in orders:
        result = {
            "id": order["id"],
            "status": order["status"],
            "total": order["total"],
            "line_items": [
                {
                    "product_id": item["product_id"],
                    "name": item["name"],
                    "sku": item["sku"],
                    "quantity": item["quantity"]
                }
                for item in order["line_items"]
            ]
        }

        print(json.dumps(result, indent=2))

except requests.RequestException:
    print("Connection to WooCommerce failed.")
    raise SystemExit(1)