"""Integration tests run against a temporary SQLite file."""
import pytest
from fastapi.testclient import TestClient

import database
from main import app


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB_PATH", tmp_path / "test.db")
    with TestClient(app) as api:
        yield api


def test_seed_spaces(client):
    response = client.get("/spaces")
    assert response.status_code == 200
    assert [item["id"] for item in response.json()] == [1, 2, 3]
    assert all(item["is_occupied"] is False for item in response.json())


def test_change_only_history(client):
    first = client.post("/spaces/1/occupancy", json={"is_occupied": True})
    assert first.status_code == 200
    assert first.json()["changed"] is True
    timestamp = first.json()["space"]["updated_at"]
    same = client.post("/spaces/1/occupancy", json={"is_occupied": True})
    assert same.json()["changed"] is False
    assert same.json()["space"]["updated_at"] == timestamp
    events = client.get("/spaces/1/history").json()
    assert len(events) == 1
    assert events[0]["is_occupied"] is True
    client.post("/spaces/1/occupancy", json={"is_occupied": False})
    assert len(client.get("/spaces/1/history").json()) == 2


def test_missing_space_and_invalid_update(client):
    assert client.get("/spaces/4").status_code == 404
    assert client.post("/spaces/4/occupancy", json={"is_occupied": True}).status_code == 404
    assert client.get("/spaces/4/history").status_code == 404
    assert client.post("/spaces/1/occupancy", json={"is_occupied": "yes"}).status_code == 422
    assert client.get("/spaces/1/history?limit=0").status_code == 422


def test_database_initialize_is_idempotent(client):
    client.post("/spaces/2/occupancy", json={"is_occupied": True})
    database.initialize()
    assert client.get("/spaces/2").json()["is_occupied"] is True


def test_dashboard_served(client):
    r = client.get("/dashboard/")
    assert r.status_code == 200
    assert "Parking overview" in r.text
    assert client.get("/dashboard/app.js").status_code == 200
