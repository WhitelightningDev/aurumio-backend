from __future__ import annotations

import os
from pathlib import Path
from uuid import uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.models.file import File
from app.repositories.file import FileRepository


class FileService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.files = FileRepository(session)

    async def save_upload(self, *, user_id: str | None, filename: str, content_type: str, data: bytes) -> File:
        settings = get_settings()
        file_id = str(uuid4())
        safe_name = f"{file_id}_{os.path.basename(filename)}"
        path = Path(settings.FILE_UPLOAD_DIR) / safe_name
        path.write_bytes(data)
        obj = File(
            id=file_id,
            owner_user_id=user_id,
            path=str(path),
            mime=content_type,
            size=len(data),
        )
        await self.files.add(obj)
        await self.session.commit()
        return obj
