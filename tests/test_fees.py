from decimal import Decimal

from app.services.fees import FeeSnapshot, FeesService


def test_fee_math_edge_cases():
    snap = FeeSnapshot(
        buyer_fixed=Decimal("10.00"),
        buyer_percent=Decimal("0.0500"),
        seller_fixed=Decimal("2.50"),
        seller_percent=Decimal("0.0125"),
    )
    gross = Decimal("100.00")
    buyer_eff = FeesService.buyer_effective(snap, gross)
    seller_eff = FeesService.seller_effective(snap, gross)
    assert buyer_eff == Decimal("15.00")  # 10 + 5
    assert seller_eff == Decimal("3.75")  # 2.50 + 1.25

