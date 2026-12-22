"""Automated backend tests (run in the CI pipeline). They use a throw-away SQLite file, so no PostgreSQL is needed."""
import os
import sys
from pathlib import Path

import pytest

DB_FILE = Path(__file__).with_name("test.db")
os.environ["DATABASE_URL"] = f"sqlite:///{DB_FILE}"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import app, db  # noqa: E402


@pytest.fixture()
def client():
    with app.app_context():
        db.drop_all()
        db.create_all()
    yield app.test_client()
    with app.app_context():
        db.session.remove()
        db.drop_all()
        db.engine.dispose()
    DB_FILE.unlink(missing_ok=True)


def make_world(client, name="Elarion"):
    r = client.post("/api/worlds", json={"name": name, "genre": "High Fantasy", "description": "A moonlit realm."})
    assert r.status_code == 201
    return r.get_json()


def test_health_reports_database_connected(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.get_json() == {"status": "healthy", "app": "LoreLab", "database": "connected"}


def test_world_list_starts_empty(client):
    assert client.get("/api/worlds").get_json() == []


def test_create_and_read_world(client):
    w = make_world(client)
    assert w["name"] == "Elarion" and w["characters"] == []
    assert client.get(f"/api/worlds/{w['id']}").get_json()["description"] == "A moonlit realm."
    assert client.get("/api/worlds").get_json()[0]["name"] == "Elarion"


def test_world_needs_name_and_description(client):
    r = client.post("/api/worlds", json={"name": "  ", "description": ""})
    assert r.status_code == 400 and "error" in r.get_json()
    assert client.post("/api/worlds", data="not json").status_code == 400


def test_add_character_location_artifact(client):
    w = make_world(client)
    c = client.post(f"/api/worlds/{w['id']}/characters",
                    json={"name": "Lyra Moonfall", "role": "Star Guardian", "ability": "Moonfire", "description": "Hero."})
    assert c.status_code == 201 and c.get_json()["characters"][0]["faction"] == "Unaffiliated"
    assert client.post(f"/api/worlds/{w['id']}/locations",
                       json={"name": "Silver Keep", "kind": "Castle", "description": "Old."}).status_code == 201
    a = client.post(f"/api/worlds/{w['id']}/artifacts", json={"name": "Star Lens", "power": "Sight", "description": "Rare."})
    assert a.status_code == 201
    summary = client.get("/api/worlds").get_json()[0]
    assert (summary["characters"], summary["locations"], summary["artifacts"]) == (1, 1, 1)


def test_missing_fields_and_unknown_world(client):
    w = make_world(client)
    assert client.post(f"/api/worlds/{w['id']}/characters", json={"name": "No role"}).status_code == 400
    assert client.get("/api/worlds/9999").status_code == 404
    assert client.post("/api/worlds/9999/artifacts", json={}).status_code == 404


def test_long_text_is_cut_to_column_size(client):
    w = make_world(client, name="x" * 300)
    assert len(w["name"]) == 100
