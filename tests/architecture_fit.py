"""Synthetic overlapping views, repeated lines and tilted boundary."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments/field"))
import numpy as np
from architecture_fit import assign, rhythm, seam
from chart_fit import chart, components, project

rng = np.random.default_rng(201)
x = rng.uniform(10, 460, (60, 2))
H = [
    np.array([[1, 0.01 * i, i * 5], [0, 1, -4 * i], [0.00002 * i, 0, 1]])
    for i in range(6)
]
e = {
    (i, j): (project(H[i], x), project(H[j], x), np.empty((0, 2, 2)))
    for i in range(6)
    for j in range(i + 1, min(6, i + 3))
}
assert len(list(components({**e, (7, 9): None}))) == 2
out = chart(e, 0)
assert all(v["trusted"] and max(v["errors"][1]) < 0.001 for v in out["edges"])
assert np.allclose(out["maps"], H, atol=1e-5)
l = np.array(
    [
        [[a, a + delta], [a + 30, a + 30 + delta]]
        for delta in (-60, 60)
        for a in range(10, 200, 20)
    ]
    + [[[0, 0], [400, 400]]]
)
edge = seam(x[None], l[None])
assert np.allclose(abs(edge[:2]), 2**-0.5)
assert len(set(assign(x[None], l[None], edge)[0])) == 2
marks = [[u, y, 1] for u in (0.1, 0.2, 0.3, 0.4) for y in (0, 1)]
assert rhythm(marks, np.eye(3) * 500, np.array([0, 0, 1]), np.array([0, 1, 0]))
assert not rhythm(marks[:-2], np.eye(3) * 500, np.array([0, 0, 1]), np.array([0, 1, 0]))
print("architecture tests passed")
