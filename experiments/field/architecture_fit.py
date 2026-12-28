"""Test observed boundary lines and soft architectural priors on closed triples."""

import numpy as np
from scipy.spatial.transform import Rotation
from constrained import vertical
from plane_bundle import seed, matrices, stats, bundle, split


def up(view, K):
    v = vertical(view)
    if not v or v["medianResidual"] > 1.5:
        return None
    a = np.array([v["rollSlope"], 1.0, (K[1, 2] - v["horizon"]) / K[0, 0]])
    return a / np.linalg.norm(a)


def seam(x, l):
    # Prefer real extended edges with collinear support, balanced observations
    # and few segments crossing the proposed boundary.
    seg = l[0]
    d = seg[:, 1] - seg[:, 0]
    length = np.linalg.norm(d, axis=1)
    best = None
    for line, L in zip(seg, length):
        if L < 25:
            continue
        unit = (line[1] - line[0]) / L
        n = np.array([-unit[1], unit[0]])
        if n[np.argmax(abs(n))] < 0:
            n = -n
        h = line[0] @ n
        axis = np.r_[n, -h]
        sides = assign(x, l, axis)
        if any(min(np.bincount(s, minlength=2)) < 5 for s in sides):
            continue
        dist = seg @ n - h
        support = length[np.max(abs(dist), axis=1) < 5].sum()
        crossing = np.count_nonzero((dist.min(1) < -4) & (dist.max(1) > 4))
        score = (
            support
            / (1 + 0.4 * crossing)
            * min(min(s.mean(), 1 - s.mean()) for s in sides)
        )
        if best is None or score > best[0]:
            best = (score, axis)
    return best[1] if best else None


def assign(x, l, axis):
    if axis is None:
        return split(x, l, -1, 0)
    return tuple(
        (q @ axis[:2] + axis[2] > 1e-6).astype(int) for q in (x[0], l[0].mean(axis=1))
    )


def prior(gravity, crease, K):
    def penalty(c):
        terms = []
        n = c[12:].reshape(-1, 3).copy()
        n[0] /= np.linalg.norm(n[0])
        if gravity[0] is not None:
            g = gravity[0]
            terms.extend(n @ g / np.linalg.norm(n, axis=1) / 0.14)
            for pose, other in zip(c[:12].reshape(-1, 6), gravity[1:]):
                if other is not None:
                    terms.extend(
                        (Rotation.from_rotvec(pose[:3]).apply(g) - other) / 0.075
                    )
        if crease is not None:
            # A shared crease should lift to similar depths on both sides.
            a = -crease[2] * crease[:2]
            b = np.array([-crease[1], crease[0]])
            m = a + b * ((K[0, :2, 2] - a) @ b)
            rays = np.c_[[m - 60 * b, m + 60 * b], np.ones(2)] @ np.linalg.inv(K[0]).T
            terms.extend(rays @ (n[0] - n[1]) / 0.06)
            # Prefer shared depth directions when the two surfaces are nearly parallel.
            terms.extend(np.cross(n[0], n[1]) / 0.25)
        return terms

    return penalty


def candidates(K, x, l, gravity):
    start = seed(K, x)
    edge = seam(x, l)
    out = []
    for cut, use in [(None, False), (None, True), (edge, True)]:
        if cut is None and use and len(out) == 2:
            break
        v = assign(x, l, cut)
        init = start if cut is None else np.r_[out[1][0], out[1][0][-3:]]
        marks = []
        c, ok = bundle(K, x, l, v, init, marks, prior(gravity, cut, K) if use else None)
        out.append((c, ok, cut, marks[0]))
    return out


def holdout(K, x, l, gravity):
    folds = []
    for f in range(4):
        a = np.arange(x.shape[1]) % 4 == f
        b = np.arange(l.shape[1]) % 4 == f
        results = []
        for c, ok, cut, _ in candidates(K, x[:, ~a], l[:, ~b], gravity):
            e = stats(matrices(K, c), x[:, a], l[:, b], assign(x[:, a], l[:, b], cut))
            results.append(
                dict(
                    points=e[0].tolist(),
                    lines=e[1].tolist(),
                    ok=bool(ok),
                    cut=None if cut is None else cut.tolist(),
                )
            )
        folds.append(results)
    return folds


def rhythm(segments, K, normal, gravity):
    # Look for four distinct roughly equally spaced uprights on the fitted plane.
    if gravity is None:
        return []
    axis = np.cross(normal, gravity)
    if np.linalg.norm(axis) < 0.1:
        return []
    axis = axis / np.linalg.norm(axis)
    q = np.array(segments).reshape(-1, 2, 3)
    if not len(q):
        return []
    pos = q @ axis
    keep = np.ptp(pos, axis=1) < 0.12 * np.linalg.norm(q[:, 1] - q[:, 0], axis=1)
    u = np.sort(pos[keep].mean(axis=1) * K[0, 0])
    u = u[np.r_[True, np.diff(u) > 4]] if len(u) else u
    for i, a in enumerate(u):
        for b in u[i + 1 :]:
            step = b - a
            if step >= 12 and all(
                np.min(abs(u - a - t * step)) < 0.08 * step for t in (2, 3)
            ):
                return [float(u[np.argmin(abs(u - a - t * step))]) for t in range(4)]
    return []


def run(packet):
    from sparse_pairs import pairs
    from guided import search
    from chart_fit import evidence

    base = pairs(packet)
    extra = pairs(packet, ratio=0.86, distance=60, min_fraction=0.16)
    seeds = base + [e for e in extra if e["pair"] not in [b["pair"] for b in base]]
    links = search(packet, seeds)
    records = packet["records"]
    result = solve(records, links, evidence(records, links))
    result.update(
        frames=len(records), standard=len(base), extended=len(seeds), links=len(links)
    )
    return result


def solve(records, links, edges):
    from guided import triples, closed
    from plane_bundle import observations, distinct
    from multi_surface import shape
    from chart_fit import chart, components
    from scipy.spatial import QhullError

    charts = []
    trials = []
    rejected = []
    pending = list(components(edges))
    while pending:
        group = pending.pop(0)
        root = max(
            sorted(set(sum(group, ()))),
            key=lambda i: sum(len(group[k][0]) for k in group if i in k),
        )
        try:
            ch = chart(group, root)
            bad = [e["pair"] for e in ch["edges"] if not e["trusted"]]
            if bad:
                rejected.extend(bad)
                good = {k: v for k, v in group.items() if list(k) not in bad}
                pending.extend(components(good))
            else:
                charts.append(ch)
        except (ValueError, np.linalg.LinAlgError) as ex:
            rejected.append(str(ex))
    for ls in triples(links):
        tracks = closed(ls, "points")
        if min(len(tracks), len(closed(ls, "lines"))) < 20:
            continue
        ids, K, x, l = observations(records, ls)
        x, l, _ = distinct(x, l, [tracks.index(t) for t in closed(ls, "seed")])
        if min(x.shape[1], l.shape[1]) < 20:
            continue
        g = [up(records[i], k) for i, k in zip(ids, K)]
        try:
            folds = holdout(K, x, l, g)
            models = []
            for j, (c, ok, cut, marks) in enumerate(candidates(K, x, l, g)):
                if not ok or not all(len(row) > j and row[j]["ok"] for row in folds):
                    break
                parts = shape(K, x, l, c, -1, 0, marks, divider=cut)
                models.append(
                    dict(
                        kind="bundle",
                        views=ids,
                        parts=parts,
                        repeat=[
                            rhythm(p["segments"], K[0], np.array(p["normal"]), g[0])
                            for p in parts
                        ],
                        divider=None if cut is None else cut.tolist(),
                    )
                )
            trials.append(dict(views=ids, folds=folds, models=models))
        except (ValueError, np.linalg.LinAlgError, QhullError) as ex:
            rejected.append(str(ex))
    return dict(charts=charts, trials=trials, rejected=rejected)


if __name__ == "__main__":
    import sys, json

    with open(sys.argv[1]) as f:
        result = run(json.load(f))
    with open(sys.argv[2], "w") as f:
        json.dump(result, f, allow_nan=False)
