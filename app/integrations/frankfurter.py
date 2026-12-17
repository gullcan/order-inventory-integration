from datetime import date
from decimal import Decimal, InvalidOperation

import requests


class RateUnavailable(RuntimeError):
    pass


def euro_rate(currency: str, requested: date) -> tuple[date, Decimal]:
    if currency == "EUR":
        return requested, Decimal(1)
    try:
        response = requests.get(
            f"https://api.frankfurter.dev/v1/{requested.isoformat()}",
            params={"base": currency, "symbols": "EUR"},
            timeout=(3, 6),
            allow_redirects=False,
        )
        response.raise_for_status()
        quote = response.json(parse_float=Decimal)
        effective = date.fromisoformat(quote["date"])
        rate = Decimal(str(quote["rates"]["EUR"]))
        if quote["base"] != currency or effective > requested or not rate.is_finite() or rate <= 0:
            raise ValueError("Invalid historical quote")
        return effective, rate
    except (requests.RequestException, ValueError, KeyError, TypeError, InvalidOperation) as exc:
        raise RateUnavailable("Historical reference rate unavailable") from exc
