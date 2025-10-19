from __future__ import annotations

from typing import Generic, List, Optional, Sequence, TypeVar

from pydantic import BaseModel, ConfigDict, Field


T = TypeVar("T")


class ErrorResponse(BaseModel):
    code: str
    message: str
    details: dict | None = None


class Page(BaseModel, Generic[T]):
    model_config = ConfigDict(arbitrary_types_allowed=True)

    items: Sequence[T]
    total: int
    limit: int
    offset: int

