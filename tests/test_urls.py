import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base, get_db
from app.main import app

TEST_DB = "sqlite:///./test.db"
engine = create_engine(TEST_DB, connect_args={"check_same_thread": False})
TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    db = TestingSession()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(autouse=True)
def reset_db():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


client = TestClient(app)


def test_create_url():
    res = client.post("/urls/", json={"url": "https://example.com"})
    assert res.status_code == 201
    data = res.json()
    assert "code" in data
    assert data["clicks"] == 0


def test_create_url_with_custom_code():
    res = client.post("/urls/", json={"url": "https://example.com", "custom_code": "mylink"})
    assert res.status_code == 201
    assert res.json()["code"] == "mylink"


def test_duplicate_custom_code():
    client.post("/urls/", json={"url": "https://example.com", "custom_code": "dup"})
    res = client.post("/urls/", json={"url": "https://other.com", "custom_code": "dup"})
    assert res.status_code == 409


def test_list_urls_pagination():
    for i in range(5):
        client.post("/urls/", json={"url": f"https://example{i}.com"})
    res = client.get("/urls/?page=1&limit=3")
    assert res.status_code == 200
    data = res.json()
    assert len(data["items"]) == 3
    assert data["total"] == 5
    assert data["pages"] == 2


def test_analytics():
    res = client.post("/urls/", json={"url": "https://analytics.com"})
    code = res.json()["code"]
    res = client.get(f"/urls/{code}/analytics")
    assert res.status_code == 200
    assert res.json()["code"] == code


def test_delete_url():
    res = client.post("/urls/", json={"url": "https://delete.com"})
    code = res.json()["code"]
    res = client.delete(f"/urls/{code}")
    assert res.status_code == 204
    res = client.get(f"/urls/{code}/analytics")
    assert res.status_code == 404


def test_redirect():
    res = client.post("/urls/", json={"url": "https://redirect-target.com"})
    code = res.json()["code"]
    res = client.get(f"/{code}", follow_redirects=False)
    assert res.status_code == 302
    assert res.headers["location"] == "https://redirect-target.com"


def test_health():
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_stats():
    client.post("/urls/", json={"url": "https://stats-test.com"})
    res = client.get("/stats")
    assert res.status_code == 200
    assert res.json()["total_urls"] >= 1