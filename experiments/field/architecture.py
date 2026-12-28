import numpy as np
from scipy.spatial.transform import Rotation as Rot

f = 26 / np.hypot(36, 24) * 1.25


def project(p, xyz, aspect=0.75):
    # world E, S, up. Camera x right y down z forward
    R = Rot.from_euler("YXZ", [p[3] - 0.91, p[4], p[5]], degrees=True).as_matrix()
    b = (xyz - p[:3])[:, [0, 2, 1]] * [1, -1, -1] @ R
    return b[:, :2] / np.maximum(1e-8, b[:, 2:]) * f + [0.5, aspect / 2]


def wrap(a):
    return (a + 180) % 360 - 180


def stair(width, rise, run, cam, count=10, focal=1502.31, principal=(750, 1000)):
    k = np.arange(count)[:, None]
    xyz = np.stack(
        np.broadcast_arrays(np.array([-0.5, 0.5]) * width, -rise * (k + 1), k * run),
        axis=2,
    )
    x, depth, eye, yaw, pitch, roll = cam
    R = Rot.from_euler("YXZ", [yaw, pitch, roll], degrees=True).as_matrix()
    t = (xyz - [x, -eye, -depth]) @ R
    return t[:, :, :2] / t[:, :, 2:] * focal + principal


def angular_error(pose, points, pixels, aspect=0.75):
    rays = Rot.from_euler(
        "YXZ", [pose[3] - 0.91, pose[4], pose[5]], degrees=True
    ).apply(np.c_[(pixels - [0.5, aspect / 2]) / f, np.ones(len(points))])
    r = (points - pose[:3])[:, [0, 2, 1]] * [1, -1, -1]
    return np.degrees(
        np.arccos(
            np.clip(
                np.sum(rays * r, axis=1)
                / np.linalg.norm(rays, axis=1)
                / np.linalg.norm(r, axis=1),
                -1,
                1,
            )
        )
    )
