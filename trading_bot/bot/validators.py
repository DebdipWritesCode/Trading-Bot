from decimal import Decimal, InvalidOperation
import re


class ValidationError(ValueError):
    """Raised when CLI input cannot be converted into a valid order."""


_SYMBOL_RE = re.compile(r"^[A-Z0-9]{5,20}$")
_SIDES = {"BUY", "SELL"}
_ORDER_TYPE_ALIASES = {
    "MARKET": "MARKET",
    "LIMIT": "LIMIT",
    "STOP": "STOP_LIMIT",
    "STOP_LIMIT": "STOP_LIMIT",
}


def validate_symbol(value: str) -> str:
    symbol = _normalize_required(value, "symbol")
    if not _SYMBOL_RE.fullmatch(symbol):
        raise ValidationError(
            "symbol must contain only letters and numbers, e.g. BTCUSDT"
        )
    if not symbol.endswith("USDT"):
        raise ValidationError("symbol must be a USDT-M futures pair, e.g. BTCUSDT")
    return symbol


def validate_side(value: str) -> str:
    side = _normalize_required(value, "side")
    if side not in _SIDES:
        raise ValidationError("side must be BUY or SELL")
    return side


def validate_order_type(value: str) -> str:
    order_type = _normalize_required(value, "type").replace("-", "_")
    if order_type not in _ORDER_TYPE_ALIASES:
        raise ValidationError("type must be MARKET, LIMIT, or STOP_LIMIT")
    return _ORDER_TYPE_ALIASES[order_type]


def validate_quantity(value: str) -> Decimal:
    quantity = _parse_positive_decimal(value, "quantity")
    return quantity


def validate_price(value: str | None, order_type: str) -> Decimal | None:
    normalized_type = validate_order_type(order_type)
    if normalized_type == "MARKET":
        if value not in (None, ""):
            raise ValidationError("price is only valid for LIMIT or STOP_LIMIT orders")
        return None

    if value in (None, ""):
        raise ValidationError("price is required for LIMIT and STOP_LIMIT orders")
    return _parse_positive_decimal(value, "price")


def validate_stop_price(value: str | None, order_type: str) -> Decimal | None:
    normalized_type = validate_order_type(order_type)
    if normalized_type != "STOP_LIMIT":
        if value not in (None, ""):
            raise ValidationError("stop-price is only valid for STOP_LIMIT orders")
        return None

    if value in (None, ""):
        raise ValidationError("stop-price is required for STOP_LIMIT orders")
    return _parse_positive_decimal(value, "stop-price")


def _normalize_required(value: str | None, field_name: str) -> str:
    if value is None:
        raise ValidationError(f"{field_name} is required")
    normalized = str(value).strip().upper()
    if not normalized:
        raise ValidationError(f"{field_name} is required")
    return normalized


def _parse_positive_decimal(value: str | None, field_name: str) -> Decimal:
    if value is None or str(value).strip() == "":
        raise ValidationError(f"{field_name} is required")
    try:
        parsed = Decimal(str(value).strip())
    except InvalidOperation as exc:
        raise ValidationError(f"{field_name} must be a valid decimal number") from exc
    if parsed <= 0:
        raise ValidationError(f"{field_name} must be greater than zero")
    return parsed
