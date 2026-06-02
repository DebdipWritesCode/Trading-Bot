from decimal import Decimal
import unittest

from trading_bot.bot.validators import (
    ValidationError,
    validate_order_type,
    validate_price,
    validate_quantity,
    validate_side,
    validate_stop_price,
    validate_symbol,
)


class ValidatorTests(unittest.TestCase):
    def test_symbol_is_normalized_to_uppercase_without_surrounding_space(self):
        self.assertEqual(validate_symbol(" btcusdt "), "BTCUSDT")

    def test_symbol_rejects_invalid_characters(self):
        with self.assertRaisesRegex(ValidationError, "symbol"):
            validate_symbol("BTC/USDT")

    def test_side_accepts_buy_and_sell_case_insensitively(self):
        self.assertEqual(validate_side("buy"), "BUY")
        self.assertEqual(validate_side("SELL"), "SELL")

    def test_side_rejects_unknown_values(self):
        with self.assertRaisesRegex(ValidationError, "side"):
            validate_side("HOLD")

    def test_order_type_accepts_market_limit_and_stop_limit_case_insensitively(self):
        self.assertEqual(validate_order_type("market"), "MARKET")
        self.assertEqual(validate_order_type("LIMIT"), "LIMIT")
        self.assertEqual(validate_order_type("stop-limit"), "STOP_LIMIT")
        self.assertEqual(validate_order_type("STOP"), "STOP_LIMIT")

    def test_order_type_rejects_unknown_values(self):
        with self.assertRaisesRegex(ValidationError, "type"):
            validate_order_type("TWAP")

    def test_quantity_must_be_positive_decimal(self):
        self.assertEqual(validate_quantity("0.001"), Decimal("0.001"))

        with self.assertRaisesRegex(ValidationError, "quantity"):
            validate_quantity("0")

    def test_limit_price_is_required_and_positive(self):
        self.assertEqual(validate_price("65000.50", "LIMIT"), Decimal("65000.50"))

        with self.assertRaisesRegex(ValidationError, "price is required"):
            validate_price(None, "LIMIT")

        with self.assertRaisesRegex(ValidationError, "price"):
            validate_price("-1", "LIMIT")

    def test_market_price_must_be_absent(self):
        self.assertIsNone(validate_price(None, "MARKET"))

        with self.assertRaisesRegex(ValidationError, "price is only valid"):
            validate_price("65000", "MARKET")

    def test_stop_limit_requires_price_and_stop_price(self):
        self.assertEqual(validate_price("65000", "STOP_LIMIT"), Decimal("65000"))
        self.assertEqual(
            validate_stop_price("64000", "STOP_LIMIT"),
            Decimal("64000"),
        )

        with self.assertRaisesRegex(ValidationError, "stop-price is required"):
            validate_stop_price(None, "STOP_LIMIT")

    def test_stop_price_must_be_absent_for_non_stop_limit_orders(self):
        self.assertIsNone(validate_stop_price(None, "LIMIT"))

        with self.assertRaisesRegex(ValidationError, "stop-price is only valid"):
            validate_stop_price("64000", "LIMIT")


if __name__ == "__main__":
    unittest.main()
