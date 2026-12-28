"""Bidirectional matching and independently sampled transform checks for private replay."""

import numpy as np
import cv2 as cv
from itertools import combinations
from chart_fit import project


def search(feats):
    for i, j in combinations(range(len(feats)), 2):
        x, a = feats[i]
        y, b = feats[j]
        if min(len(a), len(b)) < 12:
            continue
        D = a @ b.T
        ii = np.arange(len(a))
        jj = D.argmax(1)
        sim = D[ii, jj].copy()
        keep = (D.argmax(0)[jj] == ii) & (sim > 0.73)
        D[ii, jj] = -1
        keep &= (1 - sim) < 0.84**2 * (1 - D.max(1))
        if keep.sum() < 10:
            continue
        idx = np.c_[ii[keep], jj[keep]]
        order = np.random.default_rng(731).permutation(len(idx))
        yield i, j, idx[order]


def check(x, y):
    if len(x) < 10:
        return
    test = np.arange(len(x)) % 4 == 0
    H, _ = cv.findHomography(x[~test], y[~test], cv.USAC_MAGSAC, 3.0)
    if H is None or np.linalg.cond(H) > 1e8:
        return

    def errors(H):
        return np.maximum(
            np.linalg.norm(project(H, x) - y, axis=1),
            np.linalg.norm(project(np.linalg.inv(H), y) - x, axis=1),
        )

    mask = errors(H) < 4
    if sum(mask & test) < 2 or sum(mask & ~test) < 7:
        return
    H, _ = cv.findHomography(x[mask], y[mask], 0)
    if H is None or np.linalg.cond(H) > 1e8:
        return
    err = errors(H)
    keep = err < 4
    if sum(keep) < 10:
        return
    hulls = [cv.convexHull(np.float32(p[keep])).reshape(-1, 2) for p in (x, y)]
    areas = [cv.contourArea(h) for h in hulls]
    if min(areas) < 1200 or max(areas) > 10 * min(areas):
        return
    for h, M in zip(hulls, [H, np.linalg.inv(H)]):
        z = h @ M[2, :2] + M[2, 2]
        if min(z) * max(z) <= 0 or np.linalg.det(M) * z[0] <= 0:
            return
    return H, keep, hulls, int(sum(mask & test)), float(np.median(err[keep]))
