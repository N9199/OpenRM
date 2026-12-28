"""Seeded, separate from tuning fixtures. Idealized horizontal panel projection."""

from field_constrained import survey
import numpy as np
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments/field"))
from constrained import assess

rng = np.random.default_rng(92813)
before = []
after = []
wrong = 0
for _ in range(100):
    distance = rng.uniform(10.5, 13)
    width = rng.uniform(2.25, 2.6)
    centres = np.array([-3.75, -1.25, 1.25, 3.75]) + rng.uniform(-0.25, 0.25, 4)
    errors = rng.normal(0, 0.42, 4)
    packet, poses = survey(centres, errors, distance, width)
    for track in assess(packet, poses)["tracks"]:
        g = track.get("geometry", {})
        if g.get("status") != "conditional":
            continue
        before.append(np.linalg.norm(np.array(g["rays"][1]["point"]) - [0, -distance]))
        after.append(
            np.linalg.norm(np.array(g["refinement"]["points"][1]) - [0, -distance])
        )
    packet, poses = survey(centres * 0.05, errors, distance, width)
    wrong += any(
        t.get("geometry", {}).get("status") == "conditional"
        for t in assess(packet, poses)["tracks"]
    )
print(
    "wide accepted",
    len(after),
    "of 100, median centre error m",
    np.median(before),
    np.median(after),
    "near-parallel accepted",
    wrong,
    "of 100",
)
assert wrong == 0 and after
