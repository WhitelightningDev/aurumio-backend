from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class FilePublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    owner_user_id: str | None
    path: str
    size: int
    mime: str
