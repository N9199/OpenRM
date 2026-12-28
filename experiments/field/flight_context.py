import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation


def proj(p, xyz, K):
    a = Rotation.from_euler("YXZ", p[4:], degrees=True).as_matrix()
    q = (xyz - [0, -p[0], 0]) @ a
    return q[..., :2] / q[..., 2:] * np.diag(K)[:2] + K[:2, 2]


def edges(p, K, count):
    eye, rise, run, z = p[:4]
    k = np.arange(count)[:, None]
    return proj(
        p, np.stack(np.broadcast_arrays([-6, 8], -(k + 1) * rise, z + k * run), -1), K
    )


def at(l, x):
    a, b = l[:, 0], l[:, 1]
    return a[:, 1] + (x - a[:, 0]) * (b[:, 1] - a[:, 1]) / (b[:, 0] - a[:, 0])


def fit_flight(K, eye, angle, ys, left, bottom_y, poles, idx, xx, rows, sample, start):
    """Jointly fit a regular flight and two banks of posts in local camera units.
    Supply edge heights at the principal column, left ends, and visible training
    samples. State is eye, rise, tread, distance, yaw, pitch, roll, left edge,
    two bank positions and forward post inset. Camera angles are in degrees.
    """
    count = len(ys)
    if count < 3 or len(left) != count or len(idx) != len(poles) or len(idx) % 2:
        raise ValueError("Inconsistent flight evidence")
    if eye <= 0 or not np.all(np.isfinite(sample)):
        raise ValueError("Invalid scale or missing sample")

    def loss(x):
        p = x[:7]
        L = edges(p, K, count)
        end = proj(
            p,
            np.c_[
                np.full(count, x[7]),
                -p[1] * np.arange(1, count + 1),
                p[3] + p[2] * np.arange(count),
            ],
            K,
        )
        bottom = proj(p, np.array([[-6, 0, p[3]], [8, 0, p[3]]]), K)
        centre = K[0, 2]
        priors = [
            (p[0] - eye) / 0.001,
            (p[5] - angle[1]) / 0.45,
            (p[4] - angle[0]) / 1.8,
            (p[6] - angle[2]) / 0.35,
            (at(bottom[None], centre)[0] - bottom_y) / 3,
            (x[10] - 0.22) / 0.15,
        ]
        xyz = np.stack(
            [
                np.repeat(x[8:10], len(idx) // 2),
                -(idx + 1) * x[1],
                x[3] + idx * x[2] + x[10],
            ],
            1,
        )
        ctrl = ((proj(p, xyz, K) - poles[:, 1]) / [5, 4]).ravel()
        return np.r_[
            priors,
            (end[:, 0] - left) / 4,
            (at(L, centre) - ys) / 2,
            (at(L[rows], xx) - sample) / 8,
            ctrl,
        ]

    res = least_squares(
        loss,
        start,
        loss="soft_l1",
        bounds=(
            [0.01, 0.01, 0.01, 0.1, -75, -75, -75, -np.inf, -np.inf, -np.inf, 0],
            np.inf,
        ),
    )
    if not res.success:
        raise RuntimeError(res.message)
    return res.x
