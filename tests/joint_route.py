from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments/field"))
from joint_route import grade, cycle, review
import numpy as np
import base64

v = dict(
    w=480,
    h=640,
    lines=[[x, 40, x, 460, -1, 80] for x in range(30, 450, 40)],
    dark=[],
    blue=[],
    points="",
    regions=base64.b64encode(bytes(75)).decode(),
)
flat = [(20, y, 360, y, y) for y in 320 + 400 / np.arange(7, 1, -1)]
assert grade(v, flat)["status"] == "possible flat markings"
assert (
    grade(v, [(20, y, 360, y, y) for y in range(200, 500, 30)])["status"]
    == "no ground evidence"
)
assert not review(dict(schema="openrm.sparse.1", records=[v]))["meshes"]
xy = np.array(
    [[20, 30], [50, 40], [90, 25], [110, 135], [77, 180], [30, 102], [87, 67]]
)


def pair(a, b, off):
    return dict(
        pair=[a, b],
        features=list(enumerate(range(7))),
        points=np.stack([xy, xy], axis=1).tolist(),
        H=[[1, 0, off], [0, 1, 0], [0, 0, 1]],
    )


assert (
    cycle([pair(0, 1, 0), pair(1, 2, 0), pair(0, 2, 30)], [v] * 3)["status"]
    == "withheld"
)
