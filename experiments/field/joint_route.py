"""Relative, calibrated three-camera plane experiment. No pose or image inputs."""

from itertools import combinations
import sys, json
import numpy as np
import cv2 as cv
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
from scipy.spatial import Delaunay, QhullError
from patches import camera, shared_edges
from constrained import vertical
from route import recover


def project(h, xy):
    q = np.c_[xy, np.ones(len(xy))] @ np.asarray(h).T
    return q[:, :2] / np.where(abs(q[:, 2:]) > 1e-9, q[:, 2:], 1e-9)


def transfer(M, uv):
    return np.linalg.norm(project(M, uv[:, 0]) - uv[:, 1], axis=1)


def cycle(links, records, fold=0):
    a, b, c = links
    i, j = a["pair"]
    k = b["pair"][1]
    frames = [i, j, k]
    ab, bc, ac = [dict(p["features"]) for p in links]
    closed = [(u, v, bc[v]) for u, v in ab.items() if v in bc and ac.get(u) == bc[v]]
    U, V, W = [np.array(p["H"]) for p in links]
    pts = np.array(a["points"])[:, 0]
    drift = np.linalg.norm(project(V @ U, pts) - project(W, pts), axis=1)
    state = dict(
        views=frames,
        closed=len(closed),
        cyclePx=float(np.median(drift)),
        status="withheld",
    )
    if len(closed) < 6 or state["cyclePx"] > 3:
        return dict(state, reason="insufficient cycle support")
    if a["status"] != "relative":
        return dict(state, reason="no stable reference plane")
    K = [camera(records[t]) for t in frames]
    inv = [np.linalg.inv(h) for h in K]
    ref = np.array(a["alternatives"][0]["normal"])
    # Evaluation tracks are removed from all three edge sets before refitting.
    split = [set(seq) for seq in zip(*closed[fold::4])]
    train = []
    test = []
    base = []
    for p, (u, v) in zip(links, [(0, 1), (1, 2), (0, 2)]):
        uv = np.array(p["points"])
        keep = np.array(
            [x not in split[u] and y not in split[v] for x, y in p["features"]]
        )
        if keep.sum() < 6:
            return dict(state, reason="undersupported refit")
        train.append(uv[keep])
        test.append(uv[~keep])
        H, _ = cv.findHomography(uv[keep, 0], uv[keep, 1], 0)
        if H is None:
            return dict(state, reason="degenerate refit")
        base.append(H)
    # Derive an orientation prior from the training subset only, on the same solution branch.
    _, _, _, normals = cv.decomposeHomographyMat(inv[1] @ base[0] @ K[0], np.eye(3))
    prior = max((m.ravel() for m in normals), key=lambda q: q @ ref)

    def seed(idx):
        _, Rs, ts, ns = cv.decomposeHomographyMat(
            inv[idx] @ base[0 if idx == 1 else 2] @ K[0], np.eye(3)
        )
        h = np.argmax([ref @ n.ravel() for n in ns])
        return np.r_[Rotation.from_matrix(Rs[h]).as_rotvec(), ts[h].ravel()]

    def matrices(x):
        normal = x[:3] / max(np.linalg.norm(x[:3]), 1e-9)

        def model(m, t):
            return (
                K[t]
                @ (Rotation.from_rotvec(m[:3]).as_matrix() + np.outer(m[3:], normal))
                @ inv[0]
            )

        A = model(x[3:9], 1)
        B = model(x[9:], 2)
        return [A, B @ np.linalg.inv(A), B]

    def residual(x):
        return np.r_[
            np.concatenate(
                [
                    (project(M, r[:, 0]) - r[:, 1]).ravel()
                    for M, r in zip(matrices(x), train)
                ]
            ),
            100 * (np.linalg.norm(x[:3]) - 1),
        ]

    fit = least_squares(
        residual, np.r_[ref, seed(1), seed(2)], loss="soft_l1", max_nfev=150
    )
    free = fit

    # Small baselines make rotation and orientation interchangeable. Bound drift by
    # the observed leave-subset angle of the source pair. Keep the free solution.
    def regularized(x):
        return np.r_[
            residual(x), (x[:3] - prior) / np.deg2rad(max(5, a["worstChange"]))
        ]

    fit = least_squares(
        regularized, np.r_[prior, seed(1), seed(2)], loss="soft_l1", max_nfev=150
    )
    H = matrices(fit.x)
    n = fit.x[:3] / np.linalg.norm(fit.x[:3])

    def error(models):
        return float(
            np.median(np.concatenate([transfer(m, r) for m, r in zip(models, test)]))
        )

    state["free"] = dict(
        error=error(matrices(free.x)),
        change=float(
            np.degrees(
                np.arccos(
                    np.clip((free.x[:3] @ ref) / np.linalg.norm(free.x[:3]), -1, 1)
                )
            )
        ),
    )
    state.update(
        beforePx=error(base),
        afterPx=error(H),
        test=sum(map(len, test)),
        normalChange=float(np.degrees(np.arccos(np.clip(n @ ref, -1, 1)))),
    )
    hull = np.array(a["hulls"][0])
    rays = np.c_[hull, np.ones(len(hull))] @ inv[0].T
    if (
        not fit.success
        or min(rays @ n) < 0.15
        or state["normalChange"] > 25
        or state["afterPx"] > min(3, state["beforePx"])
    ):
        return dict(state, reason="orientation or transfer conflict")
    xyz = rays / (rays @ n)[:, None]
    for m in (fit.x[3:9], fit.x[9:]):
        if np.min((Rotation.from_rotvec(m[:3]).apply(xyz) + m[3:])[:, 2]) <= 0:
            return dict(state, reason="behind camera")
    # Recheck identical source segments against both images, over the same support.
    edgeSets = [
        shared_edges(dict(a, pair=[i, t], H=M.tolist()), records)
        for t, M in [(j, H[0]), (k, H[2])]
    ]
    shared = [e for e in edgeSets[0] if e in edgeSets[1]]
    state["lines"] = len(shared)
    if len(shared) < 3:
        return dict(state, reason="weak line support")
    return dict(
        state,
        status="relative",
        normal=n.tolist(),
        edges=shared,
        transforms=[m.tolist() for m in H],
        poses=fit.x[3:].reshape(2, 6).tolist(),
    )


def grade(v, rows):
    vp = vertical(v)
    if not vp:
        return dict(status="unknown")
    # Measure all edges on one vertical transect where possible.
    x = np.median([(a + c) / 2 for a, _, c, *_ in rows])
    y = np.array([b + (d - b) * (x - a) / (c - a) for a, _, c, b, d in rows])
    h = vp["horizon"] - vp["rollSlope"] * (x - v["w"] / 2)
    result = dict(horizon=h, clearance=float(y.min() - h))
    if min(y) - h < 0.04 * v["h"]:
        return dict(result, status="no ground evidence")
    spacing = np.diff(1 / (y - h))
    cvg = np.std(spacing) / max(1e-9, abs(np.mean(spacing)))
    return dict(
        result,
        groundCV=cvg,
        status="possible flat markings"
        if cvg < 0.32 and vp["medianResidual"] < 1.5
        else "no ground evidence",
    )


def masks(v):
    import base64

    cols = (v["w"] + 31) // 32
    count = cols * ((v["h"] + 31) // 32)
    data = base64.b64decode(v["regions"], validate=True)
    if len(data) != (count + 3) // 4:
        raise ValueError("zone size")
    tags = np.array([(data[j // 4] >> (2 * (j % 4))) & 3 for j in range(count)])
    vp = vertical(v)
    ground = vp["horizon"] if vp and vp["medianResidual"] < 1.5 else 0.5 * v["h"]
    for i, t in enumerate(tags):
        y = 32 * (i // cols) + 16
        if (t == 1 and y > ground) or (t == 3 and y < ground + 0.13 * v["h"]):
            tags[i] = 0
    return tags.reshape(-1, cols)


def segment(p, records, zones, trial=None):
    i, j = p["pair"]
    K = camera(records[i])
    inv = np.linalg.inv(K)
    n = np.array(trial["normal"] if trial else p["alternatives"][0]["normal"])
    edges = trial["edges"] if trial else p["edges"]
    transforms = trial["transforms"][::2] if trial else [p["H"]]
    views = trial["views"] if trial else [i, j]

    def lift(q):
        rays = np.c_[q, np.ones(len(q))] @ inv.T
        return rays / (rays @ n)[:, None]

    # Local support from observed edges and feature inliers, leaving empty space open.
    samples = np.array(edges).reshape(-1, 2)
    pts = np.unique(np.vstack([samples, np.array(p["points"])[:, 0]]), axis=0)
    try:
        tri = Delaunay(pts)
    except QhullError:
        return None
    accepted = []
    skipped = dict(gap=0, appearance=0)
    for t in tri.simplices:
        xy = pts[t]
        lengths = np.linalg.norm(xy - np.roll(xy, 1, axis=0), axis=1)
        area = abs(np.linalg.det(xy[1:] - xy[0])) * 0.5
        if (
            max(lengths) > min(records[i]["w"], records[i]["h"]) * 0.24
            or area < 4
            or area < 0.025 * max(lengths) ** 2
        ):
            skipped["gap"] += 1
            continue
        mid = xy.mean(axis=0)
        probes = np.vstack([mid, (xy + mid) / 2])
        blocks = []
        for k, q in zip(views, [probes] + [project(h, probes) for h in transforms]):
            m = zones[k]
            ids = np.floor(q / 32).astype(int)
            if np.any(ids < 0) or np.any(ids >= [m.shape[1], m.shape[0]]):
                blocks.append(True)
                continue
            vals = m[ids[:, 1], ids[:, 0]]
            blocks.append(np.count_nonzero(vals) >= 3)
        if sum(blocks) >= 2:
            skipped["appearance"] += 1
            continue
        accepted.append(t.tolist())
    if not accepted:
        return None
    # Connected components by shared edges.
    adj = {}
    parent = list(range(len(accepted)))

    def root(a):
        while parent[a] != a:
            a = parent[a]
        return a

    for k, t in enumerate(accepted):
        for edge in combinations(sorted(t), 2):
            if edge in adj:
                parent[root(k)] = root(adj[edge])
            adj[edge] = k
    ids = [root(k) for k in range(len(accepted))]
    sizes = sorted(set(ids))
    used = np.array(accepted)
    area = sum(abs(np.linalg.det(pts[t[1:]] - pts[t[0]])) * 0.5 for t in used)
    original = cv.contourArea(np.float32(p["hulls"][0]))
    # Preserve unclassified or sloping patches. An upward normal alone cannot distinguish a roof from pavement.
    role = (
        "facade-like"
        if abs(n[1]) < 0.45
        else "horizontal candidate"
        if abs(n[1]) > 0.8
        else "unclassified"
    )
    return dict(
        views=views,
        kind="mesh",
        role=role,
        xy=pts.tolist(),
        xyz=lift(pts).tolist(),
        faces=accepted,
        regions=[sizes.index(a) for a in ids],
        skipped=skipped,
        coverage=area / original,
        units="relative",
        mapEligible=False,
        projections=[pts.tolist()] + [project(H, pts).tolist() for H in transforms],
    )


def review(packet, links=None):
    records = packet["records"]
    zones = list(map(masks, records))
    plain = [{k: v for k, v in r.items() if k != "regions"} for r in records]
    baseline = recover(dict(schema=packet["schema"], records=plain), links)
    table = {tuple(p["pair"]): p for p in baseline["patches"]}
    checks = []
    for i, j in table:
        for a, k in table:
            if j != a or (i, k) not in table:
                continue
            triple = [table[i, j], table[j, k], table[i, k]]
            folds = [cycle(triple, records, f) for f in range(4)]
            good = [f for f in folds if f["status"] == "relative"]
            # Require a majority rather than selecting the most favorable holdout.
            check = dict(
                views=[i, j, k],
                folds=folds,
                passes=len(good),
                status="candidate" if len(good) >= 3 else "withheld",
            )
            if good:
                representative = min(
                    good,
                    key=lambda f: abs(
                        f["afterPx"] - np.median([g["afterPx"] for g in good])
                    ),
                )
                check["trial"] = segment(triple[0], records, zones, representative)
            checks.append(check)
    meshes = []
    for p in table.values():
        if p["status"] != "relative":
            continue
        mesh = segment(p, records, zones)
        if mesh:
            meshes.append(mesh)
    grades = {}
    for i, v in enumerate(baseline["before"]["views"]):
        if "flight" in v:
            grades[i] = grade(
                records[i],
                [(a, y, b, c, d) for y, a, b, _, c, d in v["flight"]["rows"]],
            )
    for p in baseline["patterns"]:
        grades[p["view"]] = grade(records[p["view"]], p["rows"])
    return dict(
        schema="openrm.joint.1",
        baseline=baseline,
        checks=checks,
        meshes=meshes,
        grades=grades,
        zones=[z.tolist() for z in zones],
        mapEligible=False,
    )


if __name__ == "__main__":
    with open(sys.argv[1]) as f:
        print(json.dumps(review(json.load(f)), allow_nan=False))
