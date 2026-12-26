import osmium as o, sys, json
from pyproj import Transformer
import csv

T = Transformer.from_crs(4326, 32719, always_xy=True)
places = [
    (float(r["lon"]), float(r["lat"])) for r in csv.DictReader(open("places.csv"))
]
with open("ways.ndjson", "w") as out:
    for w in (
        o.FileProcessor(sys.argv[1])
        .with_locations()
        .with_filter(o.filter.EntityFilter(o.osm.WAY))
        .with_filter(
            o.filter.KeyFilter(
                "building",
                "building:part",
                "highway",
                "railway",
                "leisure",
                "waterway",
                "water",
                "natural",
                "landuse",
                "aerialway",
                "amenity",
                "man_made",
                "tourism",
                "historic",
            )
        )
    ):
        if len(w.nodes) < 2:
            continue
        p = w.nodes[0]
        if not p.location.valid():
            continue
        x, y = p.lon, p.lat
        if not -70.88 < x < -70.47 or not -33.72 < y < -33.29:
            continue
        if not any(
            abs(x - u) < 0.036 and abs(y - v) < 0.032 for u, v in places
        ) and not any(
            k in w.tags
            for k in ("railway", "waterway", "aerialway", "water", "natural")
        ):
            continue
        if not all(n.location.valid() for n in w.nodes):
            continue
        xy = [
            (round(a, 2), round(b, 2))
            for a, b in T.itransform([(n.lon, n.lat) for n in w.nodes])
        ]
        tags = {
            k: v
            for k, v in w.tags
            if k
            in (
                "building",
                "building:part",
                "highway",
                "railway",
                "leisure",
                "waterway",
                "water",
                "natural",
                "landuse",
                "aerialway",
                "amenity",
                "man_made",
                "tourism",
                "historic",
                "height",
                "building:levels",
                "footway",
                "cycleway",
                "bridge",
                "tunnel",
                "surface",
                "name",
                "station",
                "area",
                "roof:shape",
                "addr:housenumber",
            )
        }
        out.write(json.dumps([w.id, tags, xy], ensure_ascii=False) + "\n")
