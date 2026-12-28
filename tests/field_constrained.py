"""Test the scanner packet through assessment with synthetic geometry."""

from pathlib import Path
import sys
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments/field"))
from constrained import assess, intersect, focal


def survey(centres, errors, distance=12.0, width=2.4):
    records = []
    for x in centres:
        v = dict(w=480, h=640, dark=[], eq=26)
        l, r = [
            round(240 + focal(v) * (u - x) / distance) for u in (-width / 2, width / 2)
        ]
        v.update(
            blue=[[l, 200, r, 220, 70]],
            lines=[[l, 180, l, 338, -1, 90], [r, 180, r, 338, 1, 90]],
        )
        records.append(v)
    return dict(schema="openrm.lines.1", records=records), [
        [x, 0, e] for x, e in zip(centres, errors)
    ]


if __name__ == "__main__":
    packet, priors = survey([-4, -1, 1, 4], [0, 0, 0, 0])
    result = assess(packet, priors)
    g = result["tracks"][0]["geometry"]
    assert g["status"] == "conditional", g
    assert abs(g["initialWidth"] - 2.4) < 0.06
    assert not result["mapEligible"]
    assert assess(packet)["tracks"][0]["geometry"]["reason"] == "no-poses"
    assert intersect([[0, 0, 0], [1, 0, 1]], [0, 0])["reason"] == "low-parallax"
    assert intersect([[0, 0, -20], [1, 0, 20]], [0, 0])["reason"] == "behind-camera"
    packet, priors = survey([-4, 4], [0, 0])
    packet["records"][1]["blue"] *= 2
    assert not assess(packet, priors)["tracks"]
