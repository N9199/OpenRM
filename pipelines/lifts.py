"""Archive lift features and direct site memberships in the two pilot squares."""
import hashlib
import json
from pathlib import Path
import sys

import osmium as osm
from pyproj import Transformer

source = Path(sys.argv[1])
with source.open("rb") as f:
    digest = hashlib.file_digest(f, "sha256").hexdigest()
assert digest + "  261225.osm.pbf" in Path("core/walk.sha256").read_text().splitlines()
project = Transformer.from_crs(4326, 32719, always_xy=True)
areas = {"costanera": (350670, 6301153, 750), "centro": (347720, 6299180, 1000)}
features = {}
for obj in osm.FileProcessor(str(source)).with_locations().with_filter(
        osm.filter.KeyFilter("highway", "elevator", "room", "building")):
    if not (obj.tags.get("elevator") == "yes" or
            any(obj.tags.get(k) == "elevator" for k in ("highway","room","building"))):
        continue
    if obj.is_relation():
        continue
    nodes = [obj] if obj.is_node() else obj.nodes
    if not nodes or not all(n.location.valid() for n in nodes):
        continue
    coords = [project.transform(n.lon,n.lat) for n in nodes]
    for area,(x,z,r) in areas.items():
        path = [[round(a-x,2),round(z-b,2)] for a,b in coords]
        if any(max(map(abs,p)) <= r for p in path):
            key = ("n" if obj.is_node() else "w",obj.id)
            features[key] = dict(area=area,type=key[0],id=obj.id,version=obj.version,
                                 tags=dict(obj.tags),path=path,sites=[])

for rel in osm.FileProcessor(str(source),osm.osm.RELATION).with_filter(
        osm.filter.KeyFilter("type","public_transport","railway")):
    if rel.tags.get("type") not in ("public_transport","site","building"):
        continue
    for m in rel.members:
        item = features.get((m.type,m.ref))
        if item:
            item["sites"].append(dict(id=rel.id,version=rel.version,role=m.role,tags=dict(rel.tags)))
out = dict(source=digest,features=list(features.values()))
Path("data/centro/lifts.json").write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n")
