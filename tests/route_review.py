from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments/field"))
from route import recover
from patches import grid, solve
from interruptions import strips
import numpy as np

v = dict(w=480, h=640, points="", lines=[], blue=[], dark=[])
assert not recover(dict(schema="openrm.sparse.1", records=[v, v]))["patches"]
s = dict(
    v,
    lines=[[200, y, 227, y, -1, 30] for y in [335, 345, 356, 368, 381, 396, 413, 432]],
)
assert not strips(s)
s["dark"] = [[196, 240, 199, 500], [228, 240, 231, 500]]
assert len(strips(s)["mask"]) == 2
g = grid([[0, 0, 2], [1, 0, 2], [1, 1, 2], [0, 1, 2]], 8)
assert g == bytes([128] * 64)
p = dict(pair=[0, 1], H=np.eye(3), hulls=[[[0, 0], [100, 100], [100, 0]]])
assert solve(p, [v, v])["status"] == "withheld"
