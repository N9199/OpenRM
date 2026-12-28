import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments" / "field"))
from features import segments, mismatch, refine, sample_edges, height_bands
import numpy as np
import cv2
from scipy.spatial.transform import Rotation


def test_lines():
    img = np.zeros((220, 300), np.uint8)
    assert segments(img).shape == (0, 2, 2)
    cv2.line(img, (10, 40), (270, 40), 255, 3)
    lines = segments(img)
    y = sample_edges(lines, [[80, 40], [80, 95], [290, 40]])
    assert abs(y[0] - 40) < 5 and np.isnan(y[1:]).all()
    K = np.array([[800.0, 0, 500], [0, 800, 400], [0, 0, 1]])
    axes = np.eye(3)
    pose = np.array([12.0, 6.0, -2.0])
    world = []
    for j in range(12):
        world.extend(
            [
                [[j - 6, 1, 18], [j - 6, -6, 18]],
                [[-6, -j / 2, 18], [6, -j / 2, 18]],
                [[j - 6, 1, 12], [j - 6, 1, 22]],
            ]
        )
    q = (
        np.array(world)
        @ Rotation.from_euler("YXZ", pose, degrees=True).as_matrix()
        @ K.T
    )
    l = q[:, :, :2] / q[:, :, 2:]
    assert abs(mismatch(l, K, axes, pose)).min(1).max() < 1e-7
    fitted = refine(l, K, axes, pose + [1, -1, 0.6])
    assert np.max(abs(fitted - pose)) < 0.2
    a = np.repeat(l[1:18:9], 5, axis=0)
    _, _, modes = height_bands(a, K, np.r_[0.0, 0.0, 2.0, pose], [-7, -18], [7, -18])
    assert np.allclose(modes, [2, 3.5])
    assert not len(height_bands(a, K, np.r_[0.0, 0.0, 2.0, pose], [-7, 18], [7, 18])[0])
    assert np.array_equal(refine(l[:2], K, axes, pose), pose)


if __name__ == "__main__":
    test_lines()
    print("Architectural checks passed")
