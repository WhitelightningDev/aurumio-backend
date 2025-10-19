import os
import asyncio
import pytest

from httpx import AsyncClient

from app.core.config import get_settings
from app.db.base import Base
from app.db.session import get_engine, init_engine
from app.main import create_app


TEST_DB_URL = "sqlite+aiosqlite:///./test.db"


@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="session", autouse=True)
async def setup_db():
    os.environ["DATABASE_URL"] = TEST_DB_URL
    get_settings.cache_clear()  # type: ignore[attr-defined]
    await init_engine(TEST_DB_URL)
    engine = get_engine()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield


@pytest.fixture()
async def client():
    app = create_app()
    async with AsyncClient(app=app, base_url="http://testserver") as ac:
        yield ac

