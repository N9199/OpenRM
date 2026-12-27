"""Guard the loss boundary between source observations and rendering."""

import json
from pathlib import Path
from collections import Counter

root = Path(__file__).resolve().parents[1] / "data/costanera"
scene = json.loads((root / "scene.json").read_bytes())
objects = json.loads((root / "costanera.jsonl").read_bytes())["add"]
index = {o["id"]: o for o in objects}
assert len(index) == len(objects) == 4798
rows = scene["buildings"]
assert len(set(r[0] for r in rows)) == len(rows) == 1555
assert scene["origin"] == [350670, 6301153] and scene["version"] == 1
for i, name, h, n, points, part in rows:
    key = f"osm:way:{i}@{scene['release']}"
    shape = index[key]["shape"]["coordinates"][0]
    assert len(points) == len(shape) - 1
    for (x, z), (east, north) in zip(points, shape):
        assert abs(x / 10 + 350670 - east) < 0.050001
        assert abs(6301153 - z / 10 - north) < 0.050001
    for k, v in [("height", h), ("building:levels", n)]:
        assert index.get(key + "/" + k, {}).get("value") == v
assert Counter(0 if h else 1 if n else 2 for _, _, h, n, *rest in rows) == {
    0: 176,
    1: 575,
    2: 804,
}
assert all(-7500 <= v <= 7500 for _, p, _ in scene["ground"] for xy in p for v in xy)
print("Scene coordinates, source links and height policy inputs verified")

transit=json.loads((root/"transit.json").read_bytes())
assert transit["release"]==scene["release"]
assert transit["source"]+"  261225.osm.pbf" in (root.parents[1]/"core/walk.sha256").read_text()
assert Counter(p["kind"] for p in transit["points"])=={"bus":41,"metro":17}
assert all(max(abs(p["x"]),abs(p["z"]))<=750 for p in transit["points"])
assert sum("stairs" in p for p in transit["points"])==8
street=json.loads((root/"street.json").read_bytes())
assert street["source"]==transit["source"]
assert Counter(r[2] for r in street["observations"])=={
    "natural:tree":913,"amenity:bench":60,"highway:street_lamp":28,
    "highway:crossing":313,"highway:traffic_signals":161,"barrier:kerb":135
}
