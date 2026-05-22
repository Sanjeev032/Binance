from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import Optional
import os

from client import BinanceClient, BinanceAPIError, BinanceNetworkError
from orders import OrderRequest, place_order
from validators import (
    ValidationError,
    validate_symbol,
    validate_side,
    validate_order_type,
    validate_quantity,
    validate_price,
    validate_stop_price,
)

app = FastAPI()

class OrderPayload(BaseModel):
    symbol: str
    side: str
    order_type: str
    quantity: str
    price: Optional[str] = None
    stop_price: Optional[str] = None

@app.post("/api/order")
def create_order(payload: OrderPayload):
    try:
        sym = validate_symbol(payload.symbol)
        sd = validate_side(payload.side)
        otype = validate_order_type(payload.order_type)
        qty = validate_quantity(payload.quantity)
        prc = validate_price(payload.price, otype)
        sprc = validate_stop_price(payload.stop_price, otype)
    except ValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    req = OrderRequest(
        symbol=sym,
        side=sd,
        order_type=otype,
        quantity=qty,
        price=prc,
        stop_price=sprc,
    )

    from dotenv import load_dotenv
    load_dotenv()

    api_key = os.getenv("BINANCE_TESTNET_API_KEY", "").strip()
    api_secret = os.getenv("BINANCE_TESTNET_API_SECRET", "").strip()

    if not api_key or not api_secret:
        raise HTTPException(status_code=500, detail="API credentials not found in .env")

    try:
        with BinanceClient(api_key, api_secret) as client:
            result = place_order(client, req)
            return {
                "success": True,
                "order_id": result.order_id,
                "status": result.status,
                "executed_qty": result.executed_qty,
                "avg_price": result.avg_price,
            }
    except BinanceAPIError as exc:
        raise HTTPException(status_code=exc.status_code, detail=f"Binance API error: {exc.message}")
    except BinanceNetworkError as exc:
        raise HTTPException(status_code=503, detail=f"Network error: {exc}")
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Unexpected error: {exc}")

app.mount("/", StaticFiles(directory="static", html=True), name="static")
