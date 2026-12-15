import pytest

from app.tools.registry import calculator


def test_calculator_valid_expression():
    assert calculator("(12/100)*45000")["result"] == 5400


def test_calculator_supports_unary_and_modulo():
    assert calculator("-8 + 10 % 3")["result"] == -7


def test_calculator_rejects_unsafe_expression():
    with pytest.raises(ValueError):
        calculator("__import__('os').system('echo unsafe')")


def test_calculator_rejects_large_exponents():
    with pytest.raises(ValueError):
        calculator("2 ** 100")


def test_calculator_rejects_division_by_zero():
    with pytest.raises(ValueError):
        calculator("10 / 0")
