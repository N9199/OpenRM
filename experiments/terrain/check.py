"""Check both compiled meshes from the same directory as build.py."""

import json
from pathlib import Path

import numpy as np

root = Path(__file__).resolve().parent
scene = json.loads((root.parents[1] / "data/costanera/scene.json").read_text())



def read(name):
    stem = root / "generated" / name
    meta = json.loads(stem.with_suffix(".json").read_text())
    assert meta["release"] == scene["release"] and meta["side"] == 301
    heights = np.fromfile(stem.with_suffix(".heights"), dtype="<f4")
    assert heights.size == meta["side"] ** 2 and np.isfinite(heights).all()
    mesh = np.fromfile(stem.with_suffix(".bin"), dtype="<f4").reshape(-1, 12)
    assert sum(count for _, count in meta["ranges"]) == len(mesh)
    assert {"bridge","water","park","walk","road","land"} <= {k for k,_ in meta["ranges"]}
    assert len(mesh) == meta["triangles"] and np.isfinite(mesh).all()
    assert ((0 <= mesh[:, 9:]) & (mesh[:, 9:] <= 1)).all()
    return mesh


a, b = map(read, ["GEDTM30", "ANADEM"])
assert np.array_equal(
    a[:, [0, 2, 3, 5, 6, 8, 9, 10, 11]], b[:, [0, 2, 3, 5, 6, 8, 9, 10, 11]]
)
assert not np.array_equal(a[:, 1], b[:, 1])


def faces(color):
    rgb = (np.array(list(bytes.fromhex(color))) / 255) ** 2.2
    select = np.isclose(a[:, 9:], rgb).all(axis=1)
    assert select.any()
    return a[select, :9].reshape(-1, 3, 3), b[select, :9].reshape(-1, 3, 3)


area = 0
for color in ("268da0","735638","e4c59b","dfd7c5", "a78663", "c4ad86"):
    xyz, other = faces(color)
    if color not in ("dfd7c5","e4c59b","735638","268da0"):
        assert np.array_equal(xyz, other)
    u, v, w = xyz.astype(float).transpose(1, 0, 2)
    area += abs(np.cross(v - u, w - u)[:, 1]).sum() / 2
assert abs(area - 1500**2) < 1
water, alt = faces("3195a7")
assert np.array_equal(water, alt)
for color, levels in [
    ("697782", [614.544, 613.355, 611.038]),
    ("485667", [612.432, 611.496, 608.989]),
]:
    xyz, _ = faces(color)
    for h in levels:
        assert np.min(np.abs(xyz[:, :, 1].astype(float) + 612 - h)) < 0.001
print(
    "PASS footprint, terrain differences, water, three bridge grades and lower girders"
)
