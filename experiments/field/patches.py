"""Fit unregistered relative planes. Do not use local surface estimates as map geometry."""

import numpy as np
import cv2 as cv
from constrained import focal


def camera(v):
    f = focal(v)
    return np.array([[f, 0, v["w"] / 2], [0, f, v["h"] / 2], [0, 0, 1]])


def options(H, A, B, rays):
    h = np.linalg.inv(B) @ H @ A
    _, rotations, translations, normals = cv.decomposeHomographyMat(h, np.eye(3))
    out = []
    for R, t, n in zip(rotations, translations, normals):
        n = n.ravel()
        if (rays @ n).min() <= 0:
            continue
        xyz = rays / (rays @ n)[:, None]
        if (xyz @ R.T + t.ravel())[:, 2].min() <= 0:
            continue
        out.append(
            dict(
                normal=n.tolist(),
                translationRatio=float(np.linalg.norm(t)),
                xyz=xyz.tolist(),
            )
        )
    return out


def grid(xyz, size):
    # Orthographic depth in a tight local XY rectangle. No image transform or exact scale in packet.
    xyz = np.array(xyz)
    xy = xyz[:, :2]
    lo = xy.min(axis=0)
    extent = np.ptp(xy, axis=0)
    hull = cv.convexHull(((xy - lo) / extent).astype(np.float32))
    plane = np.linalg.lstsq(np.c_[xy, np.ones(len(xy))], xyz[:, 2], rcond=None)[0]
    cells = []
    for i in range(size):
        for j in range(size):
            uv = ((j + 0.5) / size, (i + 0.5) / size)
            if cv.pointPolygonTest(hull, uv, False) < 0:
                cells.append(0)
                continue
            z = (lo + uv * extent) @ plane[:2] + plane[2]
            cells.append(
                int(
                    np.clip(
                        round((z - xyz[:, 2].mean()) / extent.max() * 64) + 128, 1, 255
                    )
                )
            )
    return bytes(cells)


def solve(p, records):
    i, j = p["pair"]
    A, B = camera(records[i]), camera(records[j])
    hull = np.array(p["hulls"][0])
    rays = np.c_[hull, np.ones(len(hull))] @ np.linalg.inv(A).T
    choices = options(np.array(p["H"]), A, B, rays)
    result = dict(pair=p["pair"], alternatives=choices, status="withheld")
    if len(choices) != 1:
        return dict(result, reason="multiple or missing normals")
    choice = choices[0]
    n = choice["normal"]
    if choice["translationRatio"] < 0.05:
        return dict(result, reason="weak translation")
    if min(rays @ n) < 0.15:
        return dict(result, reason="grazing view")
    pts = np.array(p["points"])
    angles = []
    for k in range(4):
        sample = pts[np.arange(len(pts)) % 4 != k]
        H, _ = cv.findHomography(sample[:, 0], sample[:, 1], 0)
        if H is None:
            return dict(result, reason="degenerate subset")
        alt = options(H, A, B, rays)
        angles.append(
            min(
                [
                    float(np.rad2deg(np.arccos(np.clip(np.dot(n, a["normal"]), -1, 1))))
                    for a in alt
                ],
                default=180,
            )
        )
    result["worstChange"] = max(angles)
    if max(angles) > 20:
        return dict(result, reason="unstable normal")
    return dict(
        result,
        status="relative",
        grids={str(k): list(grid(choice["xyz"], k)) for k in [8, 16]},
    )


def shared_edges(p, records):
    # Restrict transferred segments to support hull and require signed orientation agreement.
    i, j = p["pair"]
    hull = np.float32(p["hulls"][0])
    B = np.array(records[j]["lines"], float)
    if not len(B):
        return []
    c = B[:, :2]
    d = B[:, 2:4]
    e = d - c
    length = np.linalg.norm(e, axis=1)
    unit = e / np.maximum(1, length[:, None])
    H = np.array(p["H"])
    edges = []
    for x, y, u, z, s, _ in records[i]["lines"]:
        if np.hypot(x - u, y - z) < 28:
            continue
        a = np.linspace([x, y], [u, z], 25)
        a = np.array([q for q in a if cv.pointPolygonTest(hull, tuple(q), False) >= 0])
        if len(a) < 2 or np.linalg.norm(a[0] - a[-1]) < 24:
            continue
        ends = np.array([a[0], a[-1]])
        q = cv.perspectiveTransform(ends[None], H)[0]
        diff = q[:, None, :] - c
        dist = np.abs(diff[:, :, 0] * unit[:, 1] - diff[:, :, 1] * unit[:, 0])
        along = (diff * unit).sum(axis=2)
        overlap = np.minimum(length, along.max(axis=0)) - np.maximum(
            0, along.min(axis=0)
        )
        aligned = (
            (dist.max(axis=0) < 3.5)
            & (overlap > np.maximum(15, 0.55 * np.linalg.norm(q[1] - q[0])))
            & (B[:, 4] * s * np.sign(along[1] - along[0]) > 0)
        )
        if aligned.any():
            edges.append(ends.tolist())
    return edges
