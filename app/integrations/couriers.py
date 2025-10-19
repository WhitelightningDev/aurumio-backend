from __future__ import annotations

import random


async def quote_shipping(city_from: str, city_to: str, weight_kg: float) -> dict:
    return {"provider": "RAM(stub)", "amount_zar": round(80 + 12 * weight_kg, 2)}


async def create_shipment(reference: str) -> dict:
    return {"provider": "RAM(stub)", "tracking_number": f"RAM{random.randint(100000,999999)}"}

