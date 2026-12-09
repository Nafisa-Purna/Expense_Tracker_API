import os

os.environ.setdefault("DATABASE_URL", "sqlite://")
os.environ.setdefault("SECRET_KEY", "test-secret")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app

# Separate test database: in-memory SQLite, one shared connection
engine = create_engine(
    "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
)
TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    db = TestingSession()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)


@pytest.fixture(autouse=True)
def clean_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield


def register(username="alice", email="alice@example.com", password="secret123"):
    return client.post(
        "/register", json={"username": username, "email": email, "password": password}
    )


def login(username="alice", password="secret123"):
    return client.post("/login", data={"username": username, "password": password})


def auth_headers(username="alice", email="alice@example.com", password="secret123"):
    register(username, email, password)
    token = login(username, password).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def make_txn(headers, **overrides):
    payload = {"type": "expense", "amount": 100, "category": "Food", "description": "Lunch"}
    payload.update(overrides)
    return client.post("/transactions", json=payload, headers=headers)


# ---------- Registration ----------
def test_register_success():
    r = register()
    assert r.status_code == 201
    body = r.json()
    assert body["username"] == "alice"
    assert body["email"] == "alice@example.com"
    assert "hashed_password" not in body and "password" not in body


def test_register_duplicate_email():
    register()
    r = register(username="alice2", email="alice@example.com")
    assert r.status_code == 400


def test_register_invalid_data():
    assert register(username="al").status_code == 422  # username too short
    assert register(email="not-an-email").status_code == 422  # bad email
    assert register(password="123").status_code == 422  # password too short


# ---------- Login ----------
def test_login_success():
    register()
    r = login()
    assert r.status_code == 200
    assert r.json()["token_type"] == "bearer"
    assert r.json()["access_token"]


def test_login_wrong_password():
    register()
    assert login(password="wrong-pass").status_code == 401


# ---------- Transactions ----------
def test_create_transaction_authenticated():
    r = make_txn(auth_headers())
    assert r.status_code == 201
    assert r.json()["amount"] == 100
    assert r.json()["user_id"] == 1


def test_create_transaction_unauthenticated():
    r = client.post(
        "/transactions", json={"type": "expense", "amount": 10, "category": "Food"}
    )
    assert r.status_code == 401


def test_create_transaction_invalid_data():
    headers = auth_headers()
    assert make_txn(headers, amount=-5).status_code == 422  # amount must be > 0
    assert make_txn(headers, type="other").status_code == 422  # only income/expense


def test_get_update_delete_transaction():
    headers = auth_headers()
    txn_id = make_txn(headers).json()["id"]

    assert client.get(f"/transactions/{txn_id}", headers=headers).status_code == 200

    r = client.put(
        f"/transactions/{txn_id}", json={"amount": 200, "category": "Groceries"}, headers=headers
    )
    assert r.status_code == 200 and r.json()["amount"] == 200

    assert client.delete(f"/transactions/{txn_id}", headers=headers).status_code == 204
    assert client.get(f"/transactions/{txn_id}", headers=headers).status_code == 404


def test_other_users_transaction_is_forbidden():
    owner = auth_headers("alice", "alice@example.com")
    other = auth_headers("bob", "bob@example.com")
    txn_id = make_txn(owner).json()["id"]

    assert client.get(f"/transactions/{txn_id}", headers=other).status_code == 403
    assert client.put(f"/transactions/{txn_id}", json={"amount": 1}, headers=other).status_code == 403
    assert client.delete(f"/transactions/{txn_id}", headers=other).status_code == 403


def test_list_filter_and_summary():
    headers = auth_headers()
    make_txn(headers, type="income", amount=1000, category="Salary")
    make_txn(headers, type="expense", amount=100, category="Food")
    make_txn(headers, type="expense", amount=50, category="Food")

    r = client.get("/transactions?type=expense", headers=headers)
    assert r.status_code == 200 and len(r.json()) == 2

    r = client.get("/transactions?category=Food&limit=1", headers=headers)
    assert len(r.json()) == 1

    s = client.get("/transactions/summary", headers=headers).json()
    assert s["total_income"] == 1000
    assert s["total_expense"] == 150
    assert s["balance"] == 850
    assert s["breakdown_by_category"]["Food"] == 150
