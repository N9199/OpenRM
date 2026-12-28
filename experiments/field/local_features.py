"""Optional local-only preview extraction benchmark. Never upload descriptors."""

import cv2 as cv
import numpy as np


def features(gray, limit=500):
    if gray.ndim != 2 or max(gray.shape) > 640:
        raise ValueError("expected grayscale preview <=640 px")
    keys, d = cv.SIFT_create(nfeatures=limit, contrastThreshold=0.024).detectAndCompute(
        gray, None
    )
    if not keys:
        return np.empty((0, 2), np.float32), np.empty((0, 128), np.float32)
    ids = []
    seen = set()
    for i, k in enumerate(keys):
        pos = tuple(round(x / 2) for x in k.pt)
        if pos not in seen:
            ids.append(i)
            seen.add(pos)
    d = d[ids]
    return np.float32([keys[i].pt for i in ids]), np.sqrt(
        d / np.maximum(1, d.sum(axis=1, keepdims=True))
    )


def arcs(gray):
    """Return short contour chains with enough curvature for a candidate arch."""
    chains, _ = cv.findContours(
        cv.Canny(gray, 65, 150), cv.RETR_LIST, cv.CHAIN_APPROX_NONE
    )
    out = []
    for c in chains:
        if len(c) < 50:
            continue
        pts = c[:, 0].astype(float)
        # Ignore corners and split at reversals.
        step = 6
        d = pts[step:] - pts[:-step]
        bends = np.where(np.sum(d[:-step] * d[step:], axis=1) < 18)[0] + step
        cuts = np.r_[0, bends, len(pts)]
        for start, end in zip(cuts[:-1], cuts[1:]):
            if end - start < 50:
                continue
            p = pts[start:end]
            if len(p) < 50 or np.ptp(p[:, 0]) < 35:
                continue
            z = p - p.mean(0)
            a, b, f = np.linalg.lstsq(
                np.c_[2 * z, np.ones(len(p))], (z * z).sum(1), rcond=None
            )[0]
            radius = np.sqrt(max(0, f + a * a + b * b))
            if not 24 < radius < 175:
                continue
            v = z - [a, b]
            ang = np.arctan2(-v[:, 1], v[:, 0])
            if np.median(abs(np.linalg.norm(v, axis=1) - radius)) > 1.6:
                continue
            if np.mean(v[:, 1] < 0) < 0.8 or np.ptp(np.unwrap(ang)) < 1.1:
                continue
            out.append(p[::3].tolist())
    return sorted(out, key=len, reverse=True)[:12]


def keyframes(grays, cap=5):
    """Stream small grayscale video frames. Avoid storing the clip or treating every frame as independent."""
    if cap < 1:
        return
    anchor = None
    chosen = 0
    for i, im in enumerate(grays):
        if im.ndim != 2 or max(im.shape) > 640 or im.dtype != np.uint8:
            raise ValueError("expected grayscale uint8 preview")
        if anchor is not None:
            if im.shape != anchor.shape:
                raise ValueError("frame dimensions changed")
            b, ok, _ = cv.calcOpticalFlowPyrLK(anchor, im, a, None)
            back, ok2, _ = cv.calcOpticalFlowPyrLK(im, anchor, b, None)
            keep = (
                (ok.ravel() > 0)
                & (ok2.ravel() > 0)
                & (np.linalg.norm((back - a).reshape(-1, 2), axis=1) < 1.5)
            )
            if sum(keep) < max(15, len(a) // 3):
                continue
            motion = np.median(np.linalg.norm((b - a).reshape(-1, 2)[keep], axis=1))
            if motion < 0.045 * max(im.shape):
                continue
        p = cv.goodFeaturesToTrack(im, 160, 0.015, 7)
        if p is None or len(p) < 20:
            continue
        anchor = im.copy()
        a = p
        yield i
        chosen += 1
        if chosen >= cap:
            return
