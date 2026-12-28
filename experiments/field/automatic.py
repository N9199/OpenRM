import numpy as np
from itertools import combinations


def stairs(v):
    w, h = v["w"], v["h"]
    scale = max(w, h)
    # Collapse parallel fragments by height, retain strongest long edges.
    lines = []
    for x, y, u, z, sg, c in v["lines"]:
        if sg < 0 and u - x > w * 0.09 and abs(z - y) < 0.2 * (u - x):
            lines.append(((y + z) / 2, x, u, c * (u - x), y, z))
    kept = []
    for l in sorted(lines, key=lambda x: -x[3]):
        if all(abs(l[0] - p[0]) > 0.005 * scale for p in kept):
            kept.append(l)
    kept = kept[:64]  # Bound the interval search on textured facades.
    kept.sort()
    # bottom-up projective sequences with no predefined row count
    candidates = []
    for start, end in combinations(range(len(kept)), 2):
        group = kept[start : end + 1]
        if len(group) < 6:
            continue
        Y = np.array([r[0] for r in group])
        d = np.diff(Y)
        if Y[-1] < 0.41 * h or Y[-1] - Y[0] < 0.075 * h or d.max() > scale * 0.125:
            continue
        fit = np.polyfit(np.arange(len(d)), 1 / np.sqrt(d), 1)
        pred = np.polyval(fit, np.arange(len(d)))
        if pred[-1] <= 0:
            continue
        error = np.sqrt(np.mean((1 - d * pred**2) ** 2))
        ratio = pred[0] / pred[-1]
        if not 1.02 < ratio < 2.6 or error > 0.24:
            continue
        left = np.array([r[1] for r in group])
        right = np.array([r[2] for r in group])
        support = np.mean((left <= np.median(right)) & (right >= np.median(left)))
        if (
            support < 0.72
            or np.median(right - left) < 0.16 * w
            or np.median(Y) < 0.33 * h
        ):
            continue
        # Reject isolated wall fragments at a plausible elevation.
        mid = np.median((left + right) / 2)
        revised = []
        for r in group:
            alternatives = [
                p
                for p in lines
                if abs(p[0] - r[0]) <= scale * 0.005
                and p[1] - 0.05 * w <= mid <= p[2] + 0.05 * w
            ]
            revised.append(max(alternatives, key=lambda p: p[3]) if alternatives else r)
        group = revised
        if any(r[2] < np.median(left) or r[1] > np.median(right) for r in group):
            continue
        score = len(group) * (1 - error) * support
        candidates.append((score, group, ratio, error))
    return max(candidates, key=lambda x: x[0], default=None)


def signs(v):
    w, h = v["w"], v["h"]
    out = []
    for x, y, u, z, n in v["blue"]:
        L = u - x
        if not (
            0.12 * w < L < 0.6 * w and 2 < L / (z - y) < 9 and 0.14 * h < y < 0.75 * h
        ):
            continue
        edges = [
            (i, a, b, c, d)
            for i, (a, b, c, d, *_) in enumerate(v["lines"])
            if d - b > L * 0.8
            and abs(c - a) < 0.18 * (d - b)
            and b < z
            and d > y + L * 0.52
        ]
        left = [a for a in edges if abs(a[1] - x) < L * 0.32]
        right = [a for a in edges if abs(a[1] - u) < L * 0.32]
        if left and right:
            pair = [
                min(left, key=lambda a: abs(a[1] - x)),
                min(right, key=lambda a: abs(a[1] - u)),
            ]
            out.append(dict(box=[x, y, u, z], sides=[a[0] for a in pair]))
    return out


def columns(v):
    w, h = v["w"], v["h"]
    out = []
    for x, y, u, z in v["dark"]:
        if (
            z - y < h * 0.22
            or z < 0.42 * h
            or y > 0.6 * h
            or u - x > min(w * 0.135, (z - y) * 0.2)
            or u == x
        ):
            continue
        if all(abs((x + u - a - c) / 2) > 0.05 * w for a, b, c, d in out):
            out.append([x, y, u, z])
    return out


def panels(v):
    for s in signs(v):
        x, y, u, z = s["box"]
        a, b = (v["lines"][k] for k in s["sides"])
        width = b[0] - a[0]
        heights = [l[3] - l[1] for l in (a, b)]
        if min(heights) < 0.65 * max(heights) or a[4] >= 0 or b[4] <= 0:
            continue
        yield dict(
            **s,
            shape=[
                (u - x) / width,
                sum(heights) / (2 * width),
                (z - y) / width,
                (y - min(a[1], b[1])) / width,
            ],
        )


def matches(views):
    # Reciprocal nearest neighbors across different records, ambiguity veto.
    pool = [
        (i, j, s["shape"])
        for i, v in enumerate(views)
        for j, s in enumerate(v["panels"])
    ]
    choices = {}
    for i, j, x in pool:
        options = sorted(
            (float(np.linalg.norm(np.subtract(x, y) / [0.2, 0.7, 0.35, 0.35])), (k, l))
            for k, l, y in pool
            if k != i
        )
        if (
            options
            and options[0][0] < 1.35
            and (len(options) == 1 or options[0][0] < 0.8 * options[1][0])
        ):
            choices[i, j] = options[0]
    for a, (error, b) in choices.items():
        if a < b and choices.get(b, (None, None))[1] == a:
            yield dict(
                pair=[a, b],
                distance=error,
                shape=np.mean(
                    [views[i]["panels"][j]["shape"] for i, j in (a, b)], axis=0
                ).tolist(),
            )


def metric(v, rows, ratio):
    # Experimental regular flight, longitudinal floor seams, central projection.
    w, h = v["w"], v["h"]
    bottom = rows[-1][0]
    bases = [
        (u - x, (y + z) / 2)
        for x, y, u, z, s, _ in v["lines"]
        if s > 0
        and u - x > 0.2 * w
        and abs(z - y) < 0.06 * (u - x)
        and bottom < (y + z) / 2 < bottom + np.median(np.diff([r[0] for r in rows]))
    ]
    if not bases:
        return None
    foot = max(bases)[1]
    rays = [
        ((u - x) / (z - y), x, y)
        for x, y, u, z, *_ in v["lines"]
        if y > bottom + 0.01 * h and z - y > 0.025 * h and abs(x - u) < z - y
    ]
    if len(rays) < 4:
        return None
    f = v.get("eq", 26) * np.hypot(w, h) / np.hypot(36, 24)

    def solve(sample):
        q, x, y = np.array(sample).T
        if min(q) >= 0 or max(q) <= 0:
            return None
        A = np.c_[np.ones(len(q)), -q]
        vx, hy = np.linalg.lstsq(A, x - y * q, rcond=None)[0]
        if not 0.1 * w < vx < 0.9 * w or not 0.15 * h < hy < foot - 0.02 * h:
            return None

        def slope(t):
            return np.tan(np.arctan((t - h / 2) / f) - np.arctan((hy - h / 2) / f))

        z = 1.6 / slope(foot)
        return dict(
            horizon=hy, run=z * (ratio - 1), rise=1.6 - slope(rows[0][0]) * z * ratio
        )

    return dict(
        trial=solve(rays),
        omitOne=[solve(rays[:i] + rays[i + 1 :]) for i in range(len(rays))],
        foot=foot,
        eye=1.6,
        eq=v.get("eq", 26),
        fallback="eq" not in v,
    )


def view(v):
    out = dict(panels=list(panels(v)), uprights=columns(v), relations=[])
    st = stairs(v)
    if not st:
        return out
    _, rows, ratio, error = st
    top, bottom = rows[0][0], rows[-1][0]
    # Local image support only. No assumption that fragments span the whole flight.
    l, r = (
        np.percentile([a[1] for a in rows], 10),
        np.percentile([a[2] for a in rows], 90),
    )
    side = []
    for x, y, u, z in v["dark"]:
        if min(bottom, z) - max(top, y) > 0.65 * (bottom - top) and (u < l or x > r):
            side.append([x, y, u, z])
    edges = out["relations"]
    edges.extend([["flight", "connects", "lower"], ["flight", "connects", "upper"]])
    walls = []
    for name, group in [
        ("left", [a for a in side if a[2] < l]),
        ("right", [a for a in side if a[0] > r]),
    ]:
        if len(group) >= 3 and sum(u - x for x, y, u, z in group) > 0.1 * v["w"]:
            walls.append(dict(side=name, spans=group))
            edges.append([name, "besideInImage", "flight"])
    out["flight"] = dict(
        rows=rows,
        depthRatio=ratio,
        spacingError=error,
        span=[l, r],
        screens=walls,
        metric=metric(v, rows, ratio),
    )
    return out


def reconstruct(packet):
    if packet["schema"] != "openrm.lines.1":
        raise ValueError("schema")
    views = []
    for v in packet["records"]:
        if (
            set(v) - {"w", "h", "eq", "lines", "blue", "dark"}
            or not 8 <= v.get("eq", 26) <= 400
        ):
            raise ValueError("record")
        if not 20 <= min(v["w"], v["h"]) <= max(v["w"], v["h"]) <= 1280:
            raise ValueError("size")
        for k, n, m in [("lines", 6, 400), ("blue", 5, 20), ("dark", 4, 120)]:
            if len(v[k]) > m or any(
                len(a) != n
                or not all(isinstance(x, (float, int)) and abs(x) <= 1e6 for x in a)
                or (k == "blue" and a[3] <= a[1])
                for a in v[k]
            ):
                raise ValueError(k)
        views.append(view(v))
    return dict(schema="openrm.hypotheses.1", views=views, links=list(matches(views)))


if __name__ == "__main__":
    import json, sys

    with open(sys.argv[1]) as stream:
        print(json.dumps(reconstruct(json.load(stream)), allow_nan=False))
