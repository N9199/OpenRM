"""Extract dated point observations from the same Chile PBF as the pilot."""
import hashlib
import json
from pathlib import Path
import sys

import osmium as osm
from pyproj import Transformer

source = Path(sys.argv[1])
with source.open("rb") as f:
    digest = hashlib.file_digest(f, "sha256").hexdigest()
if f"{digest}  261225.osm.pbf" not in Path("core/walk.sha256").read_text().splitlines():
    raise ValueError("Expected the 2026-12-25 Chile extract")
to_utm = Transformer.from_crs(4326, 32719, always_xy=True)
points = []
street = []
symbols = {"natural:tree", "amenity:bench", "highway:street_lamp",
           "highway:traffic_signals", "highway:crossing", "barrier:kerb", "amenity:bicycle_parking", "amenity:waste_basket"}
for node in osm.FileProcessor(str(source), osm.osm.NODE).with_filter(
    osm.filter.KeyFilter("railway", "highway", "public_transport", "natural", "amenity", "barrier")
):
    if not (-70.616 < node.lon < -70.596 and -33.427 < node.lat < -33.410):
        continue
    t = node.tags
    east, north = to_utm.transform(node.lon, node.lat)
    x, z = east - 350670, 6301153 - north
    if max(abs(x),abs(z)) > 750:
        continue
    for k,v in t:
        if k+":"+v in symbols:
            street.append([node.id,node.version,k+":"+v,round(x,2),round(z,2)])
    if t.get("railway") == "subway_entrance":
        kind = "metro"
    elif t.get("highway") == "bus_stop" or (
        t.get("public_transport") == "platform" and t.get("bus") == "yes"
    ):
        kind = "bus"
    else:
        continue
    if max(abs(x),abs(z)) <= 750:
        points.append(dict(id=node.id, version=node.version, kind=kind,
                           x=round(x,2), z=round(z,2),
                           tags={k:v for k,v in t if k in (
                               "name","ref","railway","highway","public_transport",
                               "bus","wheelchair","operator","network","entrance","elevator")}))
metro = {p["id"]:p for p in points if p["kind"]=="metro"}
for way in osm.FileProcessor(str(source), osm.osm.WAY).with_filter(
    osm.filter.TagFilter(("highway","steps"))
):
    for idx in (0,-1):
        node=way.nodes[idx].ref
        if node in metro:
            assert "stairs" not in metro[node]
            metro[node]["stairs"]=dict(way=way.id,version=way.version,
                nodes=[n.ref for n in way.nodes],tags=dict(way.tags))
if len(sys.argv)>2:
    Path(sys.argv[2]).write_text(json.dumps(dict(release="2026-12-25",
        source=digest,observations=sorted(street)),separators=(",",":"))+"\n")
out = dict(release="2026-12-25", source=digest, points=sorted(points,key=lambda p:p["id"]))
print(json.dumps(out,ensure_ascii=False,separators=(",",":")))
