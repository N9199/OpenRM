"""Local two-view architectural proposals. Caller supplies masks and camera priors."""

import numpy as np
import cv2
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation


def match(a, b, mask_a, mask_b, ratio=0.76):
    sift = cv2.SIFT_create(nfeatures=18000)
    p, x = sift.detectAndCompute(a, mask_a)
    q, y = sift.detectAndCompute(b, mask_b)
    if min(len(p), len(q)) < 2:
        return np.empty((0, 2, 2))

    def good(u, v):
        return {
            m.queryIdx: m.trainIdx
            for m, n in cv2.BFMatcher().knnMatch(u, v, k=2)
            if m.distance < ratio * n.distance
        }

    rev = good(y, x)
    pairs = [(p[i].pt, q[j].pt) for i, j in good(x, y).items() if rev.get(j) == i]
    return np.unique(np.array(pairs).reshape(-1, 2, 2), axis=0)


def rays(uv, K, p):
    R = Rotation.from_euler("YXZ", p[3:], degrees=True).as_matrix()
    d = np.c_[uv, np.ones(len(uv))] @ np.linalg.inv(K).T @ R.T
    return d[:, [0, 2, 1]] * [1, -1, -1]


def hit(uv, K, p, origin, normal, offset):
    d = rays(uv, K, p)
    den = d @ normal
    t = np.divide(
        (origin - p[:3]) @ normal + offset,
        den,
        out=np.full(len(d), np.nan),
        where=abs(den) > 1e-8,
    )
    return p[:3] + np.where(t > 0, t, np.nan)[:, None] * d


def project(xyz, K, p):
    R = Rotation.from_euler("YXZ", p[3:], degrees=True).as_matrix()
    u = (xyz - p[:3])[:, [0, 2, 1]] * [1, -1, -1] @ R @ K.T
    return u[:, :2] / np.where(u[:, 2:] > 0, u[:, 2:], np.nan)


def transfer(pairs, K, poses, origin, normal, offset):
    errors = []
    for i in (0, 1):
        xyz = hit(pairs[:, i], K, poses[i], origin, normal, offset)
        errors.append(project(xyz, K, poses[1 - i]) - pairs[:, 1 - i])
    return np.stack(errors, axis=1)


def fit_faces(
    pairs,
    K,
    poses,
    origin,
    normal,
    groups,
    scales=(2, 2, 0.15, 0.45, 0.3, 0.3),
    pixel=2.0,
):
    """Group zero fixes wall depth. Additional parallel faces have soft zero offsets."""
    groups = np.asarray(groups, dtype=int)
    poses = np.asarray(poses, float)
    if (
        len(pairs) < 8
        or len(groups) != len(pairs)
        or set(groups) != set(range(max(groups) + 1))
    ):
        raise ValueError("Need matches on reference wall and contiguous groups")

    def unpack(x):
        return poses + x[:12].reshape(2, 6) * scales, np.r_[0.0, x[12:]]

    def residual(x):
        p, offset = unpack(x)
        err = transfer(pairs, K, p, origin, normal, offset[groups])
        return np.r_[np.nan_to_num(err, nan=1e4).ravel() / pixel, x]

    opt = least_squares(
        residual, np.zeros(12 + max(groups)), loss="cauchy", f_scale=2, bounds=(-5, 5)
    )
    if not opt.success:
        raise RuntimeError(opt.message)
    return unpack(opt.x)


def guard_pairs(original, candidate, projections, limit=1.0):
    """Reject a proposed pair if the worst view gets worse or fails cheirality."""

    def score(pair):
        a, b = projections
        q = cv2.triangulatePoints(
            a, b, *[np.ascontiguousarray(x.T, dtype=float) for x in pair]
        )
        with np.errstate(divide="ignore", invalid="ignore"):
            uv = np.asarray(projections) @ (q / q[3])
            err = np.linalg.norm(
                (uv[:, :2] / uv[:, 2:]).transpose(0, 2, 1) - pair, axis=2
            ).max(0)
        return np.where(np.isfinite(err) & (uv[:, 2] > 0).all(0), err, np.inf)

    baseline = score(original)
    test = score(candidate)
    accept = (test <= limit) & (test <= baseline)
    return np.where(accept[None, :, None], candidate, original), accept, baseline, test
