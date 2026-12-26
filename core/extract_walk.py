"""Two historical OSM extracts. Use the same spatial filter at both dates."""

import json
import sys
from pathlib import Path

import osmium as o
from pyproj import Transformer

tr = Transformer.from_crs(4326, 32719, always_xy=True)


def read(p):
    ways = {}
    for w in (
        o.FileProcessor(p)
        .with_locations()
        .with_filter(o.filter.EntityFilter(o.osm.WAY))
        .with_filter(o.filter.TagFilter(("footway", "sidewalk")))
    ):
        if (
            w.tags.get("highway") != "footway"
            or w.tags.get("area") == "yes"
            or w.is_closed()
            or len(w.nodes) < 2
        ):
            continue
        if not all(n.location.valid() for n in w.nodes):
            continue
        x, y = w.nodes[0].lon, w.nodes[0].lat
        if not (-70.85 <= x <= -70.45 and -33.65 <= y <= -33.30):
            continue
        xy = [[round(v, 3) for v in tr.transform(n.lon, n.lat)] for n in w.nodes]
        ways[str(w.id)] = [[n.ref for n in w.nodes], xy]
    return ways


for stamp in ("240101", "261225"):
    m = read(Path(sys.argv[1]) / (stamp + ".osm.pbf"))
    print(stamp, len(m), flush=True)
    Path(stamp + ".walk").write_text(json.dumps(m))
