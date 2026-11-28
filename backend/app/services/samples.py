"""Three sample networks. Only the topology and measured flows are stored here;
every matrix and solution is computed by the engine at request time (nothing hardcoded).
source/dest = None means an external boundary road (traffic entering/leaving the city).
"""

def _r(i, name, s, d, flow=None):
    return {"id": i, "name": name, "source": s, "dest": d,
            "flow": flow, "is_known": flow is not None}

SAMPLES = {
    "basic": {
        "name": "Sample 1 - Basic Loop",
        "description": "3 junctions, 3 roads in a loop. Dependent equations, unique solution.",
        "junctions": [{"id": 1, "name": "A", "x": 80, "y": 120},
                      {"id": 2, "name": "B", "x": 320, "y": 40},
                      {"id": 3, "name": "C", "x": 320, "y": 220}],
        "roads": [_r(1, "R1", 1, 2), _r(2, "R2", 2, 3, 20), _r(3, "R3", 3, 1)],
    },
    "intermediate": {
        "name": "Sample 2 - Split and Merge",
        "description": "4 junctions, 6 roads. Traffic splits at A and merges at D: one free variable.",
        "junctions": [{"id": 1, "name": "A", "x": 60, "y": 150},
                      {"id": 2, "name": "B", "x": 260, "y": 40},
                      {"id": 3, "name": "C", "x": 260, "y": 260},
                      {"id": 4, "name": "D", "x": 460, "y": 150}],
        "roads": [_r(1, "In", None, 1, 100), _r(2, "AB", 1, 2), _r(3, "AC", 1, 3),
                  _r(4, "BD", 2, 4), _r(5, "CD", 3, 4), _r(6, "Out", 4, None, 100)],
    },
    "advanced": {
        "name": "Sample 3 - Ring and Bypass",
        "description": "5 junctions, 8 roads. Contains cycles A-B-C and B-D-E-C: null space dimension 2.",
        "junctions": [{"id": 1, "name": "A", "x": 40, "y": 140},
                      {"id": 2, "name": "B", "x": 220, "y": 40},
                      {"id": 3, "name": "C", "x": 220, "y": 250},
                      {"id": 4, "name": "D", "x": 420, "y": 40},
                      {"id": 5, "name": "E", "x": 420, "y": 250}],
        "roads": [_r(1, "In", None, 1, 80), _r(2, "AB", 1, 2), _r(3, "BC", 2, 3),
                  _r(4, "CA", 3, 1), _r(5, "BD", 2, 4), _r(6, "CE", 3, 5),
                  _r(7, "DE", 4, 5), _r(8, "Out", 5, None, 80)],
    },
}
