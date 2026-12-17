"""25 hand-checked cases. Every expected value below was worked out on paper
(the arithmetic is in the comment next to it), not copied from the engine."""
import pytest

from landed.engine import (
    Channel, PricingError, Product, Shipment,
    allocate, compute, net_margin, round_to_99, target_price,
)

WH = {"Wholesale": Channel("Wholesale", 0.0, 0.0)}
FX = {"USD": 1.0, "CNY": 0.14}


def prod(sku="A", cur="USD", price=10, qty=100, w=1, duty=0.0, margin=0.5, market=None):
    return Product(sku, sku, cur, price, qty, w, duty, "Wholesale", margin, market)


# ---- rounding to .99 (cases 1-6)
@pytest.mark.parametrize("p,exp", [
    (12.99, 12.99),   # 1: already .99, float noise must not push it to 13.99
    (12.995, 13.99),  # 2
    (13.00, 13.99),   # 3
    (0.5, 0.99),      # 4
    (7.01, 7.99),     # 5
    (100.0, 100.99),  # 6
])
def test_round_to_99(p, exp):
    assert round_to_99(p) == pytest.approx(exp, abs=1e-9)


# ---- target price (cases 7-11)
def test_7_simple_margin():
    assert target_price(10, 0, 0, 0.5) == pytest.approx(20)          # 10 / 0.5


def test_8_amazon_like():
    assert target_price(10, 0.15, 3.45, 0.25) == pytest.approx(22.416667, abs=1e-6)  # 13.45 / 0.60


def test_9_shopify_like():
    assert target_price(6, 0.029, 0.30, 0.30) == pytest.approx(9.388972, abs=1e-6)   # 6.30 / 0.671


def test_10_fee_plus_margin_100pct():
    with pytest.raises(PricingError):
        target_price(10, 0.5, 0, 0.5)


def test_11_fee_plus_margin_over_100pct():
    with pytest.raises(PricingError):
        target_price(10, 0.6, 0, 0.5)


# ---- net margin (cases 12-14)
def test_12_margin_half():
    assert net_margin(20, 10, 0, 0) == pytest.approx(0.5)


def test_13_margin_with_fees():
    # (22.99 - 3.4485 - 3.45 - 10) / 22.99 = 6.0915 / 22.99
    assert net_margin(22.99, 10, 0.15, 3.45) == pytest.approx(0.264963, abs=1e-6)


def test_14_negative_margin():
    assert net_margin(10, 12, 0, 0) == pytest.approx(-0.2)


# ---- allocation (cases 15-17)
def test_15_allocate_weights():
    assert allocate(100, [1, 1, 2]) == pytest.approx([25, 25, 50])


def test_16_allocate_value():
    assert allocate(395, [300, 100]) == pytest.approx([296.25, 98.75])


def test_17_allocate_zero_base():
    with pytest.raises(PricingError):
        allocate(100, [0, 0])


# ---- full landed cost (cases 18-25)
SHIP18 = Shipment(freight=100, broker_fee=50, insurance_pct=0.01, customs_fee_pct=0)


def test_18_single_line():
    # FOB 1000, freight 100, insurance 10, duty 100, broker 50 -> 1260 / 100 = 12.60
    # target 12.60 / 0.5 = 25.20 -> 25.99 ; margin (25.99 - 12.60) / 25.99 = 0.515198
    (l,) = compute([prod(duty=0.10)], SHIP18, FX, WH)
    assert l.landed_line == pytest.approx(1260)
    assert l.landed_unit == pytest.approx(12.60)
    assert l.target_price == pytest.approx(25.20)
    assert l.list_price == pytest.approx(25.99)
    assert l.net_margin == pytest.approx(0.515198, abs=1e-6)
    assert l.flags == []


def test_19_two_lines_weight_and_value_allocation():
    # A: 100 x 10 USD = 1000, 100 kg ; B: 50 x (100 CNY * 0.14 = 14) = 700, 100 kg
    # freight 300 -> 150 / 150 ; broker 240 -> 1000/1700 and 700/1700 = 141.17647 / 98.82353
    ship = Shipment(freight=300, broker_fee=240, insurance_pct=0, customs_fee_pct=0)
    a, b = compute([prod("A"), prod("B", "CNY", 100, 50, 2)], ship, FX, WH)
    assert a.freight == pytest.approx(150) and b.freight == pytest.approx(150)
    assert a.landed_unit == pytest.approx(12.911765, abs=1e-6)   # 1291.17647 / 100
    assert b.landed_unit == pytest.approx(18.976471, abs=1e-6)   # 948.82353 / 50


def test_20_fx_shock_moves_foreign_lines_only():
    # +10% on CNY: B unit 15.40, line 770 ; broker 240 -> 1000/1770 and 770/1770
    ship = Shipment(freight=300, broker_fee=240, insurance_pct=0, customs_fee_pct=0, fx_shock_pct=0.10)
    a, b = compute([prod("A"), prod("B", "CNY", 100, 50, 2)], ship, FX, WH)
    assert a.fob_unit == pytest.approx(10)
    assert b.fob_unit == pytest.approx(15.40)
    assert a.landed_unit == pytest.approx(12.855932, abs=1e-6)   # (1000 + 150 + 135.59322) / 100
    assert b.landed_unit == pytest.approx(20.488136, abs=1e-6)   # (770 + 150 + 104.40678) / 50


def test_21_customs_fee():
    # FOB 100, fee 0.3464% = 0.3464 -> 100.3464 / 10
    ship = Shipment(freight=0, broker_fee=0, insurance_pct=0, customs_fee_pct=0.003464)
    (l,) = compute([prod(qty=10)], ship, FX, WH)
    assert l.customs_fee == pytest.approx(0.3464)
    assert l.landed_unit == pytest.approx(10.03464)


def test_22_low_margin_flag():
    (l,) = compute([prod(duty=0.10)], SHIP18, FX, WH, min_margin=0.60)   # 0.5152 < 0.60
    assert l.flags == ["LOW MARGIN"]


def test_23_above_market_flag():
    (hi,) = compute([prod(duty=0.10, market=25.00)], SHIP18, FX, WH)    # 25.99 > 25.00
    (ok,) = compute([prod(duty=0.10, market=30.00)], SHIP18, FX, WH)
    assert hi.flags == ["ABOVE MARKET"]
    assert ok.flags == []


def test_24_unknown_currency():
    with pytest.raises(PricingError, match="FX"):
        compute([prod(cur="GBP")], SHIP18, FX, WH)


def test_25_zero_quantity():
    with pytest.raises(PricingError, match="qty"):
        compute([prod(qty=0)], SHIP18, FX, WH)
