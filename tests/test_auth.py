import pytest
from app import create_app
from auth.models import create_user


@pytest.fixture
def client():
    app = create_app({"TESTING": True, "JWT_SECRET_KEY": "test-secret"})
    with app.test_client() as c:
        with app.app_context():
            create_user("alice", "alice@corp.com", "hr", "Password123!")
        yield c


def test_login_success(client):
    resp = client.post("/auth/login", json={"username": "alice", "password": "Password123!"})
    assert resp.status_code == 200
    assert "access_token" in resp.get_json()


def test_login_wrong_password(client):
    resp = client.post("/auth/login", json={"username": "alice", "password": "wrong"})
    assert resp.status_code == 401


def test_login_unknown_user(client):
    resp = client.post("/auth/login", json={"username": "ghost", "password": "anything"})
    assert resp.status_code == 401


def test_login_missing_fields(client):
    resp = client.post("/auth/login", json={"username": "alice"})
    assert resp.status_code == 400
