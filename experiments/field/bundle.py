"""Local six degree of freedom refinement with analytically eliminated two-view landmarks."""

import numpy as np
from scipy.spatial.transform import Rotation
from scipy.optimize import least_squares


def refine(P, groups):
    # The reference camera sets the gauge. Translation and rotation priors
    # regularize weak views and anchor scale to the input model.
    P = np.asarray(P, float)
    if len(P) < 2 or P.shape[1:] != (3, 4) or not groups:
        raise ValueError("Expected camera matrices and matched pairs")
    C = -np.einsum("nki,nk->ni", P[:, :, :3], P[:, :, 3])
    unit = np.median(np.linalg.norm(C - C[0], axis=1)[1:])
    if unit < 1e-8:
        raise ValueError("Degenerate baseline")

    def matrices(x):
        d = np.vstack([np.zeros(6), x.reshape(-1, 6)])
        c = C + d[:, :3] * unit
        r = Rotation.from_rotvec(d[:, 3:]).as_matrix() @ P[:, :, :3]
        return c, r

    def residual(x):
        c, r = matrices(x)
        out = [(x.reshape(-1, 6) / [0.12, 0.12, 0.12, 0.025, 0.025, 0.025]).ravel()]
        for i, j, xy, cam, sd in groups:
            z = []
            for k, n in enumerate([i, j]):
                f, a, b = cam[k]
                z.append(np.c_[(xy[:, k] - [a, b]) / f, np.ones(len(xy))] @ r[n])
            u, v = z
            # Intersect closest points along each ray, then score in pixels.
            dot = lambda a, b: np.sum(a * b, axis=1)
            t = c[j] - c[i]
            aa, ab, bb = dot(u, u), dot(u, v), dot(v, v)
            det = np.maximum(aa * bb - ab * ab, 1e-10)
            l = (bb * (u @ t) - ab * (v @ t)) / det
            m = (ab * (u @ t) - aa * (v @ t)) / det
            common = (
                c[i]
                + np.maximum(l, 1e-5)[:, None] * u
                + c[j]
                + np.maximum(m, 1e-5)[:, None] * v
            ) / 2
            for k, n in enumerate([i, j]):
                q = (common - c[n]) @ r[n].T
                f, a, b = cam[k]
                out.append(
                    (
                        (q[:, :2] / np.maximum(q[:, 2:], 1e-6) * f + [a, b] - xy[:, k])
                        / sd
                    ).ravel()
                )
        return np.concatenate(out)

    result = least_squares(
        residual, np.zeros(6 * (len(C) - 1)), loss="soft_l1", max_nfev=80, ftol=1e-7
    )
    if not result.success:
        raise RuntimeError(result.message)
    c, r = matrices(result.x)
    return np.concatenate([r, -(r @ c[:, :, None])], axis=2)
