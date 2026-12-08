from decimal import Decimal

import requests


BASE_URL = "http://127.0.0.1:8000/dashboard/orders"


def fetch_orders(**params):
    response = requests.get(BASE_URL, params=params, timeout=10)
    response.raise_for_status()
    return response.json()


def main():
    first = fetch_orders(page=1, page_size=1)
    assert len(first["items"]) == 1, "At least one order is required"
    assert first["has_next"], "At least two orders are required"

    second = fetch_orders(page=2, page_size=1)
    order = first["items"][0]
    assert len(second["items"]) == 1, second
    assert order["order_id"] != second["items"][0]["order_id"]
    print("PASS: pagination returns distinct orders")

    filtered = fetch_orders(source=order["source"], status=order["status"])
    assert filtered["items"], filtered
    assert all(
        row["source"] == order["source"] and row["status"] == order["status"]
        for row in filtered["items"]
    )
    print("PASS: source and status filters work together")

    page = fetch_orders(page_size=100)
    assert any(row["items"] for row in page["items"]), "An order item is required"

    for row in page["items"]:
        numbers = [item["line_number"] for item in row["items"]]
        assert numbers == sorted(set(numbers)), row
        for item in row["items"]:
            assert item["product_name"], item
            assert item["quantity"] > 0, item
        if row["total"] is not None:
            assert isinstance(row["total"], str), row
            assert Decimal(row["total"]).is_finite(), row

    assert order["items"] == page["items"][0]["items"]
    print("PASS: line items are ordered and preserved across page sizes")

    empty = fetch_orders(status="__smoke_missing_status__")
    assert empty == {"items": [], "has_next": False}, empty
    print("PASS: unmatched status returns an empty page")

    for params in ({"page": 0}, {"page_size": 101}, {"source": "unknown"}):
        response = requests.get(BASE_URL, params=params, timeout=10)
        assert response.status_code == 422, (params, response.status_code)
    print("PASS: invalid parameters return HTTP 422")


if __name__ == "__main__":
    main()