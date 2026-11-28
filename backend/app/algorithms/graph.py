"""Graph / DSA part of the project: adjacency lists and breadth-first search.

Roads with a missing endpoint (None) are external boundary roads: they carry traffic
into or out of the modelled city, so they are ignored for connectivity and for the
internal-graph rank formula.
"""
from collections import deque


def build_adjacency(junction_ids, roads):
    """Return (directed, undirected) adjacency lists: {junction_id: [neighbour ids]}."""
    directed = {j: [] for j in junction_ids}
    undirected = {j: [] for j in junction_ids}
    for r in roads:
        s, d = r["source"], r["dest"]
        if s is None or d is None or s == d:
            continue  # boundary roads and self-loops do not connect distinct junctions
        directed[s].append(d)
        undirected[s].append(d)
        undirected[d].append(s)
    return directed, undirected


def bfs(adj, start):
    """Standard BFS. Returns (visit order, distance map)."""
    order, dist = [], {start: 0}
    q = deque([start])
    while q:
        u = q.popleft()
        order.append(u)
        for v in adj[u]:
            if v not in dist:
                dist[v] = dist[u] + 1
                q.append(v)
    return order, dist


def connected_components(adj):
    seen, comps = set(), []
    for j in adj:
        if j not in seen:
            order, _ = bfs(adj, j)
            seen.update(order)
            comps.append(order)
    return comps


def analyze_connectivity(junction_ids, roads):
    directed, undirected = build_adjacency(junction_ids, roads)
    comps = connected_components(undirected)
    internal = [r for r in roads if r["source"] is not None and r["dest"] is not None]
    n, m, c = len(junction_ids), len(internal), len(comps)
    info = {
        "adjacency_list": {str(k): [str(x) for x in v] for k, v in directed.items()},
        "components": [[str(x) for x in comp] for comp in comps],
        "n_components": c,
        "is_connected": c <= 1,
        "internal_roads": m,
        "boundary_roads": len(roads) - m,
        # Incidence-matrix facts for the internal graph (self-loops give zero columns).
        "incidence_rank": n - c if n else 0,
        "cycle_space_dimension": m - n + c if n else 0,
    }
    if junction_ids:
        order, dist = bfs(directed, junction_ids[0])
        info["bfs_from"] = str(junction_ids[0])
        info["reachable_directed"] = [str(x) for x in order]
        info["all_reachable_directed"] = len(order) == n
    return info
