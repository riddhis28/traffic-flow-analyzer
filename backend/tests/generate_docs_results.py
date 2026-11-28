"""Prints the sample-network results section for the documentation, computed live."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from app.services.samples import SAMPLES
from app.services.network_service import solve_network, simulate

def mat(rows, aug=False):
    out = []
    for r in rows:
        cells = list(r)
        out.append("[ " + "  ".join(f"{c:>4}" for c in cells[:-1]) + (" | " + f"{cells[-1]:>4}" if aug else f"  {cells[-1]:>4}") + " ]")
    return "\n".join(out)

for key, s in SAMPLES.items():
    r = solve_network(s["junctions"], s["roads"]); a = r["analysis"]
    print(f"### {s['name']}\n\n{s['description']}\n")
    print("Unknowns: " + ", ".join(f"{v['name']} = {v['road_name']}" for v in r["variables"]) + "\n")
    print("Equations:\n```\n" + "\n".join(f"{e['junction']}: {e['equation']}" for e in r["equations"]) + "\n```\n")
    print("Augmented matrix [A | b]:\n```\n" + mat(r["matrix"]["augmented"], True) + "\n```\n")
    print("RREF:\n```\n" + mat(r["gauss_jordan"]["rref"], True) + "\n```\n")
    print(f"rank(A) = {a['rank_A']}, rank([A|b]) = {a['rank_augmented']}, unknowns = {a['n_variables']}, "
          f"pivot = {a['pivot_variables']}, free = {a['free_variables']}, type = {a['solution_type']}\n")
    print("General solution:\n```\n" + "\n".join(f"{g['variable']} = {g['expression']}" for g in r["solution"]["general"]) + "\n```\n")
    print(f"Null space basis ({r['null_space']['dimension']}-dimensional, A*v = 0 verified: {r['null_space']['basis_verified']}): "
          + "; ".join("(" + ", ".join(v) + ")" for v in r["null_space"]["basis"]) + "\n")
    c = r["connectivity"]
    print(f"Connectivity (BFS): connected = {c['is_connected']}, incidence rank = {c['incidence_rank']}, independent cycles = {c['cycle_space_dimension']}\n")
