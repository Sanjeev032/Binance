"""
orders.py — Order construction and execution against the Binance Futures API.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from client import BinanceClient
from logging_config import get_logger

logger = get_logger(__name__)


@dataclass
class OrderRequest:
    symbol: str
    side: str
    order_type: str          # MARKET | LIMIT | STOP_LIMIT
    quantity: str
    price: Optional[str] = None
    stop_price: Optional[str] = None
    time_in_force: str = "GTC"

    def to_api_params(self) -> dict:
        """Convert to Binance API parameter dict."""
        params: dict = {
            "symbol": self.symbol,
            "side": self.side,
            "quantity": self.quantity,
        }

        if self.order_type == "MARKET":
            params["type"] = "MARKET"

        elif self.order_type == "LIMIT":
            params["type"] = "LIMIT"
            params["price"] = self.price
            params["timeInForce"] = self.time_in_force

        elif self.order_type == "STOP_LIMIT":
            params["type"] = "STOP"
            params["price"] = self.price
            params["stopPrice"] = self.stop_price
            params["timeInForce"] = self.time_in_force

        return params


@dataclass
class OrderResult:
    order_id: int
    symbol: str
    side: str
    order_type: str
    status: str
    executed_qty: str
    avg_price: Optional[str]
    raw: dict = field(repr=False)

    @classmethod
    def from_response(cls, data: dict) -> "OrderResult":
        avg = data.get("avgPrice") or data.get("price")
        # Binance returns "0" for unfilled limit orders; treat as N/A
        avg_display = avg if avg and avg != "0" and avg != "0.00000" else None
        return cls(
            order_id=data["orderId"],
            symbol=data["symbol"],
            side=data["side"],
            order_type=data["type"],
            status=data["status"],
            executed_qty=data.get("executedQty", "0"),
            avg_price=avg_display,
            raw=data,
        )


def place_order(client: BinanceClient, request: OrderRequest) -> OrderResult:
    """Execute an order and return a structured result."""
    params = request.to_api_params()
    logger.info(
        "Placing %s %s order | symbol=%s qty=%s price=%s",
        request.side,
        request.order_type,
        request.symbol,
        request.quantity,
        request.price or "MARKET",
    )

    response = client.place_order(**params)

    logger.info(
        "Order accepted | id=%s status=%s executedQty=%s",
        response.get("orderId"),
        response.get("status"),
        response.get("executedQty"),
    )

    return OrderResult.from_response(response)
