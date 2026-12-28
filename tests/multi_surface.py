"""Known two-plane scene plus correspondence and scale-duplicate guards."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments/field"))
import numpy as np
from guided import closed, reciprocal
from plane_bundle import matrices, proj, fit_models, distinct, stats, split
from multi_surface import shape, study

assert not reciprocal(np.ones((3, 3)), 0.8, 10)
assert closed([{"points": p} for p in [[(0, 1)], [(1, 2)], [(0, 3)]]], "points") == []
assert study(dict(schema="openrm.sparse.1", records=[]))["groups"] == []
rng = np.random.default_rng(37)
K = np.repeat(np.array([[[480.0, 0, 240], [0, 480, 320], [0, 0, 1]]]), 3, axis=0)
pose = np.array(
    [0.01, 0.04, -0.02, 0.14, 0, 0.01, 0.02, -0.06, 0.01, -0.12, -0.04, 0.02]
)
truth = matrices(K, np.r_[pose, [0.0, 0.0, 1.0], [-0.68, 0.0, 1.0]])


def draw(n):
    return np.c_[
        np.r_[rng.uniform(80, 200, n), rng.uniform(280, 425, n)],
        rng.uniform(150, 460, 2 * n),
    ]


x = draw(24)
l = draw(18)
l = np.stack([l, l + rng.uniform(-30, 30, l.shape)], axis=1)


def views(q):
    xy = q.reshape(-1, 2)
    return np.concatenate(
        [xy[None], proj(truth, xy, (xy[:, 0] > 240).astype(int))]
    ).reshape(3, *q.shape)


X = views(x)
L = views(l)
unique, _, m = distinct(np.concatenate([X, X[:, :1]], axis=1), L, [0])
assert unique.shape[1] <= len(x) and m == 1
fits = fit_models(K, X, L)
for c, ok, axis, cut in fits:
    assert ok
    assert shape(K, X, L, c, axis, cut)
    errors = stats(matrices(K, c), X, L, split(X, L, axis, cut))
    print(axis, cut, np.median(errors[0]), np.median(errors[1]))
assert axis == 0 and 200 < cut < 280
assert max(map(np.median, errors)) < 0.1
