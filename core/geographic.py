"""2D metre-based reference algorithms. No database writes or ID inference."""

from bisect import bisect_right
from itertools import accumulate, pairwise
from math import ceil, dist, isfinite

EPS = 1e-7
CRS = "EPSG:32719"


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def mix(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


class Path:
    def __init__(self, points):
        self.p = [tuple(p) for p in points]
        require(
            len(self.p) >= 2
            and all(len(p) == 2 and all(isfinite(x) for x in p) for p in self.p),
            "invalid path",
        )
        self.m = list(
            accumulate((dist(a, b) for a, b in zip(self.p, self.p[1:])), initial=0.0)
        )
        require(
            all(b - a > EPS for a, b in zip(self.m, self.m[1:])), "zero length edge"
        )
        self.L = self.m[-1]
        self.closed = self.p[0] == self.p[-1]

    def at(self, s):
        require(-EPS <= s <= self.L + EPS, "measure outside path")
        i = max(0, min(len(self.p) - 2, bisect_right(self.m, s) - 1))
        return mix(
            self.p[i], self.p[i + 1], (s - self.m[i]) / (self.m[i + 1] - self.m[i])
        )

    def section(self, s, t):
        if s > t:
            return self.section(t, s)[::-1]
        require(t - s > EPS, "empty selection")
        return (
            [self.at(s)]
            + [p for p, m in zip(self.p, self.m) if s + EPS < m < t - EPS]
            + [self.at(t)]
        )

    def project(self, q):
        # Keep distinct visits to one coordinate. Collapse shared segment endpoints.
        hits = []
        for i, (a, b) in enumerate(zip(self.p, self.p[1:])):
            length = self.m[i + 1] - self.m[i]
            t = min(
                1.0,
                max(
                    0.0, sum((x - u) * (v - u) for x, u, v in zip(q, a, b)) / length**2
                ),
            )
            if 0 < t < 1:
                hits.append((dist(q, mix(a, b, t)), self.m[i] + t * length))
        # A vertex is a local minimum iff no incident ray leads closer.
        for i, p in enumerate(self.p[:-1] if self.closed else self.p):
            neighbors = []
            if i:
                neighbors.append(self.p[i - 1])
            elif self.closed:
                neighbors.append(self.p[-2])
            if i + 1 < len(self.p):
                neighbors.append(self.p[i + 1])
            if all(
                sum((x - u) * (y - u) for x, u, y in zip(q, p, r)) <= 0
                for r in neighbors
            ):
                hits.append((dist(q, p), self.m[i]))
        return sorted(hits)


def densify(p, step):
    out = [p[0]]
    for a, b in pairwise(p):
        n = max(1, ceil(dist(a, b) / step))
        out.extend(mix(a, b, i / n) for i in range(1, n + 1))
    return out


def frechet(a, b):
    row = [float("inf")] * len(b)
    for i, p in enumerate(a):
        diag = float("inf")
        for j, q in enumerate(b):
            above = row[j]
            prev = (
                0
                if i == j == 0
                else min(above, diag, row[j - 1] if j else float("inf"))
            )
            row[j] = max(dist(p, q), prev)
            diag = above
    return row[-1]


def arcs(path, s, t):
    if abs(s - t) <= EPS:
        return
    yield path.section(s, t), False, 1 if s < t else -1
    if path.closed:
        l, r = sorted((s, t))
        pts = [path.at(r)] if r >= path.L - EPS else path.section(r, path.L)
        if l > EPS:
            pts.extend(path.section(0, l)[1:])
        if len(pts) > 1:
            yield (pts if s > t else pts[::-1]), True, 1 if s > t else -1


def candidates(source, paths, radius=2.0, step=1.0, method="curve", side=0):
    require(
        radius >= 0 and step > 0 and method in ("curve", "endpoints"), "invalid policy"
    )
    src = densify(source, step) if method == "curve" else source
    length = sum(map(dist, source, source[1:]))
    for key, p in paths.items():
        ends = [x for x in p.project(src[-1]) if x[0] <= radius]
        for da, s in p.project(src[0]):
            if da > radius:
                break
            for db, t in ends:
                for pts, wrap, sign in arcs(p, s, t):
                    # A large shortcut around a loop is outside this policy.
                    if method == "curve":
                        length2 = sum(map(dist, pts, pts[1:]))
                        if abs(length2 - length) > max(2 * radius, 0.35 * length):
                            continue
                        score = frechet(src, densify(pts, step))
                    else:
                        score = max(da, db)
                    if score <= radius:
                        yield {
                            "target": key,
                            "start_m": s,
                            "end_m": t,
                            "wrap": wrap,
                            "direction": sign,
                            "side": side * sign,
                            "error_mm": round(score * 1000),
                        }


def decide(rows, gap_mm=500):
    require(type(gap_mm) == int and gap_mm >= 0, "invalid margin")
    rows = sorted(
        rows,
        key=lambda x: (x["error_mm"], x["target"], x["start_m"], x["end_m"], x["wrap"]),
    )
    state = (
        "unresolved"
        if not rows
        else "ambiguous"
        if len(rows) > 1 and rows[1]["error_mm"] - rows[0]["error_mm"] <= gap_mm
        else "proposal"
    )
    return {"state": state, "alternatives": rows}


def path_of(r, ring=None):
    require(r["crs"] == CRS, "expected EPSG:32719 (metres)")
    shape = r["shape"]
    if shape["type"] == "LineString":
        require(ring is None, "line has no ring")
        return Path(shape["coordinates"])
    require(type(ring) == int and 0 <= ring < len(shape["coordinates"]), "invalid ring")
    return Path(shape["coordinates"][ring])


def capture(record, selector):
    require(
        set(selector) == {"type", "ring", "from_mm", "to_mm", "side", "intent"}
        and selector["type"] == "rm:path:1",
        "invalid selector",
    )
    require(
        type(selector["side"]) == int and selector["side"] in (-1, 0, 1), "bad side"
    )
    require(selector["intent"] in ("fixed", "follow", "measure"), "bad intent")
    a, b = selector["from_mm"], selector["to_mm"]
    require(
        type(a) == type(b) == int and 0 <= a < b, "expected ordered integer millimetres"
    )
    p = path_of(record, selector["ring"])
    return p.section(a / 1000, b / 1000)


def locate(record, selector, targets, **kwargs):
    fragment = capture(record, selector)
    result = {"original": fragment, "intent": selector["intent"], "crs": CRS}
    if selector["intent"] == "fixed":
        return dict(result, state="fixed", alternatives=[])
    if selector["intent"] == "measure":
        return dict(result, state="needs_calibration", alternatives=[])
    return dict(
        result, **decide(candidates(fragment, targets, side=selector["side"], **kwargs))
    )


def join(parts):
    """Input is an explicitly ordered list of (path, orientation)."""
    points = []
    for p, d in parts:
        require(d in (-1, 1), "direction required")
        seq = p.p[::d]
        require(not points or points[-1] == seq[0], "disconnected chain")
        points.extend(seq[1:] if points else seq)
    return Path(points)


def transfer(s, t, controls):
    """Piecewise affine transfer on a supplied, strictly monotone calibration."""
    require(len(controls) >= 2 and s < t, "invalid calibration")
    sign = 1 if controls[-1][1] > controls[0][1] else -1
    for (a, b), (c, d) in pairwise(controls):
        require(a < c and sign * (d - b) > 0, "non-monotone calibration")

    def f(x):
        for (a, b), (c, d) in pairwise(controls):
            if a <= x <= c:
                return b + (x - a) * (d - b) / (c - a)
        raise ValueError("outside calibration")

    return f(s), f(t)


def bracket(old, mid, new, a, b):
    """Three-node source. Only the flanking vertices have known successors."""
    require(
        0 < mid < len(old.p) - 1
        and 0 <= a < len(new.p)
        and 0 <= b < len(new.p)
        and a != b,
        "bad bracket",
    )
    t = (old.m[mid] - old.m[mid - 1]) / (old.m[mid + 1] - old.m[mid - 1])
    left, right = old.p[mid - 1], old.p[mid + 1]

    def shift(x, y):
        return tuple(b - a for a, b in zip(x, y))

    u, v = shift(left, new.p[a]), shift(right, new.p[b])
    guess = tuple(x + d for x, d in zip(old.p[mid], mix(u, v, t)))
    segment = Path(new.p[min(a, b) : max(a, b) + 1])
    predicted = segment.project(guess)[0][1] + new.m[min(a, b)]
    return {
        "translated": predicted,
        "coherent": predicted if dist(u, v) <= 0.25 else None,
        "one_interior": new.m[(a + b) // 2] if abs(a - b) == 2 else None,
    }
