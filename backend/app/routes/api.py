import json

from flask import Blueprint, jsonify, request

from ..extensions import db
from ..models import Network, Junction, Road, ObservedFlow, Solution
from ..services.network_service import solve_network, simulate
from ..services.samples import SAMPLES

bp = Blueprint("api", __name__, url_prefix="/api")


# ---------- serialisation helpers ----------
def network_to_dict(n, with_graph=True):
    d = {"id": n.id, "name": n.name, "description": n.description,
         "created_at": n.created_at.isoformat() if n.created_at else None,
         "n_junctions": len(n.junctions), "n_roads": len(n.roads),
         "n_solutions": len(n.solutions)}
    if with_graph:
        d["junctions"] = [{"id": j.id, "name": j.name, "x": j.position_x, "y": j.position_y}
                          for j in n.junctions]
        d["roads"] = [{"id": r.id, "name": r.road_name, "source": r.source_junction_id,
                       "dest": r.destination_junction_id, "flow": r.flow_value,
                       "is_known": r.is_known} for r in n.roads]
    return d


def graph_from_payload(data):
    juncs = [{"id": j["id"], "name": j["name"]} for j in data.get("junctions", [])]
    roads = []
    for r in data.get("roads", []):
        known = bool(r.get("is_known")) and r.get("flow") not in (None, "")
        roads.append({"id": r["id"], "name": r.get("name") or f"R{r['id']}",
                      "source": r.get("source"), "dest": r.get("dest"),
                      "flow": r.get("flow") if known else None, "is_known": known})
    return juncs, roads


def replace_graph(net, data):
    """Replace junctions/roads of a network. Client ids are mapped to new DB ids."""
    for r in list(net.roads):
        db.session.delete(r)
    for j in list(net.junctions):
        db.session.delete(j)
    db.session.flush()
    jmap = {}
    for j in data.get("junctions", []):
        row = Junction(network_id=net.id, name=j["name"], position_x=j.get("x", 0),
                       position_y=j.get("y", 0))
        db.session.add(row)
        db.session.flush()
        jmap[j["id"]] = row.id
    for r in data.get("roads", []):
        known = bool(r.get("is_known")) and r.get("flow") not in (None, "")
        db.session.add(Road(
            network_id=net.id, road_name=r.get("name") or "road",
            source_junction_id=jmap.get(r.get("source")),
            destination_junction_id=jmap.get(r.get("dest")),
            flow_value=str(r["flow"]) if known else None, is_known=known))
    db.session.flush()


# ---------- routes ----------
@bp.get("/health")
def health():
    return jsonify({"status": "ok"})


@bp.get("/samples")
def list_samples():
    return jsonify([{"key": k, "name": v["name"], "description": v["description"],
                     "junctions": v["junctions"], "roads": v["roads"]} for k, v in SAMPLES.items()])


@bp.post("/solve")
def solve():
    juncs, roads = graph_from_payload(request.get_json(force=True))
    return jsonify(solve_network(juncs, roads))


@bp.post("/simulate")
def simulate_route():
    data = request.get_json(force=True)
    juncs, roads = graph_from_payload(data)
    return jsonify(simulate(juncs, roads, data.get("parameters", {})))


@bp.get("/networks")
def list_networks():
    nets = Network.query.order_by(Network.created_at.desc()).all()
    return jsonify([network_to_dict(n, with_graph=False) for n in nets])


@bp.post("/networks")
def create_network():
    data = request.get_json(force=True)
    if not data.get("name"):
        return jsonify({"error": "name is required"}), 400
    net = Network(name=data["name"], description=data.get("description", ""))
    db.session.add(net)
    db.session.flush()
    replace_graph(net, data)
    db.session.commit()
    return jsonify(network_to_dict(net)), 201


@bp.get("/networks/<int:nid>")
def get_network(nid):
    return jsonify(network_to_dict(db.get_or_404(Network, nid)))


@bp.put("/networks/<int:nid>")
def update_network(nid):
    net = db.get_or_404(Network, nid)
    data = request.get_json(force=True)
    net.name = data.get("name", net.name)
    net.description = data.get("description", net.description)
    if "junctions" in data or "roads" in data:
        replace_graph(net, data)
    db.session.commit()
    return jsonify(network_to_dict(net))


@bp.delete("/networks/<int:nid>")
def delete_network(nid):
    net = db.get_or_404(Network, nid)
    db.session.delete(net)  # cascades to junctions, roads, observations, solutions
    db.session.commit()
    return "", 204


@bp.post("/networks/<int:nid>/solve")
def solve_saved(nid):
    net = db.get_or_404(Network, nid)
    d = network_to_dict(net)
    juncs, roads = graph_from_payload(d)
    result = solve_network(juncs, roads)
    if not result.get("valid"):
        return jsonify(result), 422
    a = result["analysis"]
    sol = Solution(
        network_id=net.id, coefficient_matrix=json.dumps(result["matrix"]["A"]),
        augmented_matrix=json.dumps(result["matrix"]["augmented"]),
        rref_matrix=json.dumps(result.get("gauss_jordan", {}).get("rref")),
        rank=a.get("rank_A"), solution_type=a.get("solution_type"),
        general_solution=json.dumps(result.get("solution")),
        null_space_basis=json.dumps(result.get("null_space", {}).get("basis")))
    db.session.add(sol)
    db.session.commit()
    result["saved_solution_id"] = sol.id
    return jsonify(result)


@bp.get("/networks/<int:nid>/solutions")
def network_solutions(nid):
    net = db.get_or_404(Network, nid)
    return jsonify([s.to_dict() for s in net.solutions])


@bp.post("/roads/<int:rid>/observations")
def add_observation(rid):
    road = db.get_or_404(Road, rid)
    value = request.get_json(force=True).get("observed_value")
    if value is None:
        return jsonify({"error": "observed_value is required"}), 400
    obs = ObservedFlow(road_id=road.id, observed_value=float(value))
    db.session.add(obs)
    db.session.commit()
    return jsonify({"id": obs.id, "road_id": road.id, "observed_value": obs.observed_value}), 201


@bp.get("/stats")
def stats():
    nets = Network.query.all()
    solved = sum(1 for n in nets if n.solutions)
    recent = sorted(nets, key=lambda n: n.updated_at or n.created_at, reverse=True)[:5]
    return jsonify({
        "networks": len(nets), "junctions": Junction.query.count(), "roads": Road.query.count(),
        "solved_networks": solved,
        "recent": [network_to_dict(n, with_graph=False) for n in recent]})
