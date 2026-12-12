from __future__ import annotations

from fastapi.testclient import TestClient
from app.core.security import create_access_token, decode_access_token, hash_password, verify_password
from tests.conftest import login_as


def test_password_hashing_and_jwt_roundtrip():
    hashed = hash_password("SecurePass@2026")
    assert verify_password("SecurePass@2026", hashed) is True
    assert verify_password("WrongPass", hashed) is False

    token = create_access_token(subject="42", role="student", email="test@campus.edu")
    payload = decode_access_token(token)
    assert payload["sub"] == "42"
    assert payload["role"] == "student"


def test_health_and_observability_headers(client: TestClient):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"
    assert "X-Request-ID" in resp.headers
    assert "X-Process-Time-Ms" in resp.headers


def test_rbac_blocks_student_from_admin_analytics(client: TestClient):
    student_headers = login_as(client, "student@campus.edu", "Student@123")
    resp = client.get("/api/v1/admin/analytics", headers=student_headers)
    assert resp.status_code == 403
    assert resp.json()["error"]["code"] == "HTTP_403"


def test_admin_can_access_analytics_and_audit_logs(client: TestClient):
    admin_headers = login_as(client, "admin@campus.edu", "Admin@123")
    analytics = client.get("/api/v1/admin/analytics", headers=admin_headers)
    assert analytics.status_code == 200
    assert "total_users" in analytics.json()

    logs = client.get("/api/v1/admin/audit-logs", headers=admin_headers)
    assert logs.status_code == 200
    assert isinstance(logs.json(), list)
    assert len(logs.json()) >= 1
