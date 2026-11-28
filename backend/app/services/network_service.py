"""Turns a traffic network into a linear system and solves it with the manual engine.

Sign convention (used everywhere):   incoming - outgoing = 0   at every junction.
Known flows move to the right-hand side, so for junction J:

    sum(unknown incoming) - sum(unknown outgoing) = sum(known outgoing) - sum(known incoming)

Only roads with is_known == False become variables. Roads with a missing endpoint
(source or dest is None) are external boundary roads (traffic entering / leaving the city).
"""
from fractions import Fraction

from ..algorithms.graph import analyze_connectivity
from ..mathematics import linalg


def _frac(v):
    if isinstance(v, Fraction):
        return v
    if isinstance(v, int):
        return Fraction(v)
    return Fraction(str(v))  # exact for decimals given as text / float repr


def validate_network(junctions, roads):
    errors = []
    ids = {j["id"] for j in junctions}
    for r in roads:
        for end in ("source", "dest"):
            if r[end] is not None and r[end] not in ids:
                errors.append(f"Road {r['name']}: {end} junction does not exist")
        if r["source"] is None and r["dest"] is None:
            errors.append(f"Road {r['name']}: needs at least one junction endpoint")
        if r.get("is_known") and r.get("flow") is None:
            errors.append(f"Road {r['name']}: marked known but has no flow value")
    return errors


def build_system(junctions, roads):
    """Return variables, equations (with explanations), A and b."""
    unknown = [r for r in roads if not r.get("is_known")]
    var_index = {r["id"]: i for i, r in enumerate(unknown)}
    names = [f"x{i+1}" for i in range(len(unknown))]
    variables = [{"name": names[i], "road_id": r["id"], "road_name": r["name"]}
                 for i, r in enumerate(unknown)]

    A, b, equations = [], [], []
    for j in junctions:
        row = [Fraction(0)] * len(unknown)
        rhs = Fraction(0)
        inc, out = [], []
        for r in roads:
            is_in, is_out = r["dest"] == j["id"], r["source"] == j["id"]
            if is_in:
                inc.append(r)
            if is_out:
                out.append(r)
            if r.get("is_known"):
                f = _frac(r["flow"])
                if is_in:
                    rhs -= f  # known incoming moves to RHS with opposite sign
                if is_out:
                    rhs += f
            else:
                k = var_index[r["id"]]
                if is_in:
                    row[k] += 1
                if is_out:
                    row[k] -= 1  # a self-loop adds +1 and -1 -> 0 (cancels)
        A.append(row)
        b.append(rhs)

        def label(r):
            return f"{r['name']} ({'known ' + linalg.fmt(_frac(r['flow'])) if r.get('is_known') else names[var_index[r['id']]]})"

        lhs = " ".join(
            (("+ " if c > 0 else "- ") + ("" if abs(c) == 1 else linalg.fmt(abs(c))) + names[k])
            for k, c in enumerate(row) if c != 0
        )
        lhs = lhs[2:] if lhs.startswith("+ ") else (("-" + lhs[2:]) if lhs.startswith("- ") else lhs)
        eq_text = f"{lhs or '0'} = {linalg.fmt(rhs)}"
        equations.append({
            "junction_id": j["id"], "junction": j["name"],
            "incoming": [label(r) for r in inc], "outgoing": [label(r) for r in out],
            "equation": eq_text,
            "explanation": (
                f"At {j['name']}: incoming - outgoing = 0. Unknown roads give the coefficients "
                f"(+1 incoming, -1 outgoing); known flows are moved to the right side, "
                f"so the constant is (known outgoing) - (known incoming) = {linalg.fmt(rhs)}."
            ),
        })
    return variables, equations, A, b


def _expr(const, terms):
    """Format const + sum(coef * param) e.g. '100 - t1'."""
    s = linalg.fmt(const) if (const != 0 or not terms) else ""
    for name, c in terms:
        if c == 0:
            continue
        sign = "+" if c > 0 else "-"
        mag = "" if abs(c) == 1 else linalg.fmt(abs(c))
        part = f"{mag}{name}"
        s = (f"{s} {sign} {part}" if s else (part if c > 0 else f"-{part}"))
    return s or "0"


def solve_network(junctions, roads):
    errors = validate_network(junctions, roads)
    if errors:
        return {"valid": False, "errors": errors}
    jids = [j["id"] for j in junctions]
    variables, equations, A, b = build_system(junctions, roads)
    conn = analyze_connectivity(jids, roads)
    n = len(variables)
    out = {
        "valid": True, "variables": variables, "equations": equations,
        "connectivity": conn,
        "matrix": {
            "A": [[linalg.fmt(v) for v in r] for r in A],
            "b": [linalg.fmt(v) for v in b],
            "augmented": [[linalg.fmt(v) for v in r] + [linalg.fmt(bb)] for r, bb in zip(A, b)],
            "shape": [len(A), n],
        },
    }
    if n == 0:
        balanced = all(v == 0 for v in b)
        out["analysis"] = {
            "note": "No unknown flows: every road is known, so we only check conservation.",
            "n_variables": 0, "rank_A": 0, "rank_augmented": 0 if balanced else 1,
            "consistent": balanced, "solution_type": "unique" if balanced else "none",
            "pivot_variables": [], "free_variables": [], "nullity": 0,
            "independent_equations": 0, "n_equations": len(A),
            "dependent_equations": len(A),
            "message": None if balanced else
            "Inconsistent: the known flows do not satisfy flow conservation at some junction.",
        }
        return out

    aug = [r[:] + [bb] for r, bb in zip(A, b)]
    ref, ref_piv, ref_steps = linalg.gaussian_elimination(aug, n)
    rref, rref_piv, rref_steps = linalg.gauss_jordan(aug, n)
    res = linalg.analyze(A, b)
    names = [v["name"] for v in variables]
    out["gaussian"] = {"steps": ref_steps, "ref": ref_steps[-1]["matrix"],
                       "pivots": [[r, c] for r, c in ref_piv]}
    out["gauss_jordan"] = {"steps": rref_steps, "rref": rref_steps[-1]["matrix"],
                           "pivots": [[r, c] for r, c in rref_piv]}

    analysis = {
        "rank_A": res["rank_A"], "rank_augmented": res["rank_aug"], "n_variables": n,
        "pivot_variables": [names[c] for c in res["pivot_cols"]],
        "free_variables": [names[c] for c in res["free_cols"]],
        "consistent": res["consistent"], "solution_type": res["type"],
        "nullity": n - res["rank_A"],
        "independent_equations": res["rank_A"], "n_equations": len(A),
        "dependent_equations": len(A) - res["rank_A"],
    }
    out["analysis"] = analysis

    # Null space (homogeneous system A x = 0) is computed even for inconsistent systems.
    basis, h_rref, h_piv, h_free, h_steps = linalg.null_space(A)
    out["null_space"] = {
        "homogeneous_rref": [[linalg.fmt(v) for v in r] for r in h_rref],
        "free_variables": [names[c] for c in h_free],
        "basis": [[linalg.fmt(v) for v in vec] for vec in basis],
        "basis_verified": all(all(x == 0 for x in linalg.mat_vec(A, vec)) for vec in basis),
        "dimension": len(basis),
        "steps": h_steps,
    }

    if res["type"] == "none":
        analysis["message"] = ("Inconsistent: rank(A) < rank([A|b]). The measured flows contradict "
                               "flow conservation, so no assignment of the unknowns works.")
        return out

    xp = res["particular"]
    params = [f"t{i+1}" if len(res["free_cols"]) > 1 else "t" for i in range(len(res["free_cols"]))]
    pmap = {c: params[i] for i, c in enumerate(res["free_cols"])}
    general = []
    for c in range(n):
        if c in pmap:
            general.append({"variable": names[c], "constant": "0", "terms": [[pmap[c], "1"]],
                            "expression": pmap[c], "is_free": True})
        else:
            terms = []
            for fi, fcol in enumerate(res["free_cols"]):
                coef = res["null_basis"][fi][c]
                terms.append((params[fi], coef))
            general.append({"variable": names[c], "constant": linalg.fmt(xp[c]),
                            "terms": [[p, linalg.fmt(cf)] for p, cf in terms if cf != 0],
                            "expression": _expr(xp[c], terms), "is_free": False})
    out["solution"] = {
        "parameters": params, "particular": [linalg.fmt(v) for v in xp],
        "homogeneous_basis": [[linalg.fmt(v) for v in vec] for vec in res["null_basis"]],
        "general": general,
        "form": "x = xp + " + (" + ".join(f"{p}*v{i+1}" for i, p in enumerate(params)) or "0"),
    }
    # Physical constraints for the simplest valid example: all free params = 0
    if res["type"] == "unique":
        out["simulation_default"] = simulate(junctions, roads, {})
    return out


def simulate(junctions, roads, param_values):
    """Plug free-variable values into the general solution, then validate.

    param_values: {"t": 5} or {"t1": 2, "t2": 3}; unspecified params default to 0.
    Returns flows per road plus three checks: original equations, conservation at each
    junction (recomputed from road flows, independent of the matrix), and non-negativity.
    """
    variables, equations, A, b = build_system(junctions, roads)
    res = linalg.analyze(A, b) if variables else None
    if res is None or not res["consistent"]:
        return {"ok": False, "error": "System has no solution to simulate."}
    names = [v["name"] for v in variables]
    free = res["free_cols"]
    params = [f"t{i+1}" if len(free) > 1 else "t" for i in range(len(free))]
    vals = [_frac(param_values.get(p, 0)) for p in params]
    x = [res["particular"][c] + sum(v * res["null_basis"][i][c] for i, v in enumerate(vals))
         for c in range(len(variables))]

    eq_ok = all(r == bb for r, bb in zip(linalg.mat_vec(A, x), b))
    flow_by_road = {}
    for r in roads:
        flow_by_road[r["id"]] = _frac(r["flow"]) if r.get("is_known") else None
    for v, val in zip(variables, x):
        flow_by_road[v["road_id"]] = val

    conservation = []
    for j in junctions:
        inflow = sum(flow_by_road[r["id"]] for r in roads if r["dest"] == j["id"])
        outflow = sum(flow_by_road[r["id"]] for r in roads if r["source"] == j["id"])
        conservation.append({"junction": j["name"], "in": linalg.fmt(inflow),
                             "out": linalg.fmt(outflow), "balanced": inflow == outflow})
    negatives = [r["name"] for r in roads if flow_by_road[r["id"]] < 0]
    return {
        "ok": True,
        "parameters": {p: linalg.fmt(v) for p, v in zip(params, vals)},
        "flows": {str(rid): linalg.fmt(v) for rid, v in flow_by_road.items()},
        "solution_vector": {n: linalg.fmt(v) for n, v in zip(names, x)},
        "checks": {
            "satisfies_equations": eq_ok,
            "conservation": conservation,
            "all_junctions_balanced": all(c["balanced"] for c in conservation),
            "negative_roads": negatives,
            "physically_valid": not negatives,
        },
        "note": ("Mathematical solution" + (" and physically valid traffic pattern."
                 if not negatives else " but NOT physically valid: roads " + ", ".join(negatives)
                 + " would carry negative traffic.")),
    }
