"""Known motions, false matches and surface semantics on generated data."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments/field"))
import numpy as np
import cv2 as cv
from local_features import keyframes, arcs
from overlap import check
from structure import rows, shared_curves, constraints, accepted

cv.setNumThreads(1)
rng = np.random.default_rng(452)
x = rng.uniform([10, 10], [300, 220], (40, 2))
assert check(x, x + [20, 4])[-1] < 0.001
assert check(x, x[::-1]) is None
assert check(x, x * [-1, 1]) is None
assert not accepted(dict(segments=[], p90=0.5))
assert not accepted(dict(segments=[1], p90=7))
bars = [[[i, 10], [i, 120]] for i in range(10, 111, 20)]
assert len(rows(bars, 0)) == 6 and not rows(bars, 1)
assert not rows(bars[:3], 0)
arc = np.zeros((240, 320), np.uint8)
cv.ellipse(arc, (160, 170), (75, 75), 0, 180, 360, 255, 3)
curves = arcs(arc)
assert shared_curves(np.eye(3), curves, curves)
assert not shared_curves(np.eye(3), curves, [])
edge = dict(pair=[1, 2], bands=bars, curves=[], uprights=[])
model = dict(
    views=[1, 2, 3],
    parts=[dict(projections=[[[0, 0], [140, 0], [140, 150], [0, 150]]])],
    roles=["wall candidate"],
)
assert constraints(edge, model, [])[0]["relation"] == "wall bands"
assert constraints(edge, None, [])[0]["relation"] == "unresolved"
base = rng.integers(0, 255, (240, 480), dtype=np.uint8)
assert list(keyframes([base] * 30)) == [0]
chosen = list(keyframes((base[:, 2 * i : 2 * i + 320] for i in range(60))))
print("60 translated frames", chosen)
assert len(chosen) == 5 and min(np.diff(chosen)) >= 6
