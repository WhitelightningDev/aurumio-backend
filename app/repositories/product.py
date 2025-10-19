from __future__ import annotations

from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.product import Product


class ProductRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def add(self, p: Product) -> Product:
        self.session.add(p)
        await self.session.flush()
        return p

    async def get_by_code(self, code: str) -> Optional[Product]:
        res = await self.session.execute(select(Product).where(Product.code == code))
        return res.scalars().first()

    async def get_by_id(self, product_id: str) -> Optional[Product]:
        return await self.session.get(Product, product_id)

