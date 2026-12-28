"""Local projective registration. Charts are image coordinates, never world coordinates."""

import cv2 as cv
import numpy as np
from scipy.optimize import least_squares
from patches import shared_edges
from sparse_pairs import unpack


def project(H, x):
    x = np.asarray(x, float)
    p = x @ H[:2, :2].T + H[:2, 2]
    z = x @ H[2, :2] + H[2, 2]
    return p / np.where(abs(z) < 1e-8, 1e-8, z)[..., None]


def evidence(records, links):
    feats = [unpack(r)[0].astype(float) for r in records]
    edges = {}
    for link in links:
        i, j = link["pair"]
        a, b = np.array(link["points"]).T
        x, y = feats[i][a], feats[j][b]
        H, _ = cv.findHomography(x, y, cv.USAC_MAGSAC, 3.5)
        if H is None or np.linalg.cond(H) > 1e8:
            continue
        mask = (np.linalg.norm(project(H, x) - y, axis=1) < 4) & (
            np.linalg.norm(project(np.linalg.inv(H), y) - x, axis=1) < 4
        )
        if mask.sum() < 12:
            continue
        hull = cv.convexHull(np.float32(x[mask])).reshape(-1, 2)
        if cv.contourArea(hull) < 1500:
            continue
        lines = shared_edges(dict(pair=[i, j], H=H, hulls=[hull]), records)
        edges[i, j] = (x[mask], y[mask], np.array(lines).reshape(-1, 2, 2))
    return edges


def components(edges):
    left = set(edges)
    while left:
        nodes = set(min(left))
        while True:
            more = nodes.union(*(e for e in left if nodes.intersection(e)))
            if more == nodes:
                break
            nodes = more
        part = {e: edges[e] for e in sorted(left) if e[0] in nodes}
        left.difference_update(part)
        yield part


def fit(edges, root, fold=-1):
    train = {
        k: (x[np.arange(len(x)) % 4 != fold], y[np.arange(len(x)) % 4 != fold])
        for k, (x, y, _) in edges.items()
    }
    local = {k: cv.findHomography(x, y, 0)[0] for k, (x, y) in train.items()}
    if any(h is None for h in local.values()):
        raise ValueError("degenerate fit")
    base = {root: np.eye(3)}
    while len(base) <= len(set(sum(edges, ()))) - 1:
        opts = [k for k in train if (k[0] in base) != (k[1] in base)]
        if not opts:
            raise ValueError("disconnected")
        i, j = max(opts, key=lambda k: len(train[k][0]))
        H = local[i, j]
        if i in base:
            base[j] = H @ base[i]
        else:
            base[i] = np.linalg.inv(H) @ base[j]
    keys = sorted(set(base) - {root})

    def decode(p):
        return {
            root: base[root],
            **{k: np.r_[a, 1].reshape(3, 3) for k, a in zip(keys, p.reshape(-1, 8))},
        }

    def cost(p):
        m = decode(p)
        return np.concatenate(
            [
                (project(m[j] @ np.linalg.inv(m[i]), x) - y).ravel()
                for (i, j), (x, y) in train.items()
            ]
        )

    start = np.concatenate([(base[k] / base[k][2, 2]).ravel()[:8] for k in keys])
    sol = least_squares(
        cost, start, loss="soft_l1", f_scale=2, x_scale="jac", max_nfev=60
    )
    if not sol.success:
        raise ValueError("chart convergence")
    return local, decode(sol.x)


def chart(edges, root):
    errors = {k: [[], []] for k in edges}
    for fold in range(4):
        local, group = fit(edges, root, fold)
        for (i, j), (x, y, _) in edges.items():
            for arr, H in zip(
                errors[i, j], [local[i, j], group[j] @ np.linalg.inv(group[i])]
            ):
                arr.extend(
                    np.linalg.norm(project(H, x[fold::4]) - y[fold::4], axis=1).tolist()
                )
    _, m = fit(edges, root)
    details = []
    for (i, j), (x, y, lines) in edges.items():
        H = m[j] @ np.linalg.inv(m[i])
        q = project(H, x)
        ok = np.linalg.norm(q - y, axis=1) < 4
        a = np.linalg.inv(m[i])
        # Suppress infinite or far extrapolations of weakly attached views.
        pts = project(a, x[ok])
        seg = project(a, lines)
        trusted = (
            np.percentile(errors[i, j][1], 90) < 6
            and len(pts) >= 10
            and np.max(abs(pts)) < 1600
            and np.all(abs(seg) < 1600)
        )
        details.append(
            dict(
                pair=[i, j],
                errors=errors[i, j],
                points=pts.tolist(),
                segments=seg.tolist(),
                trusted=bool(trusted),
            )
        )
    return dict(
        root=root,
        views=sorted(m),
        maps=[m[i].tolist() for i in sorted(m)],
        edges=details,
    )
