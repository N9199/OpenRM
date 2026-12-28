"""Local horizontal pose graph. Coordinates are east, south, true degrees clockwise.
All residuals are scaled soft constraints. The caller retains raw observations.
Frame identifiers here are one-based. There is no map or image export.
"""

import numpy as np
from scipy.optimize import least_squares
from scipy.sparse import coo_matrix


def wrap(x):
    return (x + 180) % 360 - 180


def fit(
    raw,
    errors,
    time,
    rotations=(),
    landmarks=(),
    directions=(),
    anchors=(),
    grid=0.91,
    minimum_range=3.0,
):
    raw = np.asarray(raw, float)
    n = len(raw)
    time = np.asarray(time, float)
    dt = np.diff(time)
    if n < 2 or raw.shape != (n, 3) or len(time) != n or np.any(dt < 0):
        raise ValueError("Expected time-ordered poses")
    # Slowly varying offsets, broken at long gaps, with shrinkage toward zero.
    knots = [0]
    for i in range(1, n):
        if dt[i - 1] > 45 or time[i] - time[knots[-1]] >= 45:
            knots.append(i)
    group = np.searchsorted(knots, np.arange(n), side="right") - 1
    g = len(knots)
    connected = np.where(dt[np.array(knots[1:], dtype=int) - 1] <= 45)[0]
    init = np.r_[
        raw.ravel(), np.zeros(g * 3), np.array([p for p, _, _ in landmarks]).ravel()
    ]
    obs = [
        (i - 1, k, h, s)
        for k, (_, _, bearings) in enumerate(landmarks)
        for i, h, s in bearings
    ]

    def cols(data):
        a = np.array(data, float).reshape(-1, 4)
        return a[:, 0].astype(int) - 1, a[:, 1].astype(int) - 1, a[:, 2], a[:, 3]

    i, j, yaw, ys = cols(rotations)
    a, b, bearing, bs = cols(directions)
    ai = np.array([k - 1 for k, _, _ in anchors], int)
    av = np.array([p for _, p, _ in anchors], float).reshape(-1, 3)
    az = np.array([s for _, _, s in anchors], float).reshape(-1, 3)
    e = np.clip(np.asarray(errors) * 0.38, 3, 14)
    st = np.flatnonzero(dt < 45)
    frames = np.arange(n)
    lm = np.arange(len(landmarks))

    def residual(x, pattern=False):
        p = x[: n * 3].reshape(-1, 3)
        drift = x[n * 3 : (n + g) * 3].reshape(-1, 3)
        pts = x[(n + g) * 3 :].reshape(-1, 2)
        rows = []
        rr = []
        cc = []
        count = 0

        def add(r, *deps):
            nonlocal count
            r = np.asarray(r)
            if r.size == 0:
                return
            rows.append(r.ravel())
            if pattern:
                for ids in deps:
                    for row, idx in enumerate(ids):
                        for off in range(r.size // len(ids)):
                            for col in idx:
                                rr.append(count + row * (r.size // len(ids)) + off)
                                cc.append(col)
                count += r.size

        def cam(idx):
            return np.asarray(idx)[:, None] * 3 + np.arange(3)

        def point(idx):
            return 3 * (n + g) + np.asarray(idx)[:, None] * 2 + np.arange(2)

        error = p - raw - drift[group]
        error[:, 2] = wrap(error[:, 2])
        add(error / np.c_[e, e, np.full(n, 8.0)], cam(frames), cam(n + group))
        add(drift / [4, 4, 5], cam(n + np.arange(g)))
        add(
            np.diff(drift, axis=0)[connected] / [3, 3, 4],
            cam(n + connected),
            cam(n + connected + 1),
        )
        delta = np.diff(p[:, :2], axis=0)[st]
        length = np.linalg.norm(delta, axis=1)
        # Walking is plausible up to the soft speed limit. No constant velocity assumption.
        add(np.maximum(0, length - (0.35 + 1.75 * dt[st])) / 0.5, cam(st), cam(st + 1))
        add(delta / (3 + dt[st, None] * 5.5), cam(st), cam(st + 1))
        add(wrap(p[j, 2] - p[i, 2] - yaw) / ys, cam(i), cam(j))

        def angle(v):
            return np.degrees(np.arctan2(v[:, 0], -v[:, 1])) + grid

        add(wrap(angle(p[b, :2] - p[a, :2]) - p[a, 2] - bearing) / bs, cam(a), cam(b))
        if len(ai):
            v = p[ai] - av
            v[:, 2] = wrap(v[:, 2])
            add(v / az, cam(ai))
        if len(lm):
            add(
                (pts - np.array([q for q, _, _ in landmarks]))
                / np.array([s for _, s, _ in landmarks])[:, None],
                point(lm),
            )
        if obs:
            f, k, h, s = np.array(obs).T
            f, k = f.astype(int), k.astype(int)
            add(wrap(angle(pts[k] - p[f, :2]) - p[f, 2] - h) / s, cam(f), point(k))
            add(
                np.maximum(
                    0, minimum_range - np.linalg.norm(pts[k] - p[f, :2], axis=1)
                ),
                cam(f),
                point(k),
            )
        if pattern:
            return coo_matrix(
                (np.ones(len(rr)), (rr, cc)), shape=(count, len(x))
            ).tocsr()
        return np.concatenate(rows)

    for k, q, _ in anchors:
        init[3 * k - 3 : 3 * k] = q
    opt = least_squares(
        residual,
        init,
        loss="soft_l1",
        jac_sparsity=residual(init, True),
        ftol=1e-7,
        max_nfev=260,
        x_scale="jac",
    )
    if not opt.success:
        raise RuntimeError(opt.message)
    ans = opt.x[: 3 * n].reshape(-1, 3)
    ans[:, 2] %= 360
    return ans, opt.x[3 * (n + g) :].reshape(-1, 2)
