"""Offline calculator: exact decimal text, no Python eval."""

from ncm_iwsp_gpt1.tools.calculator import evaluate_expression


def test_arithmetic_and_percent_are_exact():
    assert evaluate_expression("2 + 2")["value"] == "4"
    assert evaluate_expression("(2 + 3) * 4")["value"] == "20"
    assert evaluate_expression("15% of 80")["value"] == "12"
    assert evaluate_expression("20 / 4")["value"] == "5"


def test_units_and_errors():
    miles = evaluate_expression("10 km to miles")
    assert miles["status"] == "ok"
    assert miles["value"] == "6.21371"
    assert evaluate_expression("100 celsius to fahrenheit")["value"] == "212"
    assert evaluate_expression("1 / 0")["error"] == "division by zero"
    assert evaluate_expression("10 km to fortnights")["error"] == "unknown unit"
    assert evaluate_expression("__import__('os')")["status"] == "error"
