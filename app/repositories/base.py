from __future__ import annotations

from typing import Any, Iterable, Optional, Sequence, TypeVar

from sqlalchemy import Select, func, select
from sqlalchemy.ext.asyncio import AsyncSession


T = TypeVar("T")


class BaseRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def paginate(self, stmt: Select[T], *, limit: int = 50, offset: int = 0) -> tuple[Sequence[T], int]:
        count_stmt = select(func.count()).select_from(stmt.subquery())
        res = await self.session.execute(stmt.limit(limit).offset(offset))
        items = res.scalars().all()
        total = (await self.session.execute(count_stmt)).scalar_one()
        return items, int(total)

