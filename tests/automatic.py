"""Run from repository root with numpy."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments/field"))
from automatic import reconstruct


def run(*records):
    return reconstruct(dict(schema="openrm.lines.1", records=list(records)))


empty = dict(w=480, h=640, blue=[], dark=[], lines=[])
flight = dict(
    empty,
    lines=[[120, y, 380, y, -1, 120] for y in [260, 268, 277, 287, 298, 310, 323]],
)
assert len(run(flight)["views"][0]["flight"]["rows"]) == 7
assert run(flight)["views"][0]["flight"]["metric"] is None
panel = dict(
    empty,
    blue=[[150, 200, 250, 220, 60]],
    lines=[[149, 180, 150, 340, -1, 80], [250, 180, 251, 337, 1, 100]],
)
other = dict(panel, blue=[[150, 200, 249, 221, 60]])
assert len(run(empty, other, panel)["links"]) == 1
assert not run(panel, panel, panel)["links"]
assert not run(dict(panel, lines=[]), panel)["links"]
try:
    run(dict(empty, gps=[1, 2]))
except ValueError:
    pass
else:
    raise AssertionError("metadata")
