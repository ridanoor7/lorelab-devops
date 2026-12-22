"""LoreLab backend: a JSON REST API (Flask + SQLAlchemy + PostgreSQL).

Tier 2 of the 3-tier app. The frontend (nginx) sends every /api/... request here; this service
reads and writes the PostgreSQL database (tier 3). It never serves HTML.
"""
import os
from datetime import datetime, timezone

from flask import Flask, jsonify, request
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import text

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get(
    "DATABASE_URL", "postgresql+psycopg2://lorelab:lorelab_lab_password@database:5432/lorelab"
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {"pool_pre_ping": True}
db = SQLAlchemy(app)


class World(db.Model):
    __tablename__ = "world"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    genre = db.Column(db.String(60), nullable=False, default="High Fantasy")
    description = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    characters = db.relationship("Character", backref="world", cascade="all, delete-orphan", order_by="Character.id")
    locations = db.relationship("Location", backref="world", cascade="all, delete-orphan", order_by="Location.id")
    artifacts = db.relationship("Artifact", backref="world", cascade="all, delete-orphan", order_by="Artifact.id")


class Character(db.Model):
    __tablename__ = "character"
    id = db.Column(db.Integer, primary_key=True)
    world_id = db.Column(db.Integer, db.ForeignKey("world.id", ondelete="CASCADE"), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    role = db.Column(db.String(80), nullable=False)
    faction = db.Column(db.String(80), nullable=False, default="Unaffiliated")
    ability = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text, nullable=False)


class Location(db.Model):
    __tablename__ = "location"
    id = db.Column(db.Integer, primary_key=True)
    world_id = db.Column(db.Integer, db.ForeignKey("world.id", ondelete="CASCADE"), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    kind = db.Column(db.String(80), nullable=False)
    description = db.Column(db.Text, nullable=False)


class Artifact(db.Model):
    __tablename__ = "artifact"
    id = db.Column(db.Integer, primary_key=True)
    world_id = db.Column(db.Integer, db.ForeignKey("world.id", ondelete="CASCADE"), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    power = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text, nullable=False)


# ---------- helpers ----------
def body() -> dict:
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else {}


def field(data: dict, name: str, limit: int | None = None, default: str = "") -> str:
    value = data.get(name, default)
    value = value.strip() if isinstance(value, str) else ""
    return value[:limit] if limit else value


def bad(message: str):
    return jsonify(error=message), 400


def world_summary(w: World) -> dict:
    return {"id": w.id, "name": w.name, "genre": w.genre, "description": w.description,
            "characters": len(w.characters), "locations": len(w.locations), "artifacts": len(w.artifacts)}


def world_full(w: World) -> dict:
    out = world_summary(w)
    out["characters"] = [{"id": c.id, "name": c.name, "role": c.role, "faction": c.faction,
                          "ability": c.ability, "description": c.description} for c in w.characters]
    out["locations"] = [{"id": x.id, "name": x.name, "kind": x.kind, "description": x.description}
                        for x in w.locations]
    out["artifacts"] = [{"id": a.id, "name": a.name, "power": a.power, "description": a.description}
                        for a in w.artifacts]
    return out


# ---------- routes ----------
@app.get("/api/health")
def health():
    """Liveness + readiness: proves the backend can reach the database."""
    try:
        db.session.execute(text("SELECT 1"))
    except Exception:  # noqa: BLE001 - any DB error means "not ready"
        db.session.rollback()
        return jsonify(status="unhealthy", database="unreachable"), 503
    return jsonify(status="healthy", app="LoreLab", database="connected"), 200


@app.get("/api/worlds")
def list_worlds():
    worlds = World.query.order_by(World.id.desc()).all()
    return jsonify([world_summary(w) for w in worlds])


@app.post("/api/worlds")
def create_world():
    data = body()
    name, description = field(data, "name", 100), field(data, "description")
    genre = field(data, "genre", 60) or "High Fantasy"
    if not name or not description:
        return bad("Please enter a world name and description.")
    world = World(name=name, genre=genre, description=description)
    db.session.add(world)
    db.session.commit()
    return jsonify(world_full(world)), 201


@app.get("/api/worlds/<int:world_id>")
def get_world(world_id: int):
    world = db.session.get(World, world_id)
    if world is None:
        return jsonify(error="World not found."), 404
    return jsonify(world_full(world))


def _add(world_id: int, model, required: dict, optional: dict | None = None):
    world = db.session.get(World, world_id)
    if world is None:
        return jsonify(error="World not found."), 404
    data = body()
    values = {k: field(data, k, limit) for k, limit in required.items()}
    if not all(values.values()):
        return bad("Complete all required fields.")
    for k, (limit, default) in (optional or {}).items():
        values[k] = field(data, k, limit) or default
    item = model(world_id=world.id, **values)
    db.session.add(item)
    db.session.commit()
    return jsonify(world_full(world)), 201


@app.post("/api/worlds/<int:world_id>/characters")
def add_character(world_id: int):
    return _add(world_id, Character, {"name": 100, "role": 80, "ability": 120, "description": None},
                {"faction": (80, "Unaffiliated")})


@app.post("/api/worlds/<int:world_id>/locations")
def add_location(world_id: int):
    return _add(world_id, Location, {"name": 100, "kind": 80, "description": None})


@app.post("/api/worlds/<int:world_id>/artifacts")
def add_artifact(world_id: int):
    return _add(world_id, Artifact, {"name": 100, "power": 120, "description": None})


@app.errorhandler(404)
def not_found(_err):
    return jsonify(error="Not found."), 404


@app.errorhandler(405)
def not_allowed(_err):
    return jsonify(error="Method not allowed."), 405


with app.app_context():
    # The database image already creates the tables (database/init.sql). create_all() only adds what is missing,
    # so the backend also works against an empty PostgreSQL (and SQLite in the unit tests).
    try:
        db.create_all()
    except Exception:  # noqa: BLE001 - DB not up yet: gunicorn restarts; Kubernetes/Compose retry
        app.logger.warning("Database not reachable at start-up; tables not checked yet.")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
