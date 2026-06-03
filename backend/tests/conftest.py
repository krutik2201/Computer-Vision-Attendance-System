"""Pytest fixtures — test DB, client, users, tokens."""
from __future__ import annotations

import asyncio
import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.database import Base, get_db
from app.core.security import create_access_token, hash_password
from app.main import app
from app.models.models import Department, Role, User

TEST_DB = "sqlite+aiosqlite:///./test.db"
test_engine = create_async_engine(TEST_DB, echo=False)
TestSession = async_sessionmaker(bind=test_engine, class_=AsyncSession, expire_on_commit=False)


@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture
async def db():
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with TestSession() as session:
        yield session
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture
async def client(db: AsyncSession):
    async def _override():
        yield db
    app.dependency_overrides[get_db] = _override
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c
    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def admin_role(db: AsyncSession) -> Role:
    r = Role(name="admin", display_name="Admin")
    db.add(r)
    await db.flush()
    return r


@pytest_asyncio.fixture
async def teacher_role(db: AsyncSession) -> Role:
    r = Role(name="teacher", display_name="Teacher")
    db.add(r)
    await db.flush()
    return r


@pytest_asyncio.fixture
async def student_role(db: AsyncSession) -> Role:
    r = Role(name="student", display_name="Student")
    db.add(r)
    await db.flush()
    return r


@pytest_asyncio.fixture
async def department(db: AsyncSession) -> Department:
    d = Department(name="Computer Science", code="CS")
    db.add(d)
    await db.flush()
    return d


@pytest_asyncio.fixture
async def admin_user(db: AsyncSession, admin_role: Role) -> User:
    u = User(email="admin@test.com", hashed_password=hash_password("Admin@1234"),
             full_name="Admin User", role_id=admin_role.id, is_active=True, is_verified=True)
    db.add(u)
    await db.flush()
    await db.refresh(u, ["role"])
    return u


@pytest_asyncio.fixture
async def student_user(db: AsyncSession, student_role: Role, department: Department) -> User:
    u = User(email="student@test.com", hashed_password=hash_password("Student@1234"),
             full_name="Test Student", roll_number="CS001", role_id=student_role.id,
             department_id=department.id, is_active=True, is_verified=True)
    db.add(u)
    await db.flush()
    await db.refresh(u, ["role", "department"])
    return u


@pytest_asyncio.fixture
async def admin_token(admin_user: User) -> str:
    return create_access_token(str(admin_user.id), admin_user.email, "admin")


@pytest_asyncio.fixture
async def student_token(student_user: User) -> str:
    return create_access_token(str(student_user.id), student_user.email, "student")
