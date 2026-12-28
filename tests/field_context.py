import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments" / "field"))
import numpy as np
from context_geometry import plane_matches, visible, dark_posts, verticals
from flight_context import proj, edges, at, fit_flight


def test_context():
    a = np.array([[5, 4], [6, 4], [9, 4], [5, 14]])
    assert visible(
        a, np.array([3, 1, 3, 3]), np.array([[[5, 1], [5, 10]]]), [2], [1]
    ).tolist() == [False, True, True, True]
    img = np.full((100, 100), 255, np.uint8)
    img[10:86, 30:38] = 0
    boxes = [[24, 0, 40, 96], [50, 0, 90, 95]]
    post = dark_posts(img, boxes)
    assert list(post) == [0] and list(
        verticals(np.array(list(post.values())), boxes)
    ) == [0]
    points = np.random.default_rng(6).uniform(0, 100, (40, 2))
    pair = np.stack([points, points + 5], axis=1)
    pair[0, 1] += 25
    _, keep, _ = plane_matches(pair)
    assert keep.sum() == 39 and not keep[0]
    K = np.array([[1200.0, 0, 600], [0, 1200, 800], [0, 0, 1]])
    p = np.array([1.6, 0.16, 0.37, 9, -4, -7, 0.4])
    i = np.arange(10)
    L = edges(p, K, len(i))
    ys = at(L, 600)
    ends = proj(p, np.c_[np.full(10, -2), -(i + 1) * p[1], p[3] + i * p[2]], K)
    bottom = at(proj(p, np.array([[-6, 0, 9], [8, 0, 9]]), K)[None], 600)[0]
    idx = np.array([0, 4, 8] * 2)
    base = proj(
        p, np.c_[np.repeat([-1, 1], 3), -(idx + 1) * p[1], p[3] + idx * p[2] + 0.22], K
    )
    x = fit_flight(
        K,
        1.6,
        p[4:],
        ys,
        ends[:, 0],
        bottom,
        np.stack([base, base], 1),
        idx,
        np.full(10, 600),
        i,
        ys,
        np.r_[1.6, 0.17, 0.4, 9.3, p[4:], -2, -1, 1, 0.22],
    )
    assert np.allclose(x[:7], p, atol=1e-5)


if __name__ == "__main__":
    test_context()
    print("PASS occlusion, post extraction, plane rejection and flight recovery")
