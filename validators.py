"""
validators.py — Input validation with clear, user-facing error messages.
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Optional

VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP_LIMIT"}


class ValidationError(Exception):
    """Raised when user-supplied input fails validation."""


def validate_symbol(symbol: str) -> str:
    s = symbol.strip().upper()
    if not s:
        raise ValidationError("Symbol cannot be empty. Example: BTCUSDT")
    if len(s) < 3 or not s.isalnum():
        raise ValidationError(
            f"Symbol '{s}' looks invalid. Use an alphanumeric pair like BTCUSDT."
        )
    return s


def validate_side(side: str) -> str:
    s = side.strip().upper()
    if s not in VALID_SIDES:
        raise ValidationError(
            f"Side '{side}' is not valid. Choose from: {', '.join(sorted(VALID_SIDES))}"
        )
    return s


def validate_order_type(order_type: str) -> str:
    t = order_type.strip().upper()
    if t not in VALID_ORDER_TYPES:
        raise ValidationError(
            f"Order type '{order_type}' is not valid. "
            f"Choose from: {', '.join(sorted(VALID_ORDER_TYPES))}"
        )
    return t


def validate_quantity(quantity: str | float) -> str:
    try:
        d = Decimal(str(quantity))
    except InvalidOperation:
        raise ValidationError(f"Quantity '{quantity}' is not a valid number.")
    if d <= 0:
        raise ValidationError(f"Quantity must be > 0. Got: {quantity}")
    return format(d.normalize(), "f")


def validate_price(price: Optional[str | float], order_type: str) -> Optional[str]:
    """Price is required for LIMIT and STOP_LIMIT, forbidden for MARKET."""
    if order_type == "MARKET":
        if price is not None:
            raise ValidationError(
                "Price should not be provided for MARKET orders (it is ignored by the exchange)."
            )
        return None

    if price is None:
        raise ValidationError(
            f"Price is required for {order_type} orders. Use --price <value>."
        )
    try:
        d = Decimal(str(price))
    except InvalidOperation:
        raise ValidationError(f"Price '{price}' is not a valid number.")
    if d <= 0:
        raise ValidationError(f"Price must be > 0. Got: {price}")
    return format(d.normalize(), "f")


def validate_stop_price(
    stop_price: Optional[str | float], order_type: str
) -> Optional[str]:
    """Stop price is required only for STOP_LIMIT orders."""
    if order_type != "STOP_LIMIT":
        return None
    if stop_price is None:
        raise ValidationError(
            "Stop price is required for STOP_LIMIT orders. Use --stop-price <value>."
        )
    try:
        d = Decimal(str(stop_price))
    except InvalidOperation:
        raise ValidationError(f"Stop price '{stop_price}' is not a valid number.")
    if d <= 0:
        raise ValidationError(f"Stop price must be > 0. Got: {stop_price}")
    return format(d.normalize(), "f")
