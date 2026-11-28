import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from fractions import Fraction as F

from app.mathematics import linalg
from app.algorithms.graph import analyze_connectivity
from app.services.network_service import solve_network, simulate, build_system
from app.services.samples import SAMPLES


def road(i, n, s, d, flow=None):
    return {"id": i, "name": n, "source": s, "dest": d, "flow": flow, "is_known": flow is not None}


def J(*names):
    return [{"id": i + 1, "name": n} for i, n in enumerate(names)]


def test_unique_solution():
    r = linalg.analyze([[1, 1], [1, -1]], [10, 2])
    assert r["type"] == "unique" and r["particular"] == [F(6), F(4)]


def test_infinite_solution():
    r = linalg.analyze([[1, 1, 0], [0, 1, 1]], [5, 3])
    assert r["type"] == "infinite" and len(r["free_cols"]) == 1
    A = [[1, 1, 0], [0, 1, 1]]
    assert linalg.mat_vec(A, r["particular"]) == [5, 3]


def test_inconsistent_system():
    r = linalg.analyze([[1, 1], [2, 2]], [1, 3])
    assert r["type"] == "none" and r["rank_A"] == 1 and r["rank_aug"] == 2


def test_zero_pivot_row_swap():
    A = [[0, 1], [1, 0]]
    ref, piv, steps = linalg.gaussian_elimination([[0, 1, 2], [1, 0, 3]], 2)
    assert any("<->" in s["operation"] for s in steps)
    assert linalg.analyze(A, [2, 3])["particular"] == [3, 2]


def test_dependent_rows_and_zero_row():
    R, piv, _ = linalg.gauss_jordan([[1, 2, 3], [2, 4, 6]], 2)
    assert len(piv) == 1 and all(v == 0 for v in R[1])


def test_homogeneous_and_nullspace_basis():
    A = [[1, -1, 0, 0], [0, 1, -1, 0], [0, 0, 1, -1]]
    basis, *_ = linalg.null_space(A)
    assert len(basis) == 1
    for v in basis:
        assert all(x == 0 for x in linalg.mat_vec(A, v))


def test_rational_arithmetic_exact():
    r = linalg.analyze([[3, 0], [0, 7]], [1, 1])
    assert r["particular"] == [F(1, 3), F(1, 7)]


def test_samples_verify_independently():
    for key, s in SAMPLES.items():
        out = solve_network(s["junctions"], s["roads"])
        assert out["valid"] and out["analysis"]["consistent"]
        assert out["null_space"]["basis_verified"]
        sim = simulate(s["junctions"], s["roads"], {})
        assert sim["checks"]["satisfies_equations"] and sim["checks"]["all_junctions_balanced"]


def test_sample_ranks():
    a = {k: solve_network(v["junctions"], v["roads"])["analysis"] for k, v in SAMPLES.items()}
    assert a["basic"]["solution_type"] == "unique"
    assert a["intermediate"]["nullity"] == 1
    assert a["advanced"]["nullity"] == 2


def test_known_flows_not_variables():
    s = SAMPLES["intermediate"]
    variables, _, A, _ = build_system(s["junctions"], s["roads"])
    known_names = {r["name"] for r in s["roads"] if r["is_known"]}
    assert not known_names & {v["road_name"] for v in variables}
    assert len(A[0]) == len(variables) == 4


def test_negative_flow_validation():
    s = SAMPLES["intermediate"]
    sim = simulate(s["junctions"], s["roads"], {"t": 150})
    assert sim["checks"]["satisfies_equations"] and not sim["checks"]["physically_valid"]
    assert sim["checks"]["negative_roads"]


def test_disconnected_graph():
    js = J("A", "B", "C", "D")
    roads = [road(1, "AB", 1, 2), road(2, "CD", 3, 4)]
    c = analyze_connectivity([1, 2, 3, 4], roads)
    assert c["n_components"] == 2 and not c["is_connected"]
    assert c["incidence_rank"] == 2          # n - c, not n - 1
    assert c["cycle_space_dimension"] == 0   # m - n + c


def test_incidence_rank_and_cycles_connected():
    roads = [road(1, "a", 1, 2), road(2, "b", 2, 3), road(3, "c", 3, 1)]
    out = solve_network(J("A", "B", "C"), roads)
    assert out["analysis"]["rank_A"] == 2 == 3 - 1
    assert out["analysis"]["nullity"] == 1 == 3 - 3 + 1


def test_self_loop_and_parallel_roads():
    roads = [road(1, "loop", 1, 1), road(2, "p1", 1, 2), road(3, "p2", 1, 2)]
    out = solve_network(J("A", "B"), roads)
    assert out["analysis"]["rank_A"] == 1
    assert out["analysis"]["nullity"] == 2


def test_inconsistent_network():
    roads = [road(1, "in", None, 1, 50), road(2, "out", 1, None, 30)]
    out = solve_network(J("A"), roads)
    assert out["analysis"]["solution_type"] == "none"
    assert not out["analysis"]["consistent"]


def test_zero_flow_allowed():
    roads = [road(1, "a", 1, 2, 0), road(2, "b", 2, 1)]
    out = solve_network(J("A", "B"), roads)
    assert out["analysis"]["solution_type"] == "unique"
    assert out["solution"]["general"][0]["expression"] == "0"


def test_invalid_network_reported():
    out = solve_network(J("A"), [road(1, "bad", 1, 9)])
    assert not out["valid"]
