"""
client.py — Binance Futures Testnet API wrapper
Handles authentication, request signing, and HTTP communication.
"""

import hashlib
import hmac
import time
from urllib.parse import urlencode

import httpx

from logging_config import get_logger

logger = get_logger(__name__)

BASE_URL = "https://testnet.binancefuture.com"


class BinanceClient:
    """Thin, authenticated wrapper around the Binance Futures REST API."""

    def __init__(self, api_key: str, api_secret: str) -> None:
        if not api_key or not api_secret:
            raise ValueError("API key and secret must be non-empty strings.")
        self.api_key = api_key
        self.api_secret = api_secret
        self._http = httpx.Client(
            base_url=BASE_URL,
            headers={
                "X-MBX-APIKEY": self.api_key,
                "Content-Type": "application/x-www-form-urlencoded",
            },
            timeout=10.0,
        )

    # ------------------------------------------------------------------ #
    # Internal helpers                                                     #
    # ------------------------------------------------------------------ #

    def _sign(self, params: dict) -> dict:
        """Append a HMAC-SHA256 signature to params."""
        params["timestamp"] = int(time.time() * 1000)
        query_string = urlencode(params)
        signature = hmac.new(
            self.api_secret.encode(), query_string.encode(), hashlib.sha256
        ).hexdigest()
        params["signature"] = signature
        return params

    def _request(self, method: str, path: str, params: dict) -> dict:
        """Sign and dispatch a request; return parsed JSON or raise."""
        signed = self._sign(params)
        logger.debug("→ %s %s | params: %s", method.upper(), path, signed)

        try:
            if method == "GET":
                resp = self._http.get(path, params=signed)
            else:
                resp = self._http.post(path, data=signed)

            logger.debug("← %s | body: %s", resp.status_code, resp.text[:500])
            resp.raise_for_status()
            return resp.json()

        except httpx.HTTPStatusError as exc:
            body = exc.response.text
            logger.error("HTTP %s from Binance: %s", exc.response.status_code, body)
            raise BinanceAPIError(exc.response.status_code, body) from exc

        except httpx.RequestError as exc:
            logger.error("Network error: %s", exc)
            raise BinanceNetworkError(str(exc)) from exc

    # ------------------------------------------------------------------ #
    # Public API methods                                                   #
    # ------------------------------------------------------------------ #

    def place_order(self, **kwargs) -> dict:
        """POST /fapi/v1/order — place a futures order."""
        return self._request("POST", "/fapi/v1/order", dict(**kwargs))

    def get_exchange_info(self) -> dict:
        """GET /fapi/v1/exchangeInfo — fetch tradeable symbols."""
        return self._request("GET", "/fapi/v1/exchangeInfo", {})

    def close(self) -> None:
        self._http.close()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()


# ------------------------------------------------------------------ #
# Custom exceptions                                                    #
# ------------------------------------------------------------------ #

class BinanceAPIError(Exception):
    def __init__(self, status_code: int, message: str) -> None:
        self.status_code = status_code
        self.message = message
        super().__init__(f"[HTTP {status_code}] {message}")


class BinanceNetworkError(Exception):
    pass
