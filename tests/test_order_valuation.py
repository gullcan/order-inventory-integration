from datetime import date, datetime, timezone
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from fastapi import HTTPException

from app.api.dashboard import order_valuation
from app.integrations import frankfurter


def test_reference_rate_uses_order_date_and_preserves_amount(monkeypatch):
    order = SimpleNamespace(total=Decimal("4000.00"), currency="TRY",
                            created_at=datetime(2024, 1, 7, tzinfo=timezone.utc))
    db = Mock()
    db.get.return_value = order
    response = Mock()
    response.json.return_value = {"base": "TRY", "date": "2024-01-05", "rates": {"EUR": Decimal("0.030156")}}
    get = Mock(return_value=response)
    monkeypatch.setattr(frankfurter.requests, "get", get)
    result = order_valuation(123, db)
    assert result["euro_total"] == "120.62"
    assert result["original_total"] == "4000.00"
    assert result["effective_date"] == date(2024, 1, 5)
    get.assert_called_once_with("https://api.frankfurter.dev/v1/2024-01-07",
                                params={"base": "TRY", "symbols": "EUR"},
                                timeout=(3, 6), allow_redirects=False)


def test_eur_order_needs_no_provider(monkeypatch):
    monkeypatch.setattr(frankfurter.requests, "get", Mock(side_effect=AssertionError))
    day = date(2024, 1, 7)
    assert frankfurter.euro_rate("EUR", day) == (day, Decimal(1))


@pytest.mark.parametrize("payload", [
    {}, {"base": "TRY", "date": "2024-01-09", "rates": {"EUR": 1}},
    {"base": "USD", "date": "2024-01-05", "rates": {"EUR": 1}},
    {"base": "TRY", "date": "2024-01-05", "rates": {"EUR": "NaN"}},
])
def test_broken_quotes_are_rejected(payload, monkeypatch):
    response = Mock()
    response.json.return_value = payload
    monkeypatch.setattr(frankfurter.requests, "get", Mock(return_value=response))
    with pytest.raises(frankfurter.RateUnavailable):
        frankfurter.euro_rate("TRY", date(2024, 1, 7))


def test_missing_total_has_no_valuation():
    db = Mock()
    db.get.return_value = SimpleNamespace(total=None, currency=None)
    with pytest.raises(HTTPException) as error:
        order_valuation(1, db)
    assert error.value.status_code == 409
