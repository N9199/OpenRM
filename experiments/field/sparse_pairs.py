"""Private descriptor matching with a held-out transfer check."""

import base64, json, sys
from itertools import combinations
from concurrent.futures import ThreadPoolExecutor
import cv2 as cv
import numpy as np
from context_geometry import plane_error


def unpack(v):
    raw = base64.b64decode(v["points"], validate=True)
    if len(raw) > 600 * 28:
        raise ValueError("point limit")
    rows = np.frombuffer(raw, np.uint8).reshape(-1, 28)
    xy = rows[:, :4].copy().view("<u2").astype(np.float32)
    if np.any(xy >= [v["w"], v["h"]]):
        raise ValueError("bounds")
    return xy, rows[:, 4:].copy()


def pairs(packet, *, ratio=0.79, distance=55, min_fraction=0.28):
    if packet["schema"] != "openrm.sparse.1":
        raise ValueError("schema")
    feats = list(map(unpack, packet["records"]))

    def one(pair):
        i, j = pair
        x, a = feats[i]
        y, b = feats[j]
        if min(len(a), len(b)) < 10:
            return
        bf = cv.BFMatcher(cv.NORM_HAMMING)
        hits = [
            m
            for m, n in bf.knnMatch(a, b, k=2)
            if m.distance < ratio * n.distance and m.distance < distance
        ]
        if len(hits) < 10:
            return
        rev = bf.match(b[[m.trainIdx for m in hits]], a)
        good = [
            (m.queryIdx, m.trainIdx)
            for m, r in zip(hits, rev)
            if m.queryIdx == r.trainIdx
        ]
        if len(good) < 10:
            return
        idx = np.array(good)
        pts = np.stack([x[idx[:, 0]], y[idx[:, 1]]], axis=1)
        # Deterministic split before robust fitting. Counts refer to pairs, not independent objects.
        test = np.random.default_rng(72).permutation(len(pts)) % 4 == 0
        H, _ = cv.findHomography(pts[~test, 0], pts[~test, 1], cv.USAC_MAGSAC, 3.5)
        if H is None or not np.isfinite(H).all() or np.linalg.matrix_rank(H) < 3:
            return
        err = plane_error(H, pts)
        use = err < 4
        if sum(use & test) < 2 or sum(use & ~test) < 7 or use.mean() < min_fraction:
            return
        hulls = [cv.convexHull(pts[use, k]).reshape(-1, 2) for k in (0, 1)]
        area = min(cv.contourArea(h) for h in hulls)
        if area < 0.009 * 640 * 480:
            return
        return dict(
            pair=[i, j],
            H=H.tolist(),
            points=pts[use].tolist(),
            features=idx[use].tolist(),
            hulls=[h.tolist() for h in hulls],
            candidates=len(pts),
            test=int(test.sum()),
            passed=int(sum(use & test)),
            median=float(np.median(err[use])),
        )

    cv.setNumThreads(1)
    with ThreadPoolExecutor(max_workers=5) as pool:
        return [p for p in pool.map(one, combinations(range(len(feats)), 2)) if p]


if __name__ == "__main__":
    with open(sys.argv[1]) as f:
        print(json.dumps(pairs(json.load(f)), allow_nan=False))
