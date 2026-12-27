"""Compile a disposable metric scene from the journal and archived street ways."""

import json, gzip, sys, os
from pathlib import Path
from collections import Counter
import shapely as s

root = Path(os.environ.get("OPENRM_DATA", Path(__file__).resolve().parents[1] / "data/costanera"))
clip = s.box(349920, 6300403, 351420, 6301903)
archive = root / "surface.ndjson.gz"
if len(sys.argv) > 1:
    with (
        open(sys.argv[1]) as src,
        archive.open("wb") as f,
        gzip.GzipFile(filename="", fileobj=f, mode="wb", mtime=0) as out,
    ):
        for line in src:
            i, t, p = json.loads(line)
            if not set(t).intersection(
                ["highway", "waterway", "leisure", "landuse", "natural"]
            ):
                continue
            if len(p) > 1 and clip.intersects(s.LineString(p)):
                out.write(line.encode())


def local(coords):
    return [[round((x - 350670) * 10), round((6301153 - y) * 10)] for x, y in coords]


tags = {
    f["properties"]["osm_way"]: f["properties"]
    for f in json.loads((root / "buildings.geojson").read_bytes())["features"]
}
objects = json.loads((root / "costanera.jsonl").read_bytes())["add"]
values = {
    (o["record"], o["property"]): o["value"] for o in objects if o["kind"] == "obs"
}
buildings = []
for o in objects:
    if o["kind"] != "record":
        continue
    i = int(o["key"][4:])
    t = tags[i]
    p = o["shape"]["coordinates"][0]
    h = values.get((o["id"], "reported_height"))
    levels = values.get((o["id"], "reported_levels"))
    buildings.append(
        [
            i,
            t.get("name", ""),
            h,
            levels,
            local(p[:-1]),
            int(t.get("building:part", "no") != "no"),
        ]
    )

ground = []
for line in gzip.open(archive):
    i, t, p = json.loads(line)
    if t.get("tunnel", "no") != "no":
        continue
    road = t.get("highway")
    water = t.get("waterway")
    if water in ("river", "canal", "stream"):
        k = "river" if water == "river" else "canal"
    elif road in (
        "steps",
        "path",
        "pedestrian",
        "footway",
        "cycleway",
        "living_street",
    ):
        k = "walk"
    elif road and road not in ("construction", "proposed", "platform", "corridor"):
        k = (
            "bridge"
            if t.get("bridge", "no") != "no"
            else "major"
            if road.split("_")[0] in ("motorway", "trunk", "primary", "secondary")
            else "road"
        )
    elif (
        t.get("leisure") in ("park", "garden")
        or t.get("landuse") in ("grass", "recreation_ground", "forest")
        or t.get("natural") in ("wood", "grassland")
    ):
        if p[0] != p[-1] or len(p) < 4:
            continue
        k = "park"
    else:
        continue
    g = s.Polygon(p) if k == "park" else s.LineString(p)
    if not g.is_valid:
        continue
    for a in s.get_parts(g.intersection(clip)):
        if a.is_empty or a.geom_type not in ("Polygon", "LineString"):
            continue
        q = a.simplify(0.25)
        ground.append([k, local(q.exterior.coords if k == "park" else q.coords), i])
data = dict(
    version=1,
    release=next(o["release"] for o in objects if o["kind"]=="record"),
    origin=[350670, 6301153],
    buildings=buildings,
    ground=ground,
)
(root / "scene.json").write_text(
    json.dumps(data, separators=(",", ":"), ensure_ascii=False)
)
print(
    Counter(k for k, p, i in ground),
    Counter(
        "height" if h else "levels" if n else "fallback"
        for i, t, h, n, p, b in buildings
    ),
)
