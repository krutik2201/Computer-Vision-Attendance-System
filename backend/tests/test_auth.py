"""Auth endpoint tests."""
import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_register(client: AsyncClient, student_role):
    r = await client.post("/api/v1/auth/register", json={
        "email": "new@test.com", "password": "Secure@123",
        "full_name": "New User", "role": "student",
    })
    assert r.status_code == 201
    assert r.json()["success"] is True


@pytest.mark.asyncio
async def test_register_duplicate(client: AsyncClient, student_user):
    r = await client.post("/api/v1/auth/register", json={
        "email": student_user.email, "password": "Secure@123",
        "full_name": "Dup", "role": "student",
    })
    assert r.status_code == 409


@pytest.mark.asyncio
async def test_login_success(client: AsyncClient, student_user):
    r = await client.post("/api/v1/auth/login", json={
        "email": "student@test.com", "password": "Student@1234",
    })
    assert r.status_code == 200
    assert "access_token" in r.json()
    assert "refresh_token" in r.json()


@pytest.mark.asyncio
async def test_login_wrong_password(client: AsyncClient, student_user):
    r = await client.post("/api/v1/auth/login", json={
        "email": "student@test.com", "password": "wrong",
    })
    assert r.status_code == 401


@pytest.mark.asyncio
async def test_refresh(client: AsyncClient, student_user):
    login = await client.post("/api/v1/auth/login", json={
        "email": "student@test.com", "password": "Student@1234",
    })
    refresh = login.json()["refresh_token"]
    r = await client.post("/api/v1/auth/refresh", json={"refresh_token": refresh})
    assert r.status_code == 200
    assert "access_token" in r.json()


@pytest.mark.asyncio
async def test_logout(client: AsyncClient, student_token):
    r = await client.post("/api/v1/auth/logout",
                          headers={"Authorization": f"Bearer {student_token}"})
    assert r.status_code == 200


@pytest.mark.asyncio
async def test_forgot_password_always_200(client: AsyncClient):
    r = await client.post("/api/v1/auth/forgot-password",
                          json={"email": "nonexistent@test.com"})
    assert r.status_code == 200


@pytest.mark.asyncio
async def test_protected_route_no_token(client: AsyncClient):
    r = await client.get("/api/v1/users/")
    assert r.status_code == 401


@pytest.mark.asyncio
async def test_health(client: AsyncClient):
    r = await client.get("/health")
    assert r.status_code == 200
    assert "status" in r.json()
