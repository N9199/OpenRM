"""Sparse multi-plane benchmark. Input stays local. No geographical writes."""

import sys, json
import numpy as np
import cv2 as cv
from scipy.spatial import Delaunay, QhullError
from sparse_pairs import pairs, unpack
from guided import search, triples, closed
from plane_bundle import (
    observations,
    distinct,
    evaluate,
    anchor_check,
    fit_models,
    stats,
    split,
    matrices,
    proj,
)


def layers(link, features):
    # A second projective consensus is a proposal, never a metric reconstruction.
    i, j = link["pair"]
    ids = np.array(link["points"])
    points = np.stack([features[i][0][ids[:, 0]], features[j][0][ids[:, 1]]], axis=1)
    keep = np.arange(len(ids))
    out = []
    for _ in range(2):
        if len(keep) < 10:
            break
        pts = points[keep]
        H, mask = cv.findHomography(pts[:, 0], pts[:, 1], cv.USAC_MAGSAC, 3.0)
        if H is None or np.linalg.matrix_rank(H) < 3:
            break
        err = np.maximum(
            *[
                np.linalg.norm(
                    cv.perspectiveTransform(pts[:, a][None], h)[0] - pts[:, 1 - a],
                    axis=1,
                )
                for a, h in enumerate([H, np.linalg.inv(H)])
            ]
        )
        idx = err < 3.0
        if (
            idx.sum() < 10
            or min(cv.contourArea(cv.convexHull(pts[idx, a])) for a in [0, 1]) < 2500
        ):
            break
        out.append(dict(indices=keep[idx].tolist(), H=H.tolist()))
        keep = keep[err > 5]
    return out


def shape(K, x, l, c, axis, cut, landmarks=None, divider=None):
    if divider is None:
        labels = split(x, l, axis, cut)
    else:
        labels = tuple(
            (q @ divider[:2] + divider[2] > 1e-6).astype(int)
            for q in (x[0], l[0].mean(axis=1))
        )
    H = matrices(K, c)
    de, le = stats(H, x, l, labels)
    ref, lines = landmarks if landmarks is not None else (x[0], l[0])
    if not len(lines):
        lines = l[0]
    parts = []
    for k, n in enumerate(c[12:].reshape(-1, 3)):
        if k == 0:
            n = n / np.linalg.norm(n)
        px = ref[(labels[0] == k) & (de < 4)]
        ends = lines[(labels[1] == k) & (le < 2.5)].copy()
        # Trim the projected line at the plane division, rather than invent a connection.
        if divider is not None:
            d = ends @ divider[:2] + divider[2]
            if k == 0:
                d = -d
            keep = d.max(axis=1) >= 0
            ends = ends[keep]
            for e, (a, b) in zip(ends, d[keep]):
                if min(a, b) < 0:
                    e[int(b < 0)] += (e[1] - e[0]) * (a if a < 0 else b) / (a - b)
        elif axis >= 0:
            ends = ends[np.any((ends[:, :, axis] > cut) == bool(k), axis=1)]
            for line in ends:
                for a in range(2):
                    if (line[a, axis] > cut) != bool(k):
                        line[a] += (line[1 - a] - line[a]) * (
                            (cut - line[a, axis]) / (line[1 - a, axis] - line[a, axis])
                        )
        uv = np.unique(np.vstack((px, ends.reshape(-1, 2))), axis=0)
        if len(uv) < 4:
            raise ValueError("insufficient vertices")
        rays = np.column_stack((uv, np.ones(len(uv)))) @ np.linalg.inv(K[0]).T
        if min(rays @ n) < 0.1:
            raise ValueError("grazing surface")
        xyz = rays / (rays @ n)[:, None]
        if any(np.min((np.c_[uv, np.ones(len(uv))] @ m.T)[:, 2]) <= 0 for m in H[:, k]):
            raise ValueError("behind camera")
        faces = []
        for tri in Delaunay(uv).simplices:
            q = uv[tri]
            length = max(np.linalg.norm(q - np.roll(q, 1, axis=0), axis=1))
            if length < 100 and abs(np.linalg.det(q[1:] - q[0])) > 0.04 * length**2:
                faces.append(tri.tolist())

        def lift(u):
            a = np.column_stack((u, np.ones(len(u)))) @ np.linalg.inv(K[0]).T
            return (a / (a @ n)[:, None]).tolist()

        parts.append(
            dict(
                xyz=xyz.tolist(),
                faces=faces,
                segments=lift(ends.reshape(-1, 2)),
                points=lift(px),
                normal=n.tolist(),
                projections=[uv.tolist(), *proj(H, uv, np.full(len(uv), k)).tolist()],
            )
        )
    return parts


def summarize(folds):
    out = []
    for i in range(3):
        stats_ = {}
        for field in ["points", "lines"]:
            vals = [e for row in folds for e in row[i][field]]
            stats_[field] = np.percentile(vals, [50, 90]).tolist()
        out.append(stats_)
    return out


def study(packet, seed=None):
    if packet["schema"] != "openrm.sparse.1":
        raise ValueError("invalid schema")
    records = packet["records"]
    feats = list(map(unpack, records))
    links = search(packet, pairs(packet) if seed is None else seed)
    groups = []
    for link in links:
        groups.append(
            dict(
                pair=link["pair"],
                seed=len(link["seed"]),
                proposed=len(link["points"]),
                lines=len(link["lines"]),
                layers=layers(link, feats),
            )
        )
    trials = []
    for ls in triples(links):
        tracks = closed(ls, "points")
        original = closed(ls, "seed")
        indices = [tracks.index(q) for q in original]
        trial = dict(
            views=ls[0]["pair"] + [ls[-1]["pair"][1]],
            initial=len(original),
            guided=len(tracks),
            lines=len(closed(ls, "lines")),
            status="insufficient support",
        )
        trials.append(trial)
        if min(trial["guided"], trial["lines"]) < 20:
            continue
        ids, K, x, l = observations(records, ls)
        x, l, count = distinct(x, l, indices)
        trial.update(distinct=x.shape[1], distinctLines=l.shape[1], anchors=count)
        if min(x.shape[1], l.shape[1]) < 20:
            continue
        try:
            folds = evaluate(K, x, l)
            if not all(m["success"] for f in folds for m in f):
                raise ValueError("nonconvergence")
            landmarks = []
            full = fit_models(K, x, l, landmarks)
            if not all(f[1] for f in full):
                raise ValueError("full fit failed")
            trial.update(
                folds=folds,
                summary=summarize(folds),
                pointTracks=x.tolist(),
                lineTracks=l.tolist(),
                models=[
                    dict(
                        parameters=c.tolist(),
                        axis=axis,
                        cut=cut,
                        parts=shape(K, x, l, c, axis, cut, adjusted),
                    )
                    for (c, _, axis, cut), adjusted in zip(full, landmarks)
                ],
            )
            if count >= 9:
                trial["fixed"] = anchor_check(K, x, l, count)
            trial["status"] = "review only"
        except (ValueError, cv.error, np.linalg.LinAlgError, QhullError) as exc:
            trial["status"] = "withheld"
            trial["error"] = str(exc)
    return dict(
        schema="openrm.planes.1", groups=groups, trials=trials, mapEligible=False
    )


if __name__ == "__main__":
    with open(sys.argv[1]) as stream:
        print(json.dumps(study(json.load(stream)), allow_nan=False))
