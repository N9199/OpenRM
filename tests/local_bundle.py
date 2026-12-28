import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments" / "field"))
from bundle import refine
from architecture import project, angular_error, stair
from track_candidates import pairs
import numpy as np


def test_bundle():
    p = np.array([0, 0, 0, 0.91, 0, 0])
    pts = np.array([[1, 0, 1], [-2, -1, 0], [0, -2, 0]], float)
    pts[:, 1] -= 5
    assert np.max(angular_error(p, pts, project(p, pts))) < 1e-5
    edges = stair(1.5, 0.17, 0.30, [0, 3, 1.5, 0, 0, 0])
    assert edges.shape == (10, 2, 2)
    assert np.all(np.diff(edges[:, 0, 1]) < 0)
    x = np.array(
        [[0, 0, 90], [4, 1, 100], [6, 0, 90], [10, 0, 135], [50, 0, 100]], float
    )
    assert (1, 5) in set(pairs(x, [[1, 5]]))
    assert all(5 not in q for q in pairs(x, [[1, 5]], skip=[5]))
    P = np.tile(np.c_[np.eye(3), np.zeros(3)], (2, 1, 1))
    P[1, 0, 3] = -1
    z = np.random.default_rng(8).uniform([-1, -1, 3], [1, 1, 9], (60, 3))
    u = np.stack([z, z - [1, 0, 0]], axis=1)
    obs = 800 * u[:, :, :2] / u[:, :, 2:]
    P[1, 1, 3] = 0.07
    result = refine(P, [(0, 1, obs, [[800, 0, 0]] * 2, 1)])
    assert abs(result[1, 1, 3]) < 0.01
    np.testing.assert_allclose(result[0], P[0])


if __name__ == "__main__":
    test_bundle()
    print(
        "PASS withheld frame, non-adjacent pair, projection, stair edges, bundle and gauge"
    )
