from __future__ import annotations

import hashlib
import hmac
import logging
import time
from typing import Any, Callable, Mapping
from urllib.parse import urlencode

import requests


DEFAULT_BASE_URL = "https://testnet.binancefuture.com"


class BinanceAPIError(RuntimeError):
    """Raised when Binance returns a non-2xx response."""


class NetworkError(RuntimeError):
    """Raised when the request cannot reach Binance."""


class BinanceFuturesClient:
    def __init__(
        self,
        api_key: str,
        api_secret: str,
        base_url: str = DEFAULT_BASE_URL,
        session: Any | None = None,
        timeout: int = 10,
        recv_window: int = 5000,
        time_provider: Callable[[], int] | None = None,
        logger: logging.Logger | None = None,
    ) -> None:
        self.api_key = api_key
        self.api_secret = api_secret
        self.base_url = base_url.rstrip("/")
        self.session = session or requests.Session()
        self.timeout = timeout
        self.recv_window = recv_window
        self.time_provider = time_provider or (lambda: int(time.time() * 1000))
        self.logger = logger or logging.getLogger("trading_bot")

    def place_order(self, params: Mapping[str, str]) -> dict[str, Any]:
        return self._signed_request("POST", "/fapi/v1/order", params)

    def _signed_request(
        self, method: str, path: str, params: Mapping[str, str]
    ) -> dict[str, Any]:
        payload = dict(params)
        payload["timestamp"] = self.time_provider()
        payload["recvWindow"] = self.recv_window
        payload["signature"] = self._sign(payload)

        url = f"{self.base_url}{path}"
        headers = {"X-MBX-APIKEY": self.api_key}

        self.logger.info(
            "request method=%s url=%s params=%s",
            method,
            url,
            _redact_signature(payload),
        )

        try:
            response = self.session.request(
                method=method,
                url=url,
                params=payload,
                headers=headers,
                timeout=self.timeout,
            )
        except Exception as exc:
            self.logger.exception("network_error method=%s url=%s", method, url)
            raise NetworkError(str(exc)) from exc

        response_payload = self._decode_json(response)
        self.logger.info(
            "response status_code=%s body=%s", response.status_code, response_payload
        )

        if response.status_code >= 400:
            message = response_payload.get("msg") or getattr(response, "text", "")
            code = response_payload.get("code")
            raise BinanceAPIError(f"Binance API error {code}: {message}")

        return response_payload

    def _sign(self, payload: Mapping[str, Any]) -> str:
        query_string = urlencode(payload)
        return hmac.new(
            self.api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()

    def _decode_json(self, response: Any) -> dict[str, Any]:
        try:
            payload = response.json()
        except ValueError as exc:
            self.logger.error(
                "invalid_json status_code=%s body=%s",
                getattr(response, "status_code", "unknown"),
                getattr(response, "text", ""),
            )
            raise BinanceAPIError("Binance returned a non-JSON response") from exc

        if not isinstance(payload, dict):
            raise BinanceAPIError("Binance returned an unexpected response shape")
        return payload


def _redact_signature(payload: Mapping[str, Any]) -> dict[str, Any]:
    redacted = dict(payload)
    if "signature" in redacted:
        redacted["signature"] = "***"
    return redacted

