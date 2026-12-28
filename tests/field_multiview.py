import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments" / "field"))
import numpy as np
from multiview import project, transfer, fit_faces, guard_pairs, match


def test_multiview():
    K = np.array([[900.0, 0, 450], [0, 900.0, 350], [0, 0, 1]])
    poses = np.zeros((2, 6))
    poses[1, 0] = 3
    normal = np.array([0.0, 1.0, 0.0])
    origin = np.array([0.0, -15.0, 0.0])
    x, y = np.meshgrid(np.linspace(-4, 4, 9), np.linspace(1, 5, 5))
    groups = (abs(x.ravel()) < 1.5).astype(int)
    pts = np.c_[x.ravel(), -15 + groups * 0.8, y.ravel()]
    pairs = np.stack([project(pts, K, p) for p in poses], axis=1)
    assert np.max(abs(transfer(pairs, K, poses, origin, normal, groups * 0.8))) < 1e-6
    q, off = fit_faces(pairs, K, poses, origin, normal, groups)
    assert abs(off[1] - 0.8) < 0.05
    P = K @ np.stack([np.c_[np.eye(3), [-s, 0, 0]] for s in [0.0, 3.0]])
    original = pairs.transpose(1, 0, 2).copy()
    original[0, 0, 1] += 0.5
    proposal = pairs.transpose(1, 0, 2).copy()
    proposal[1, 1, 1] += 6
    proposal[1, 2, 0] = proposal[0, 2, 0] + 100
    kept, ok, _, _ = guard_pairs(original, proposal, P)
    assert ok[:3].tolist() == [True, False, False]
    assert np.allclose(kept[:, 1:3], original[:, 1:3])
    a = np.zeros((100, 100), np.uint8)
    assert not len(match(a, a, None, None))


if __name__ == "__main__":
    test_multiview()
    print("PASS plane recovery, stereo guard and missing texture")
