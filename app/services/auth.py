from __future__ import annotations

from uuid import uuid4

from email_validator import EmailNotValidError, validate_email
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token, get_password_hash, verify_password
from app.models.user import User
from app.repositories.user import UserRepository


class AuthService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.users = UserRepository(session)

    async def register(self, *, account_name: str, cell_number: str, email: str, password: str | None) -> User:
        try:
            email = validate_email(email, check_deliverability=False).email
        except EmailNotValidError as e:
            raise ValueError(str(e))
        existing = await self.users.get_by_email(email)
        if existing:
            raise ValueError("Email already registered")
        user = User(
            id=str(uuid4()),
            role="USER",
            account_name=account_name,
            email=email,
            cell_number=cell_number,
            hashed_password=get_password_hash(password) if password else None,
        )
        await self.users.add(user)
        await self.session.commit()
        return user

    async def authenticate(self, *, email: str, password: str) -> str:
        user = await self.users.get_by_email(email)
        if not user or not user.hashed_password or not verify_password(password, user.hashed_password):
            raise ValueError("Invalid credentials")
        token = create_access_token(user.id, extra={"is_superuser": user.is_superuser})
        return token
