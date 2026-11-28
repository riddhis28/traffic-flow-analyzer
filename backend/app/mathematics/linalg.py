"""Manual Gaussian / Gauss-Jordan elimination using exact rational arithmetic.

No NumPy / SymPy is used to solve anything. Fractions avoid floating-point error,
so zero tests are exact (no tolerance needed).
"""
from fractions import Fraction


def to_frac(x):
    return x if isinstance(x, Fraction) else Fraction(x)


def fmt(x):
    x = to_frac(x)
    return str(x.numerator) if x.denominator == 1 else f"{x.numerator}/{x.denominator}"


def _step(op, desc, M):
    return {"operation": op, "description": desc, "matrix": [[fmt(v) for v in r] for r in M]}


def _term(c, r):
    c = to_frac(c)
    return f"R{r}" if c == 1 else f"{fmt(c)}R{r}"


def _eliminate_op(i, f, r):
    sign = "-" if f > 0 else "+"
    return f"R{i+1} -> R{i+1} {sign} {_term(abs(f), r+1)}"


def gaussian_elimination(aug, n_vars):
    """Forward elimination to Row Echelon Form.

    Pivot = first non-zero entry at or below the current row in the pivot column.
    Returns (REF matrix, pivots [(row, col)], steps).
    """
    M = [[to_frac(v) for v in r] for r in aug]
    rows = len(M)
    steps = [_step("initial", "Initial augmented matrix [A | b]", M)]
    pivots = []
    r = 0
    for c in range(n_vars):
        if r >= rows:
            break
        p = next((i for i in range(r, rows) if M[i][c] != 0), None)
        if p is None:
            continue  # no pivot in this column -> free variable
        if p != r:
            M[r], M[p] = M[p], M[r]
            steps.append(_step(f"R{r+1} <-> R{p+1}",
                               f"Column {c+1}: swap rows to bring a non-zero pivot up", M))
        for i in range(r + 1, rows):
            if M[i][c] != 0:
                f = M[i][c] / M[r][c]
                M[i] = [a - f * b for a, b in zip(M[i], M[r])]
                steps.append(_step(_eliminate_op(i, f, r),
                                   f"Eliminate the entry below the pivot in column {c+1}", M))
        pivots.append((r, c))
        r += 1
    steps.append(_step("REF", "Row Echelon Form reached", M))
    return M, pivots, steps


def gauss_jordan(aug, n_vars):
    """Full reduction to Reduced Row Echelon Form. Returns (RREF, pivots, steps)."""
    M = [[to_frac(v) for v in r] for r in aug]
    rows = len(M)
    steps = [_step("initial", "Initial augmented matrix [A | b]", M)]
    pivots = []
    r = 0
    for c in range(n_vars):
        if r >= rows:
            break
        p = next((i for i in range(r, rows) if M[i][c] != 0), None)
        if p is None:
            continue
        if p != r:
            M[r], M[p] = M[p], M[r]
            steps.append(_step(f"R{r+1} <-> R{p+1}", f"Swap rows for pivot in column {c+1}", M))
        pv = M[r][c]
        if pv != 1:
            M[r] = [v / pv for v in M[r]]
            steps.append(_step(f"R{r+1} -> (1/{fmt(pv)})R{r+1}",
                               f"Normalize pivot in column {c+1} to 1", M))
        for i in range(rows):
            if i != r and M[i][c] != 0:
                f = M[i][c]
                M[i] = [a - f * b for a, b in zip(M[i], M[r])]
                where = "above" if i < r else "below"
                steps.append(_step(_eliminate_op(i, f, r),
                                   f"Clear column {c+1} {where} the pivot", M))
        pivots.append((r, c))
        r += 1
    steps.append(_step("RREF", "Reduced Row Echelon Form reached", M))
    return M, pivots, steps


def null_space_from_rref(R, pivots, free_cols, n):
    """One basis vector per free column: free var = 1, other free vars = 0."""
    basis = []
    for f in free_cols:
        v = [Fraction(0)] * n
        v[f] = Fraction(1)
        for r, c in pivots:
            v[c] = -R[r][f]
        basis.append(v)
    return basis


def analyze(A, b):
    """Solution analysis from the RREF of [A | b].

    type is 'unique', 'infinite' or 'none'. For consistent systems also returns a
    particular solution (free variables = 0) and a null-space basis of A.
    """
    n = len(A[0]) if A else 0
    aug = [[to_frac(v) for v in A[i]] + [to_frac(b[i])] for i in range(len(A))]
    R, pivots, _ = gauss_jordan(aug, n)
    pivot_cols = [c for _, c in pivots]
    free_cols = [c for c in range(n) if c not in pivot_cols]
    rank_A = len(pivots)
    inconsistent = any(all(v == 0 for v in row[:n]) and row[n] != 0 for row in R)
    result = {
        "rref": R, "pivots": pivots, "pivot_cols": pivot_cols, "free_cols": free_cols,
        "rank_A": rank_A, "rank_aug": rank_A + (1 if inconsistent else 0),
        "n_vars": n, "consistent": not inconsistent,
    }
    if inconsistent:
        result["type"] = "none"
        return result
    result["type"] = "unique" if not free_cols else "infinite"
    xp = [Fraction(0)] * n
    for r, c in pivots:
        xp[c] = R[r][n]
    result["particular"] = xp
    result["null_basis"] = null_space_from_rref(R, pivots, free_cols, n)
    return result


def null_space(A):
    """Homogeneous system Ax = 0: returns (basis, RREF of [A|0], pivots, free cols, steps)."""
    n = len(A[0]) if A else 0
    aug = [[to_frac(v) for v in row] + [Fraction(0)] for row in A]
    R, pivots, steps = gauss_jordan(aug, n)
    pc = [c for _, c in pivots]
    free = [c for c in range(n) if c not in pc]
    return null_space_from_rref(R, pivots, free, n), R, pivots, free, steps


def mat_vec(A, x):
    return [sum(to_frac(a) * to_frac(v) for a, v in zip(row, x)) for row in A]


def rank(A):
    if not A:
        return 0
    n = len(A[0])
    _, piv, _ = gauss_jordan([[to_frac(v) for v in r] + [Fraction(0)] for r in A], n)
    return len(piv)
