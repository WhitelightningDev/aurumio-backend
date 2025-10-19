from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP


def zar(amount: Decimal | int | float | str) -> Decimal:
    return Decimal(str(amount)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def q2(amount: Decimal | int | float | str) -> Decimal:
    return zar(amount)


def q3(amount: Decimal | int | float | str) -> Decimal:
    return Decimal(str(amount)).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)
