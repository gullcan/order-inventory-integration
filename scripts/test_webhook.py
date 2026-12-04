import os
import json
import hmac
import base64
import hashlib
import uuid

import requests
from dotenv import load_dotenv

load_dotenv()

secret = os.environ["WC_WEBHOOK_SECRET"]

url = (
    "http://127.0.0.1:8000"
    "/webhooks/woocommerce"
)

payload = json.dumps({
    "id": 20,
    "status": "processing"
}).encode("utf-8")

signature = base64.b64encode(
    hmac.new(
        secret.encode("utf-8"),
        payload,
        hashlib.sha256
    ).digest()
).decode("utf-8")

headers = {
    "Content-Type": "application/json",
    "X-WC-Webhook-Topic": "order.updated",
    "X-WC-Webhook-ID": "sandbox-test",
    "X-WC-Webhook-Delivery-ID": str(uuid.uuid4()),
    "X-WC-Webhook-Signature": signature
}


def send_test(
    name,
    body,
    request_headers,
    expected_status,
    expected_result=None
):

    response = requests.post(
        url,
        data=body,
        headers=request_headers,
        timeout=10
    )

    print(name)
    print("HTTP:", response.status_code)
    print("Response:", response.text)

    assert response.status_code == expected_status

    if expected_result is not None:
        assert response.json()["status"] == expected_result

    print("PASS\n")


send_test(
    "Test 1: Valid webhook",
    payload,
    headers,
    202,
    "accepted"
)

send_test(
    "Test 2: Duplicate webhook",
    payload,
    headers,
    202,
    "duplicate"
)

invalid_headers = {
    **headers,
    "X-WC-Webhook-Signature": "invalid"
}

send_test(
    "Test 3: Invalid signature",
    payload,
    invalid_headers,
    401
)

modified_payload = json.dumps({
    "id": 20,
    "status": "cancelled"
}).encode("utf-8")

send_test(
    "Test 4: Tampered payload",
    modified_payload,
    headers,
    401
)

print("All webhook tests passed.")