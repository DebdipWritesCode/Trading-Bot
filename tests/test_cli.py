import io
import os
import sys
import unittest

from trading_bot import cli


class FakeClient:
    def __init__(self):
        self.params = None

    def place_order(self, params):
        self.params = params
        return {
            "orderId": 987,
            "status": "NEW",
            "executedQty": "0.000",
            "avgPrice": "0.00",
        }


class CapturedOutput:
    def __enter__(self):
        self._old_stdout = sys.stdout
        self._old_stderr = sys.stderr
        self.stdout = io.StringIO()
        self.stderr = io.StringIO()
        sys.stdout = self.stdout
        sys.stderr = self.stderr
        return self

    def __exit__(self, exc_type, exc, tb):
        sys.stdout = self._old_stdout
        sys.stderr = self._old_stderr


class CliTests(unittest.TestCase):
    def test_cli_places_limit_order_and_prints_summary(self):
        clients = []

        def client_factory():
            client = FakeClient()
            clients.append(client)
            return client

        with CapturedOutput() as streams:
            exit_code = cli.main(
                [
                    "--symbol",
                    "btcusdt",
                    "--side",
                    "buy",
                    "--type",
                    "limit",
                    "--quantity",
                    "0.001",
                    "--price",
                    "65000",
                ],
                client_factory=client_factory,
            )

        self.assertEqual(exit_code, 0)
        self.assertEqual(
            clients[0].params,
            {
                "symbol": "BTCUSDT",
                "side": "BUY",
                "type": "LIMIT",
                "quantity": "0.001",
                "timeInForce": "GTC",
                "price": "65000",
            },
        )
        self.assertIn("Order Request Summary", streams.stdout.getvalue())
        self.assertIn("orderId: 987", streams.stdout.getvalue())
        self.assertIn("SUCCESS", streams.stdout.getvalue())

    def test_cli_places_stop_limit_order_from_interactive_prompts(self):
        clients = []
        inputs = iter([
            "BTCUSDT",
            "9",
            "2",
            "3",
            "0.002",
            "63000",
            "64000",
        ])

        def client_factory():
            client = FakeClient()
            clients.append(client)
            return client

        with CapturedOutput() as streams:
            exit_code = cli.main(
                ["--interactive"],
                client_factory=client_factory,
                input_func=lambda _prompt: next(inputs),
            )

        self.assertEqual(exit_code, 0)
        self.assertEqual(
            clients[0].params,
            {
                "symbol": "BTCUSDT",
                "side": "SELL",
                "type": "STOP",
                "quantity": "0.002",
                "timeInForce": "GTC",
                "price": "63000",
                "stopPrice": "64000",
            },
        )
        self.assertIn("Interactive order entry", streams.stdout.getvalue())
        self.assertIn("Invalid selection", streams.stdout.getvalue())
        self.assertIn("STOP_LIMIT", streams.stdout.getvalue())

    def test_cli_rejects_limit_order_without_price(self):
        with CapturedOutput() as streams:
            exit_code = cli.main(
                [
                    "--symbol",
                    "BTCUSDT",
                    "--side",
                    "BUY",
                    "--type",
                    "LIMIT",
                    "--quantity",
                    "0.001",
                ],
                client_factory=lambda: FakeClient(),
            )

        self.assertEqual(exit_code, 2)
        self.assertIn("price is required", streams.stderr.getvalue())

    def test_client_from_env_loads_dotenv_file_before_reading_credentials(self):
        old_key = os.environ.pop("BINANCE_API_KEY", None)
        old_secret = os.environ.pop("BINANCE_API_SECRET", None)
        old_loader = getattr(cli, "load_dotenv", None)
        calls = []

        def fake_load_dotenv(dotenv_path=None):
            calls.append(dotenv_path)
            os.environ["BINANCE_API_KEY"] = "dotenv-key"
            os.environ["BINANCE_API_SECRET"] = "dotenv-secret"

        cli.load_dotenv = fake_load_dotenv

        try:
            client = cli.client_from_env(
                "https://example.test",
                env_file=".env.test",
            )
        finally:
            if old_key is not None:
                os.environ["BINANCE_API_KEY"] = old_key
            else:
                os.environ.pop("BINANCE_API_KEY", None)
            if old_secret is not None:
                os.environ["BINANCE_API_SECRET"] = old_secret
            else:
                os.environ.pop("BINANCE_API_SECRET", None)
            if old_loader is not None:
                cli.load_dotenv = old_loader
            else:
                delattr(cli, "load_dotenv")

        self.assertEqual(calls, [".env.test"])
        self.assertEqual(client.api_key, "dotenv-key")
        self.assertEqual(client.api_secret, "dotenv-secret")


if __name__ == "__main__":
    unittest.main()
