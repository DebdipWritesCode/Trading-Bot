from decimal import Decimal
import unittest

from trading_bot.bot.orders import OrderRequest, build_order_params


class OrderTests(unittest.TestCase):
    def test_market_order_params_match_binance_required_fields(self):
        request = OrderRequest(
            symbol="BTCUSDT",
            side="BUY",
            order_type="MARKET",
            quantity=Decimal("0.001"),
        )

        self.assertEqual(
            build_order_params(request),
            {
                "symbol": "BTCUSDT",
                "side": "BUY",
                "type": "MARKET",
                "quantity": "0.001",
            },
        )

    def test_limit_order_params_include_gtc_time_in_force_and_price(self):
        request = OrderRequest(
            symbol="ETHUSDT",
            side="SELL",
            order_type="LIMIT",
            quantity=Decimal("0.25"),
            price=Decimal("3500.10"),
        )

        self.assertEqual(
            build_order_params(request),
            {
                "symbol": "ETHUSDT",
                "side": "SELL",
                "type": "LIMIT",
                "quantity": "0.25",
                "timeInForce": "GTC",
                "price": "3500.10",
            },
        )

    def test_stop_limit_order_params_use_binance_stop_type_price_and_stop_price(self):
        request = OrderRequest(
            symbol="BTCUSDT",
            side="SELL",
            order_type="STOP_LIMIT",
            quantity=Decimal("0.002"),
            price=Decimal("63000"),
            stop_price=Decimal("64000"),
        )

        self.assertEqual(
            build_order_params(request),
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


if __name__ == "__main__":
    unittest.main()
