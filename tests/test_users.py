import pytest
from app import create_app
from auth.models import create_user


@pytest.fixture
def client_with_users():
    app = create_app({"TESTING": True, "JWT_SECRET_KEY": "test-secret"})
    with app.test_client() as c:
        with app.app_context():
            create_user("hr_user", "hr@corp.com", "hr", "Password123!")
            create_user("emp_user", "emp@corp.com", "employee", "Password123!")
        yield c


def _login(client, username, password="Password123!"):
    resp = client.post("/auth/login", json={"username": username, "password": password})
    return resp.get_json()["access_token"]


def test_hr_can_list_users(client_with_users):
    token = _login(client_with_users, "hr_user")
    resp = client_with_users.get(
        "/api/users/", headers={"Authorization": f"Bearer {token}"}
    )
    assert resp.status_code == 200
    assert "users" in resp.get_json()


def test_employee_cannot_list_users(client_with_users):
    token = _login(client_with_users, "emp_user")
    resp = client_with_users.get(
        "/api/users/", headers={"Authorization": f"Bearer {token}"}
    )
    assert resp.status_code == 403


def test_unauthenticated_cannot_list_users(client_with_users):
    resp = client_with_users.get("/api/users/")
    assert resp.status_code == 401
