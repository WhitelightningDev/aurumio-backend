from __future__ import annotations

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_db
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse
from app.schemas.user import UserPublic
from app.services.auth import AuthService


router = APIRouter()


@router.post("/register", response_model=UserPublic)
async def register(payload: RegisterRequest, db: AsyncSession = Depends(get_db)):
    svc = AuthService(db)
    try:
        user = await svc.register(
            account_name=payload.account_name,
            cell_number=payload.cell_number,
            email=payload.email,
            password=payload.password,
        )
        return user
    except ValueError as e:
        return JSONResponse(status_code=400, content={"code": "REGISTER_ERROR", "message": str(e)})


@router.post("/login", response_model=TokenResponse)
async def login(payload: LoginRequest, db: AsyncSession = Depends(get_db)):
    svc = AuthService(db)
    try:
        token = await svc.authenticate(email=payload.email, password=payload.password)
        return TokenResponse(access_token=token)
    except ValueError as e:
        return JSONResponse(status_code=400, content={"code": "LOGIN_ERROR", "message": str(e)})


@router.get("/me", response_model=UserPublic)
async def auth_me(current=Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    from app.repositories.user import UserRepository
    user = await UserRepository(db).get_by_id(current["id"])  # type: ignore[index]
    return user
