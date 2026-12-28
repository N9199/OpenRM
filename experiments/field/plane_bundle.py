"""Plane-constrained bundle adjustment. First camera and first plane distance fix the gauge."""

import numpy as np
import cv2 as cv
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
from patches import camera
from guided import closed, unpack


def observations(records, links):
    ids = links[0]["pair"] + [links[2]["pair"][1]]
    cameras = [camera(records[i]) for i in ids]
    x = np.array(
        [
            unpack(records[i])[0][list(t)]
            for i, t in zip(ids, zip(*closed(links, "points")))
        ],
        float,
    )
    l = np.array(
        [
            np.asarray(records[i]["lines"])[list(t), :4]
            for i, t in zip(ids, zip(*closed(links, "lines")))
        ],
        float,
    )
    return ids, np.array(cameras), x, l.reshape(3, -1, 2, 2)


def seed(K, x):
    mats = []
    for j in [1, 2]:
        H, _ = cv.findHomography(x[0], x[j], cv.USAC_MAGSAC, 3.0)
        if H is None:
            raise ValueError("degenerate support")
        _, Rs, ts, ns = cv.decomposeHomographyMat(
            np.linalg.inv(K[j]) @ H @ K[0], np.eye(3)
        )
        mats.append(
            [
                (Rotation.from_matrix(r).as_rotvec(), t.ravel(), n.ravel())
                for r, t, n in zip(Rs, ts, ns)
                if n[2, 0] > 0.12
            ]
        )
    if not all(mats):
        raise ValueError("ambiguous rotation")
    a, b = max(
        ((a, b) for a in mats[0] for b in mats[1]),
        key=lambda z: z[0][2] @ z[1][2] + 0.25 * (z[0][2][2] + z[1][2][2]),
    )
    return np.r_[a[0], a[1], b[0], b[1], a[2]]


def split(x, l, axis, cut):
    def labels(q):
        return (q[:, axis] > cut).astype(int) if axis >= 0 else np.zeros(len(q), int)

    return labels(x[0]), labels(l[0].mean(axis=1))


def normals(l):
    d = l[:, :, 1] - l[:, :, 0]
    return (
        d[:, :, [1, 0]]
        * [1, -1]
        / np.maximum(1, np.linalg.norm(d, axis=2, keepdims=True))
    )


def matrices(K, c):
    r = Rotation.from_rotvec(c[:12].reshape(2, 6)[:, :3]).as_matrix()
    t = c[:12].reshape(2, 6)[:, 3:]
    n = c[12:].reshape(-1, 3).copy()
    n[0] /= max(np.linalg.norm(n[0]), 1e-8)
    return (
        K[1:, None]
        @ (r[:, None] + t[:, None, :, None] * n[None, :, None, :])
        @ np.linalg.inv(K[0])
    )


def proj(H, xy, labels):
    q = np.einsum("knij,nj->kni", H[:, labels], np.column_stack((xy, np.ones(len(xy)))))
    return q[:, :, :2] / np.where(abs(q[:, :, 2:]) > 1e-8, q[:, :, 2:], 1e-8)


def errors(H, x, l, labels):
    p, q = labels
    dx = proj(H, x[0], p) - x[1:]
    dl = proj(H, l[0].reshape(-1, 2), q.repeat(2)).reshape(2, -1, 2, 2) - l[1:, :, :1]
    return dx, (dl * normals(l)[1:, :, None, :]).sum(axis=3)


def bundle(K, x, l, labels, initial, landmarks=None, regularizer=None):
    # A landmark on a plane has two free coordinates. For lines move endpoints
    # across the reference line only. Target line endpoints need not coincide.
    p, q = labels
    N = len(x[0])
    L = len(l[0])
    k = len(initial)
    nl = normals(l)

    def cost(v):
        c = v[:k]
        off = v[k:].reshape(-1, 2)
        H = matrices(K, c)
        dx = proj(H, x[0] + off[:N], p) - x[1:]
        uv = l[0] + off[N:, :, None] * nl[0, :, None, :]
        dl = proj(H, uv.reshape(-1, 2), q.repeat(2)).reshape(2, L, 2, 2) - l[1:, :, :1]
        dl = (dl * nl[1:, :, None, :]).sum(axis=3)
        priors = np.r_[
            (c[:12] - initial[:12]) / 0.09,
            (c[12:] - initial[12:]) / 0.65,
            100 * (np.linalg.norm(c[12:15]) - 1),
        ]
        if regularizer is not None:
            priors = np.r_[priors, regularizer(c)]
        return np.r_[
            priors,
            np.concatenate((off[None], np.concatenate((dx, dl), axis=1))).ravel(),
        ]

    def jac(v):
        # Each observation block depends only on its own landmark and shared parameters.
        f = cost(v)
        J = np.zeros((len(f), len(v)))
        eps = 1e-6
        for i in range(k):
            u = v.copy()
            u[i] += eps
            J[:, i] = (cost(u) - f) / eps
        ids = np.arange(N + L)
        for j in (0, 1):
            u = v.copy()
            u[k + j :: 2] += eps
            d = (cost(u) - f) / eps
            ix = len(f) - 6 * (N + L) + np.arange(6 * (N + L))
            J[ix, k + 2 * np.tile(ids.repeat(2), 3) + j] = d[ix]
        return J

    fit = least_squares(
        cost,
        np.r_[initial, np.zeros(2 * (N + L))],
        jac=jac,
        loss="soft_l1",
        max_nfev=60,
        ftol=1e-6,
    )
    if landmarks is not None:
        off = fit.x[k:].reshape(-1, 2)
        landmarks.append((x[0] + off[:N], l[0] + off[N:, :, None] * nl[0, :, None, :]))
    return fit.x[:k], fit.success


def stats(H, x, l, labels):
    dx, dl = errors(H, x, l, labels)
    return np.linalg.norm(dx, axis=2).mean(axis=0), abs(dl).mean(axis=(0, 2))


def choose(K, x, l, base):
    # Spatially separable hypotheses only. Use a quick robust shared-pose
    # fit to screen partitions, then refine landmarks for the best one.
    proposals = []
    for axis in [0, 1]:
        for cut in np.percentile(x[0, :, axis], [35, 50, 65]):
            labels = split(x, l, axis, cut)
            if any(min(sum(m == 0), sum(m == 1)) < 6 for m in labels):
                continue

            def cost(n):
                H = matrices(K, np.r_[base[:12], n])
                dx, dl = errors(H, x, l, labels)
                return np.r_[
                    dx.ravel(),
                    dl.ravel(),
                    (n - np.tile(base[12:], 2)) / 0.65,
                    100 * (np.linalg.norm(n[:3]) - 1),
                ]

            fit = least_squares(
                cost, np.tile(base[12:], 2), loss="soft_l1", max_nfev=25
            )
            proposals.append((fit.cost, axis, float(cut), np.r_[base[:12], fit.x]))
    if not proposals:
        raise ValueError("insufficient second plane support")
    return min(proposals, key=lambda a: a[0])[1:]


def fit_models(K, x, l, landmarks=None):
    labels = split(x, l, -1, 0)
    start = seed(K, x)
    points, ok = bundle(K, x, l[:, :0], (labels[0], labels[1][:0]), start, landmarks)
    one, ok1 = bundle(K, x, l, labels, start, landmarks)
    axis, cut, init = choose(K, x, l, one)
    two, ok2 = bundle(K, x, l, split(x, l, axis, cut), init, landmarks)
    return [(points, ok, -1, 0), (one, ok1, -1, 0), (two, ok2, axis, cut)]


def evaluate(K, x, l):
    rows = []
    for fold in range(4):
        a = np.arange(x.shape[1]) % 4 == fold
        b = np.arange(l.shape[1]) % 4 == fold
        fits = fit_models(K, x[:, ~a], l[:, ~b])
        row = []
        for c, ok, axis, cut in fits:
            e = stats(
                matrices(K, c), x[:, a], l[:, b], split(x[:, a], l[:, b], axis, cut)
            )
            row.append(
                dict(
                    points=e[0].tolist(),
                    lines=e[1].tolist(),
                    success=bool(ok),
                    axis=axis,
                    cut=cut,
                )
            )
        rows.append(row)
    return rows


def distinct(x, l, seeds):
    # Multiple descriptor scales can identify the same physical corner.
    # Give pre-guidance tracks precedence and exclude near-coincident observations.
    keep = []
    for i in sorted(range(x.shape[1]), key=lambda i: i not in seeds):
        if keep and np.min(np.linalg.norm(x[:, keep] - x[:, i : i + 1], axis=2)) < 3:
            continue
        keep.append(i)
    lines = []
    for i in range(l.shape[1]):
        if (
            lines
            and np.min(
                np.linalg.norm(l[:, lines] - l[:, i : i + 1], axis=3).max(axis=2)
            )
            < 3
        ):
            continue
        lines.append(i)
    return x[:, keep], l[:, lines], sum(i in seeds for i in keep)


def anchor_check(K, x, l, count):
    # Fixed tracks from before the guided search, refitted with identical splits.
    out = []
    for fold in range(4):
        test = np.arange(count)[fold::4]
        train = np.delete(np.arange(x.shape[1]), test)
        vals = []
        for ids in [train[train < count], train]:
            e = []
            for i in [1, 2]:
                H, _ = cv.findHomography(x[0, ids], x[i, ids], cv.USAC_MAGSAC, 3.5)
                if H is None:
                    return None
                q = cv.perspectiveTransform(x[0, test][None], H)[0]
                e.append(np.linalg.norm(q - x[i, test], axis=1))
            vals.append(np.mean(e, axis=0).tolist())
        for c, ok, axis, cut in fit_models(K, x[:, train], l):
            if not ok:
                return None
            vals.append(
                stats(matrices(K, c), x[:, test], l, split(x[:, test], l, axis, cut))[
                    0
                ].tolist()
            )
        out.append(vals)
    return out
