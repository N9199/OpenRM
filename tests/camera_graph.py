"""Synthetic checks. No personal camera poses or photos."""

from pathlib import Path
import sys
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments" / "field"))
from pose_graph import fit, wrap


def test_graph():
    raw = np.array([[0.0, 0, 359], [2, 0, 1], [45, 0, 10], [6, 0, 14], [130, 0, 16]])
    before = raw.copy()
    x, _ = fit(raw, [5, 5, 30, 5, 5], [0, 2, 4, 6, 150], rotations=[(1, 2, 2, 1)])
    assert np.array_equal(raw, before)
    assert max(np.linalg.norm(np.diff(x[:4, :2], axis=0), axis=1)) < 4
    assert abs(x[4, 0] - 130) < 0.1
    assert abs(wrap(x[1, 2] - x[0, 2]) - 2) < 0.1
    two = np.array([[0, 0, 90], [2, 2, 0]], float)
    r, l = fit(
        two,
        [5, 5],
        [0, 4],
        landmarks=[([2, 0], 1, [(1, 0, 4), (2, 0, 4)])],
        directions=[(1, 2, 45, 3)],
        anchors=[(1, [0, 0, 90], [1, 1, 2])],
        grid=0,
    )
    assert np.linalg.norm(l[0] - [2, 0]) < 1
    assert abs(wrap(r[0, 2] - 90)) < 2
    try:
        fit(two, [5, 5], [2, 1])
    except ValueError:
        pass
    else:
        raise AssertionError("out of order input")


if __name__ == "__main__":
    test_graph()
    print("PASS angle wrap, time gaps, isolated outlier, landmark, anchor, order")
