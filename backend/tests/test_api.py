"""API + database tests (need Flask-SQLAlchemy installed: pip install -r requirements.txt)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import pytest

from app import create_app
from app.extensions import db
from app.models import Junction, Road, Solution
from app.services.samples import SAMPLES


@pytest.fixture()
def client():
    app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite://"})
    with app.app_context():
        db.drop_all(); db.create_all()
        yield app.test_client()


def _payload(key="intermediate"):
    s = SAMPLES[key]
    return {"name": s["name"], "description": s["description"],
            "junctions": s["junctions"], "roads": s["roads"]}


def test_save_and_load_network(client):
    r = client.post("/api/networks", json=_payload())
    assert r.status_code == 201
    nid = r.get_json()["id"]
    got = client.get(f"/api/networks/{nid}").get_json()
    assert len(got["junctions"]) == 4 and len(got["roads"]) == 6
    assert sum(1 for x in got["roads"] if x["is_known"]) == 2


def test_solve_saved_persists_solution(client):
    nid = client.post("/api/networks", json=_payload("advanced")).get_json()["id"]
    res = client.post(f"/api/networks/{nid}/solve").get_json()
    assert res["analysis"]["nullity"] == 2
    sols = client.get(f"/api/networks/{nid}/solutions").get_json()
    assert len(sols) == 1 and sols[0]["solution_type"] == "infinite"


def test_cascade_delete(client):
    nid = client.post("/api/networks", json=_payload()).get_json()["id"]
    client.post(f"/api/networks/{nid}/solve")
    assert client.delete(f"/api/networks/{nid}").status_code == 204
    assert Junction.query.count() == 0 and Road.query.count() == 0 and Solution.query.count() == 0


def test_stateless_solve_and_simulate(client):
    p = _payload()
    assert client.post("/api/solve", json=p).get_json()["analysis"]["solution_type"] == "infinite"
    p["parameters"] = {"t": 30}
    sim = client.post("/api/simulate", json=p).get_json()
    assert sim["checks"]["physically_valid"]
