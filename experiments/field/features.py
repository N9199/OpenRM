"""Local line evidence for calibrated photos. Pixel origin at top left."""

import numpy as np
import cv2
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation


def segments(gray, min_length=30):
    if gray.ndim != 2 or gray.dtype != np.uint8 or min_length <= 0:
        raise ValueError("Expected uint8 grayscale and positive length")
    raw = cv2.createLineSegmentDetector(cv2.LSD_REFINE_STD).detect(gray)[0]
    if raw is None:
        return np.empty((0, 2, 2))
    lines = raw.reshape(-1, 2, 2).astype(float)
    return lines[np.linalg.norm(lines[:, 1] - lines[:, 0], axis=1) >= min_length]


def mismatch(lines, K, axes, pose):
    """Signed angle between each line and projected directions at its midpoint, degrees."""
    dirs = axes @ Rotation.from_euler("YXZ", pose, degrees=True).as_matrix() @ K.T
    rays = dirs[None, :, :2] - lines.mean(1)[:, None, :] * dirs[None, :, 2:]
    delta = lines[:, 1] - lines[:, 0]
    norm = np.linalg.norm(delta, axis=1)[:, None] * np.linalg.norm(rays, axis=-1)
    cross = delta[:, None, 0] * rays[:, :, 1] - delta[:, None, 1] * rays[:, :, 0]
    return np.rad2deg(
        np.arcsin(
            np.clip(
                np.divide(cross, norm, out=np.ones_like(norm), where=norm > 1e-9), -1, 1
            )
        )
    )


def refine(lines, K, axes, prior):
    """Local update only. Freeze family assignments within each robust fit."""
    p = np.array(prior, float)
    for gate in (5, 3, 2, 1.5):
        err = abs(mismatch(lines, K, axes, p))
        label = err.argmin(1)
        idx = np.flatnonzero(err.min(1) < gate)
        if len(idx) < 6:
            return np.array(prior, float)

        def residual(x):
            r = mismatch(lines[idx], K, axes, x)[np.arange(len(idx)), label[idx]]
            return np.r_[r, (x - prior) / np.array([2.0, 1.5, 1.5])]

        p = least_squares(residual, p, loss="soft_l1", f_scale=gate / 3).x
    return p


def sample_edges(lines, points, radius=6, min_span=0):
    """Return nearest line y at each given x, or NaN for missing support."""
    out = np.full(len(points), np.nan)
    d = lines[:, 1] - lines[:, 0]
    for i, (x, y) in enumerate(points):
        select = (
            (abs(d[:, 0]) > min_span)
            & (abs(d[:, 1]) <= 0.35 * abs(d[:, 0]))
            & ((lines[:, 0, 0] - x) * (lines[:, 1, 0] - x) <= 0)
        )
        a = lines[select, 0]
        v = d[select]
        if len(a):
            z = a[:, 1] + (x - a[:, 0]) * v[:, 1] / v[:, 0]
            k = np.argmin(abs(z - y))
            if abs(z[k] - y) <= radius:
                out[i] = z[k]
    return out


def height_bands(lines, K, pose, start, end, limit=27, gate=1.2):
    """Intersect image segments with a vertical wall from start to end in east/south.
    pose is east, south, up, grid yaw, pitch, roll. Return evidence, heights and modes.
    """
    from scipy.signal import find_peaks

    origin = np.asarray(start, float)
    tangent = np.asarray(end, float) - origin
    length = np.linalg.norm(tangent)
    if not length or limit <= 0:
        raise ValueError("Invalid wall extent")
    tangent /= length
    normal = np.array([-tangent[1], tangent[0]])
    direction = np.array([[tangent[0], 0, -tangent[1]]])
    err = abs(mismatch(lines, K, direction, pose[3:]))[:, 0]
    l = lines[err < gate]
    R = Rotation.from_euler("YXZ", pose[3:], degrees=True).as_matrix()
    d = np.c_[l.reshape(-1, 2), np.ones(2 * len(l))] @ np.linalg.inv(K).T @ R.T
    U = d[:, [0, 2, 1]] * [1, -1, -1]
    denom = U[:, :2] @ normal
    t = np.divide(
        (origin - pose[:2]) @ normal,
        denom,
        out=np.zeros_like(denom),
        where=abs(denom) > 1e-8,
    )
    pts = (pose[:3] + t[:, None] * U).reshape(-1, 2, 3)
    h = pts[:, :, 2].mean(1)
    along = (pts[:, :, :2] - origin) @ tangent
    ok = (
        (h > 1)
        & (h < limit)
        & (along.min(1) > 0)
        & (along.max(1) < length)
        & (t.reshape(-1, 2).min(1) > 0)
    )
    grid = np.arange(0, limit, 0.05)
    density = np.zeros_like(grid)
    for height in h[ok]:
        density += np.exp(-0.5 * ((height - grid) / 0.23) ** 2)
    k = find_peaks(density, distance=18, prominence=2)[0]
    return l[ok], h[ok], grid[k]
