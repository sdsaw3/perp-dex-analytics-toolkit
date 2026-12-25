"""Input validation and JSON transport shared by the commands."""

import json
import urllib.request
from decimal import Decimal, InvalidOperation
from http.client import HTTPException
from urllib.error import HTTPError


def number(value) -> Decimal:
    """Parse a finite decimal in a range suitable for USD and rate arithmetic."""
    try:
        n = Decimal(str(value))
    except InvalidOperation:
        raise ValueError("expected a decimal number") from None
    if not n.is_finite() or not -30 <= n.adjusted() <= 30:
        raise ValueError("expected a finite number within range")
    return n


def nonnegative(value) -> Decimal:
    n = number(value)
    if n < 0:
        raise ValueError("expected a non-negative number")
    return n


def positive(value) -> Decimal:
    n = number(value)
    if n <= 0:
        raise ValueError("expected a positive number")
    return n


def print_json(data):
    print(json.dumps(data, default=float, allow_nan=False, indent=2))


class DataError(Exception):
    """A public data source was unreachable or returned an invalid response."""


def fetch_json(request, timeout=10, *, notification=False):
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            if notification:
                return None
            return json.load(response, parse_float=Decimal)
    except HTTPError as exc:
        raise DataError(f"HTTP {exc.code}") from None
    except TimeoutError:
        raise DataError("request timed out") from None
    except (OSError, HTTPException):
        raise DataError("network request failed") from None
    except ValueError:
        raise DataError("invalid JSON response") from None
