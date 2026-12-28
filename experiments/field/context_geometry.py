"""Local image evidence. Pixel units unless explicitly converted."""

import cv2
import numpy as np


def plane_matches(pairs, tolerance=3):
    """Bidirectional transfer guard inside a candidate planar region."""
    if len(pairs) < 6:
        raise ValueError("Insufficient plane support")
    a, b = pairs.transpose(1, 0, 2)
    H, mask = cv2.findHomography(a, b, cv2.USAC_MAGSAC, tolerance)
    if H is None or np.linalg.matrix_rank(H) < 3:
        raise ValueError("Degenerate correspondence set")
    err = plane_error(H, pairs)
    keep = (mask.ravel() > 0) & (err <= tolerance)
    if keep.sum() < 6:
        raise ValueError("No stable consensus")
    return H, keep, err


def plane_error(H, pairs):
    def one(x, y, m):
        q = np.c_[x, np.ones(len(x))] @ m.T
        with np.errstate(divide="ignore", invalid="ignore"):
            e = np.linalg.norm(q[:, :2] / q[:, 2:] - y, axis=1)
        return np.where(np.isfinite(e), e, np.inf)

    a, b = pairs.transpose(1, 0, 2)
    return np.maximum(one(a, b, H), one(b, a, np.linalg.inv(H)))


def visible(samples, depth, segments, near, radii):
    """Test 2D capsule coverage only when the blocker is nearer than a sample.
    Depth can be metric or ordinal but must share a convention across layers."""
    alive = np.ones(len(samples), bool)
    for (a, b), z, r in zip(segments, near, radii, strict=True):
        v = b - a
        t = np.clip((samples - a) @ v / max(v @ v, 1e-12), 0, 1)
        distance = np.linalg.norm(samples - (a + t[:, None] * v), axis=1)
        alive &= ~((distance <= r) & (depth > z))
    return alive


def verticals(lines, boxes, min_length=35, slope=0.08):
    """Longest near-vertical per coarse candidate window, with its region index."""
    d = lines[:, 1] - lines[:, 0]
    x, y = lines.mean(1).T
    use = (abs(d[:, 1]) >= min_length) & (abs(d[:, 0]) <= slope * abs(d[:, 1]))
    out = {}
    for i, (x0, y0, x1, y1) in enumerate(boxes):
        k = np.flatnonzero(use & (x >= x0) & (x <= x1) & (y >= y0) & (y <= y1))
        if len(k):
            out[i] = lines[k[np.argmax(abs(d[k, 1]))]]
    return out


def dark_posts(gray, boxes, threshold=50, min_length=38):
    """Detect connected dark vertical runs. Allow small tilt across a candidate window."""
    found = {}
    for i, (x0, y0, x1, y1) in enumerate(boxes):
        patch = (gray[y0:y1, x0:x1] < threshold).astype("uint8")
        patch = cv2.morphologyEx(patch, cv2.MORPH_OPEN, np.ones((16, 2), np.uint8))
        count, labels, stats, _ = cv2.connectedComponentsWithStats(patch)
        if count < 2:
            continue
        k = 1 + np.argmax(stats[1:, 3])
        if stats[k, 3] < min_length:
            continue
        y, x = np.where(labels == k)
        low, high = y.min(), y.max()
        found[i] = np.array(
            [
                [np.median(x[y <= low + 6]) + x0, low + y0],
                [np.median(x[y >= high - 6]) + x0, high + y0],
            ]
        )
    return found
