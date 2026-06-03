"""User, camera, analytics, and RBAC tests."""
import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_list_users_admin(client: AsyncClient, admin_token, student_user):
    r = await client.get("/api/v1/users/",
                         headers={"Authorization": f"Bearer {admin_token}"})
    assert r.status_code == 200
    assert "items" in r.json()
    assert r.json()["total"] >= 1


@pytest.mark.asyncio
async def test_list_users_student_forbidden(client: AsyncClient, student_token):
    r = await client.get("/api/v1/users/",
                         headers={"Authorization": f"Bearer {student_token}"})
    assert r.status_code == 403


@pytest.mark.asyncio
async def test_get_user_by_id(client: AsyncClient, admin_token, student_user):
    r = await client.get(f"/api/v1/users/{student_user.id}",
                         headers={"Authorization": f"Bearer {admin_token}"})
    assert r.status_code == 200
    assert r.json()["email"] == "student@test.com"


@pytest.mark.asyncio
async def test_update_user(client: AsyncClient, admin_token, student_user):
    r = await client.put(f"/api/v1/users/{student_user.id}",
                         json={"full_name": "Updated Name"},
                         headers={"Authorization": f"Bearer {admin_token}"})
    assert r.status_code == 200
    assert r.json()["full_name"] == "Updated Name"


@pytest.mark.asyncio
async def test_delete_user(client: AsyncClient, admin_token, student_user):
    r = await client.delete(f"/api/v1/users/{student_user.id}",
                            headers={"Authorization": f"Bearer {admin_token}"})
    assert r.status_code == 200


@pytest.mark.asyncio
async def test_create_camera(client: AsyncClient, admin_token):
    r = await client.post("/api/v1/cameras/",
                          json={"name": "Main Door", "location": "Building A"},
                          headers={"Authorization": f"Bearer {admin_token}"})
    assert r.status_code == 201
    assert r.json()["name"] == "Main Door"


@pytest.mark.asyncio
async def test_list_cameras(client: AsyncClient, admin_token):
    r = await client.get("/api/v1/cameras/",
                         headers={"Authorization": f"Bearer {admin_token}"})
    assert r.status_code == 200


@pytest.mark.asyncio
async def test_dashboard_admin(client: AsyncClient, admin_token):
    r = await client.get("/api/v1/analytics/dashboard",
                         headers={"Authorization": f"Bearer {admin_token}"})
    assert r.status_code == 200
    d = r.json()
    assert "total_users" in d
    assert "attendance_rate" in d


@pytest.mark.asyncio
async def test_dashboard_student_forbidden(client: AsyncClient, student_token):
    r = await client.get("/api/v1/analytics/dashboard",
                         headers={"Authorization": f"Bearer {student_token}"})
    assert r.status_code == 403


@pytest.mark.asyncio
async def test_daily_stats(client: AsyncClient, admin_token):
    r = await client.get("/api/v1/analytics/daily?days=7",
                         headers={"Authorization": f"Bearer {admin_token}"})
    assert r.status_code == 200
    assert isinstance(r.json(), list)


@pytest.mark.asyncio
async def test_attendance_history_own(client: AsyncClient, student_token):
    r = await client.get("/api/v1/attendance/history",
                         headers={"Authorization": f"Bearer {student_token}"})
    assert r.status_code == 200
    assert "items" in r.json()


@pytest.mark.asyncio
async def test_report_data(client: AsyncClient, admin_token):
    r = await client.get("/api/v1/reports/attendance",
                         headers={"Authorization": f"Bearer {admin_token}"})
    assert r.status_code == 200
