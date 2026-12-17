"""Properties that must hold on the 25-SKU demo container."""
from pathlib import Path

import pytest

from landed.engine import compute
from landed.io import load

DATA = Path(__file__).resolve().parent.parent / "data"


@pytest.fixture(scope="module")
def run():
    products, ship, fx, ch, minm, _ = load(DATA)
    return products, ship, compute(products, ship, fx, ch, minm)


def test_every_dollar_is_allocated(run):
    products, ship, lines = run
    fob = sum(l.line_fob for l in lines)
    expected = (fob + ship.freight + ship.broker_fee
                + fob * (ship.insurance_pct + ship.customs_fee_pct)
                + sum(l.duty for l in lines))
    assert sum(l.landed_line for l in lines) == pytest.approx(expected)
    assert sum(l.freight for l in lines) == pytest.approx(ship.freight)
    assert sum(l.broker for l in lines) == pytest.approx(ship.broker_fee)


def test_rounding_never_lowers_margin(run):
    products, _, lines = run
    for p, l in zip(products, lines):
        assert l.list_price >= l.target_price
        assert l.list_price - l.target_price < 1.0
        assert l.net_margin >= p.target_margin - 1e-9


def test_list_prices_end_in_99(run):
    for l in run[2]:
        assert round(l.list_price * 100) % 100 == 99
