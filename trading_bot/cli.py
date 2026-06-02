from __future__ import annotations

import argparse
import os
import sys
from typing import Callable, Sequence

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover - installed when requirements.txt is used
    load_dotenv = None

from trading_bot.bot.client import (
    DEFAULT_BASE_URL,
    BinanceAPIError,
    BinanceFuturesClient,
    NetworkError,
)
from trading_bot.bot.logging_config import configure_logging
from trading_bot.bot.orders import OrderRequest, build_order_params
from trading_bot.bot.validators import (
    ValidationError,
    validate_order_type,
    validate_price,
    validate_quantity,
    validate_side,
    validate_stop_price,
    validate_symbol,
)

InputFunc = Callable[[str], str]


def main(
    argv: Sequence[str] | None = None,
    client_factory: Callable[[], BinanceFuturesClient] | None = None,
    input_func: InputFunc = input,
) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    logger = configure_logging(args.log_file)

    if args.interactive:
        collect_interactive_args(args, input_func=input_func)

    try:
        order_type = validate_order_type(args.order_type)
        order_request = OrderRequest(
            symbol=validate_symbol(args.symbol),
            side=validate_side(args.side),
            order_type=order_type,
            quantity=validate_quantity(args.quantity),
            price=validate_price(args.price, order_type),
            stop_price=validate_stop_price(args.stop_price, order_type),
        )
        order_params = build_order_params(order_request)
    except ValidationError as exc:
        print(f"Input error: {exc}", file=sys.stderr)
        logger.error("input_error message=%s", exc)
        return 2

    print_order_summary(order_params)
    logger.info("order_summary params=%s", order_params)

    if args.dry_run:
        response = _dry_run_response(order_params)
        logger.info("dry_run_response body=%s", response)
        print_order_response(response)
        print("SUCCESS: dry run completed; no order was sent.")
        return 0

    try:
        client = (
            client_factory()
            if client_factory
            else client_from_env(args.base_url, env_file=args.env_file)
        )
        response = client.place_order(order_params)
    except (BinanceAPIError, NetworkError, OSError) as exc:
        logger.exception("order_failed message=%s", exc)
        print(f"FAILURE: {exc}", file=sys.stderr)
        return 1

    print_order_response(response)
    print("SUCCESS: order placed on Binance Futures Testnet.")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Place MARKET, LIMIT, and STOP_LIMIT orders on Binance USDT-M "
            "Futures Testnet."
        )
    )
    parser.add_argument(
        "--symbol",
        help="USDT-M symbol, e.g. BTCUSDT; required unless --interactive is used",
    )
    parser.add_argument(
        "--side",
        help="BUY or SELL; required unless --interactive is used",
    )
    parser.add_argument(
        "--type",
        dest="order_type",
        help="MARKET, LIMIT, or STOP_LIMIT; required unless --interactive is used",
    )
    parser.add_argument(
        "--quantity",
        help="Order quantity; required unless --interactive is used",
    )
    parser.add_argument(
        "--price",
        help="Limit price; required for LIMIT and STOP_LIMIT orders",
    )
    parser.add_argument(
        "--stop-price",
        dest="stop_price",
        help="Trigger price; required for STOP_LIMIT orders",
    )
    parser.add_argument(
        "--interactive",
        action="store_true",
        help="Prompt for order details with menus and validation messages",
    )
    parser.add_argument(
        "--base-url",
        default=os.getenv("BINANCE_BASE_URL", DEFAULT_BASE_URL),
        help="Binance Futures Testnet base URL",
    )
    parser.add_argument(
        "--env-file",
        default=".env",
        help="Path to a dotenv file containing Binance credentials",
    )
    parser.add_argument(
        "--log-file",
        default="logs/trading_bot.log",
        help="Path for request, response, and error logs",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate and log the order without sending it to Binance",
    )
    return parser


def collect_interactive_args(args: argparse.Namespace, input_func: InputFunc = input) -> None:
    print("Interactive order entry")
    print("Leave no required field blank; use Ctrl+C to cancel.\n")

    if not args.symbol:
        args.symbol = _prompt_text("Symbol, e.g. BTCUSDT", input_func)
    if not args.side:
        args.side = _prompt_menu("Side", ["BUY", "SELL"], input_func)
    if not args.order_type:
        args.order_type = _prompt_menu(
            "Order type",
            ["MARKET", "LIMIT", "STOP_LIMIT"],
            input_func,
        )
    if not args.quantity:
        args.quantity = _prompt_text("Quantity", input_func)

    order_type = validate_order_type(args.order_type)
    if order_type in {"LIMIT", "STOP_LIMIT"} and not args.price:
        args.price = _prompt_text("Limit price", input_func)
    if order_type == "STOP_LIMIT" and not args.stop_price:
        args.stop_price = _prompt_text("Stop price", input_func)


def _prompt_text(label: str, input_func: InputFunc) -> str:
    print(label)
    return input_func("> ").strip()


def _prompt_menu(title: str, options: list[str], input_func: InputFunc) -> str:
    aliases = {option: option for option in options}
    aliases.update({option.replace("_", "-"): option for option in options})

    while True:
        print(title)
        for index, option in enumerate(options, start=1):
            print(f"{index}. {option}")
        choice = input_func("> ").strip().upper().replace("-", "_")

        if choice.isdigit():
            index = int(choice) - 1
            if 0 <= index < len(options):
                return options[index]
        if choice in aliases:
            return aliases[choice]

        choices = ", ".join(options)
        print(f"Invalid selection. Choose one of: {choices}")


def client_from_env(base_url: str, env_file: str = ".env") -> BinanceFuturesClient:
    if load_dotenv is not None:
        load_dotenv(dotenv_path=env_file)

    api_key = os.getenv("BINANCE_API_KEY")
    api_secret = os.getenv("BINANCE_API_SECRET")
    if not api_key or not api_secret:
        raise OSError(
            "BINANCE_API_KEY and BINANCE_API_SECRET must be set for live testnet orders"
        )
    return BinanceFuturesClient(
        api_key=api_key,
        api_secret=api_secret,
        base_url=base_url,
    )


def print_order_summary(params: dict[str, str]) -> None:
    print("Order Request Summary")
    for key in ("symbol", "side", "type", "quantity", "timeInForce", "price", "stopPrice"):
        if key in params:
            print(f"{key}: {params[key]}")
    print()


def print_order_response(response: dict[str, object]) -> None:
    print("Order Response Details")
    for key in ("orderId", "status", "executedQty", "avgPrice"):
        value = response.get(key, "N/A")
        print(f"{key}: {value}")


def _dry_run_response(params: dict[str, str]) -> dict[str, object]:
    status = "FILLED" if params["type"] == "MARKET" else "NEW"
    executed_qty = params["quantity"] if params["type"] == "MARKET" else "0"
    avg_price = params.get("price", "0.00") if params["type"] == "MARKET" else "0.00"
    return {
        "orderId": "DRY-RUN",
        "status": status,
        "executedQty": executed_qty,
        "avgPrice": avg_price,
    }


if __name__ == "__main__":
    raise SystemExit(main())
