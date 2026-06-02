import hashlib
import hmac
import unittest
from urllib.parse import urlencode

from trading_bot.bot.client import BinanceAPIError, BinanceFuturesClient, NetworkError


class FakeResponse:
    def __init__(self, status_code, payload, text=None):
        self.status_code = status_code
        self._payload = payload
        self.text = text if text is not None else str(payload)

    def json(self):
        return self._payload


class FakeSession:
    def __init__(self, response=None, error=None):
        self.response = response
        self.error = error
        self.calls = []

    def request(self, **kwargs):
        self.calls.append(kwargs)
        if self.error is not None:
            raise self.error
        return self.response


class ClientTests(unittest.TestCase):
    def test_place_order_signs_request_and_sends_api_key_header(self):
        session = FakeSession(
            FakeResponse(
                200,
                {
                    "orderId": 123,
                    "status": "NEW",
                    "executedQty": "0.000",
                    "avgPrice": "0.00",
                },
            )
        )
        client = BinanceFuturesClient(
            api_key="key",
            api_secret="secret",
            base_url="https://example.test",
            session=session,
            time_provider=lambda: 1710000000000,
        )

        response = client.place_order(
            {
                "symbol": "BTCUSDT",
                "side": "BUY",
                "type": "MARKET",
                "quantity": "0.001",
            }
        )

        self.assertEqual(response["orderId"], 123)
        call = session.calls[0]
        self.assertEqual(call["method"], "POST")
        self.assertEqual(call["url"], "https://example.test/fapi/v1/order")
        self.assertEqual(call["headers"], {"X-MBX-APIKEY": "key"})
        self.assertEqual(call["timeout"], 10)

        expected_unsigned = {
            "symbol": "BTCUSDT",
            "side": "BUY",
            "type": "MARKET",
            "quantity": "0.001",
            "timestamp": 1710000000000,
            "recvWindow": 5000,
        }
        encoded = urlencode(expected_unsigned)
        expected_signature = hmac.new(
            b"secret", encoded.encode("utf-8"), hashlib.sha256
        ).hexdigest()

        self.assertEqual(
            call["params"],
            {
                **expected_unsigned,
                "signature": expected_signature,
            },
        )

    def test_place_order_raises_api_error_for_binance_error_payload(self):
        session = FakeSession(
            FakeResponse(400, {"code": -2019, "msg": "Margin is insufficient."})
        )
        client = BinanceFuturesClient(
            api_key="key",
            api_secret="secret",
            base_url="https://example.test",
            session=session,
            time_provider=lambda: 1710000000000,
        )

        with self.assertRaisesRegex(BinanceAPIError, "Margin is insufficient"):
            client.place_order({"symbol": "BTCUSDT", "side": "BUY", "type": "MARKET"})

    def test_place_order_wraps_network_failures(self):
        session = FakeSession(error=TimeoutError("request timed out"))
        client = BinanceFuturesClient(
            api_key="key",
            api_secret="secret",
            base_url="https://example.test",
            session=session,
            time_provider=lambda: 1710000000000,
        )

        with self.assertRaisesRegex(NetworkError, "request timed out"):
            client.place_order({"symbol": "BTCUSDT", "side": "BUY", "type": "MARKET"})


if __name__ == "__main__":
    unittest.main()
