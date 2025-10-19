from __future__ import annotations

from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.file import File


class FileRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def add(self, obj: File) -> File:
        self.session.add(obj)
        await self.session.flush()
        return obj

    async def get_by_id(self, file_id: str) -> Optional[File]:
        return await self.session.get(File, file_id)
