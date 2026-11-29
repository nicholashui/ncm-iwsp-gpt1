"""Offline arithmetic and unit conversion.

This is a restricted expression grammar. It does not evaluate Python and it
does not use the network.
"""

from __future__ import annotations

import re
from decimal import Decimal, DivisionByZero, InvalidOperation

_UNIT_ALIASES = {
    "km": "km",
    "kilometer": "km",
    "kilometers": "km",
    "mi": "mi",
    "mile": "mi",
    "miles": "mi",
    "m": "m",
    "meter": "m",
    "meters": "m",
    "ft": "ft",
    "foot": "ft",
    "feet": "ft",
    "kg": "kg",
    "kilogram": "kg",
    "kilograms": "kg",
    "lb": "lb",
    "lbs": "lb",
    "pound": "lb",
    "pounds": "lb",
    "c": "c",
    "celsius": "c",
    "f": "f",
    "fahrenheit": "f",
}
_DISPLAY = {
    "km": "km",
    "mi": "miles",
    "m": "m",
    "ft": "feet",
    "kg": "kg",
    "lb": "pounds",
    "c": "celsius",
    "f": "fahrenheit",
}
_FACTORS = {
    ("km", "mi"): Decimal("0.621371"),
    ("mi", "km"): Decimal("1.609344"),
    ("m", "ft"): Decimal("3.28084"),
    ("ft", "m"): Decimal("0.3048"),
    ("kg", "lb"): Decimal("2.2046226218"),
    ("lb", "kg"): Decimal("0.45359237"),
}
_CONVERSION = re.compile(
    r"^(\d+(?:\.\d+)?)\s*([A-Za-z]+)\s+to\s+([A-Za-z]+)$",
    re.IGNORECASE,
)
_PERCENT = re.compile(
    r"^(\d+(?:\.\d+)?)\s*%\s*of\s*(\d+(?:\.\d+)?)$",
    re.IGNORECASE,
)


class CalculatorError(ValueError):
    """The expression is not a supported calculation."""


def format_decimal(value: Decimal) -> str:
    """Plain decimal text without binary-float noise."""
    if not isinstance(value, Decimal):
        value = Decimal(value)
    if value == value.to_integral():
        return str(value.to_integral())
    text = format(value, "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text or "0"


def _alias(name: str) -> str:
    key = (name or "").strip().lower()
    if key not in _UNIT_ALIASES:
        raise CalculatorError("unknown unit")
    return _UNIT_ALIASES[key]


def _convert(amount: Decimal, src_name: str, dst_name: str) -> tuple[Decimal, str, str, str]:
    src = _alias(src_name)
    dst = _alias(dst_name)
    src_display = _DISPLAY[src]
    dst_display = _DISPLAY[dst]
    if src == dst:
        return amount, src_display, dst_display, "%s %s to %s" % (format_decimal(amount), src_display, dst_display)
    if src == "c" and dst == "f":
        value = amount * Decimal(9) / Decimal(5) + Decimal(32)
    elif src == "f" and dst == "c":
        value = (amount - Decimal(32)) * Decimal(5) / Decimal(9)
    elif (src, dst) in _FACTORS:
        value = amount * _FACTORS[(src, dst)]
    else:
        raise CalculatorError("unsupported conversion")
    shown = "%s %s to %s" % (format_decimal(amount), src_display, dst_display)
    return value, src_display, dst_display, shown


def _parse_arith(expression: str) -> Decimal:
    compact = "".join(expression.split())
    if not compact or re.fullmatch(r"[0-9.+\-*/()]+", compact) is None:
        raise CalculatorError("could not parse")
    pos = 0

    def parse_expr() -> Decimal:
        nonlocal pos
        left = parse_term()
        while pos < len(compact) and compact[pos] in "+-":
            op = compact[pos]
            pos += 1
            right = parse_term()
            left = left + right if op == "+" else left - right
        return left

    def parse_term() -> Decimal:
        nonlocal pos
        left = parse_factor()
        while pos < len(compact) and compact[pos] in "*/":
            op = compact[pos]
            pos += 1
            right = parse_factor()
            if op == "*":
                left = left * right
                continue
            if right == 0:
                raise CalculatorError("division by zero")
            try:
                left = left / right
            except (DivisionByZero, InvalidOperation, ZeroDivisionError) as exc:
                raise CalculatorError("division by zero") from exc
        return left

    def parse_factor() -> Decimal:
        nonlocal pos
        if pos < len(compact) and compact[pos] == "+":
            pos += 1
            return parse_factor()
        if pos < len(compact) and compact[pos] == "-":
            pos += 1
            return -parse_factor()
        if pos < len(compact) and compact[pos] == "(":
            pos += 1
            value = parse_expr()
            if pos >= len(compact) or compact[pos] != ")":
                raise CalculatorError("could not parse")
            pos += 1
            return value
        start = pos
        while pos < len(compact) and (compact[pos].isdigit() or compact[pos] == "."):
            pos += 1
        token = compact[start:pos]
        if not token or token.count(".") > 1:
            raise CalculatorError("could not parse")
        try:
            return Decimal(token)
        except InvalidOperation as exc:
            raise CalculatorError("could not parse") from exc

    value = parse_expr()
    if pos != len(compact):
        raise CalculatorError("could not parse")
    return value


def evaluate_expression(expression: str) -> dict:
    """Evaluate one arithmetic expression or unit conversion."""
    cleaned = " ".join((expression or "").split()).strip()
    if not cleaned:
        return {"status": "error", "expression": "", "error": "could not parse"}
    try:
        percent = _PERCENT.fullmatch(cleaned)
        if percent:
            left = Decimal(percent.group(1))
            right = Decimal(percent.group(2))
            value = (left / Decimal(100)) * right
            shown = "%s%% of %s" % (format_decimal(left), format_decimal(right))
            return {"status": "ok", "expression": shown, "value": format_decimal(value)}
        conversion = _CONVERSION.fullmatch(cleaned)
        if conversion:
            amount = Decimal(conversion.group(1))
            value, _src, _dst, shown = _convert(amount, conversion.group(2), conversion.group(3))
            return {"status": "ok", "expression": shown, "value": format_decimal(value)}
        value = _parse_arith(cleaned)
        return {"status": "ok", "expression": cleaned, "value": format_decimal(value)}
    except CalculatorError as exc:
        return {"status": "error", "expression": cleaned, "error": str(exc)}
