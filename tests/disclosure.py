"""Synthetic checks only. No photos or personal observations needed in CI."""

import sys, base64
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments/field"))
from disclosure_receiver import recover, basis
from disclosure import score, object_outline
from church import BASE, check
import numpy as np

B = basis()
v = dict(
    w=640,
    h=480,
    lines=[[320, 10, 320, 470, 1, 110]],
    points="",
    regions=base64.b64encode(bytes(75)),
    dark=[],
    blue=[],
)
a = recover(v, B)
assert a.shape == (4, 480, 640)
assert a[0, 240, 330] > a[0, 240, 310]
assert np.ptp(a[1]) == np.ptp(a[2]) == 0
v["lines"][0][4] = -1
assert recover(v, B)[0, 240, 330] < 128
r = np.random.default_rng(18)
x = r.normal(size=(8, 100))
assert score(x, x, np.arange(8))["top1"] == 8
assert score(x, x[::-1], np.arange(8))["top1"] == 0
assert score(np.zeros_like(x), x, np.arange(8))["top1"] == 0
m = np.zeros((80, 80), np.uint8)
m[20:40, 20:40] = 255
assert np.array_equal(object_outline(m), object_outline(np.roll(m, 15, axis=0)))
check(BASE["reference"], True)
for k, val in [
    ("curve_fragments", 0),
    ("p90_px", 9),
    ("median_px", float("nan")),
    ("matches", 10),
]:
    try:
        check({**BASE["reference"], k: val})
    except ValueError:
        continue
    raise AssertionError(k)
print("Synthetic disclosure and church guards passed")
