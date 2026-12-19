"""TEMPORARY gate drill only: this deliberately wrong expectation must turn CI red."""
import pytest

from app.price import final_price


def test_ci_gate_probe_wrong_expectation():
    # SPEC §3 says 100 at 10% off -> net 90 + 13% tax = 101.70. 101.71 is deliberately wrong.
    assert final_price(100, 0.10, "general") == pytest.approx(101.71)
