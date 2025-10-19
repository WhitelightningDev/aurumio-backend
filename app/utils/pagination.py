from __future__ import annotations

from fastapi import Query


def Limit(default: int = 50):
    return Query(default=default, ge=1, le=200)


def Offset(default: int = 0):
    return Query(default=default, ge=0)

