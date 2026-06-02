from dataclasses import dataclass
from decimal import Decimal
from typing import Optional


@dataclass(frozen=True)
class OrderRequest:
    symbol: str
    side: str
    order_type: str
    quantity: Decimal
    price: Optional[Decimal] = None
    stop_price: Optional[Decimal] = None


def build_order_params(order: OrderRequest) -> dict[str, str]:
    params = {
        "symbol": order.symbol,
        "side": order.side,
        "type": _binance_order_type(order.order_type),
        "quantity": _decimal_to_string(order.quantity),
    }

    if order.order_type in {"LIMIT", "STOP_LIMIT"}:
        params["timeInForce"] = "GTC"
        if order.price is not None:
            params["price"] = _decimal_to_string(order.price)

    if order.order_type == "STOP_LIMIT" and order.stop_price is not None:
        params["stopPrice"] = _decimal_to_string(order.stop_price)

    return params


def _binance_order_type(order_type: str) -> str:
    if order_type == "STOP_LIMIT":
        return "STOP"
    return order_type


def _decimal_to_string(value: Decimal) -> str:
    return format(value, "f")
