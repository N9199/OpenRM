"""Capture only source tags consumed by the street interpretation."""
import hashlib,json,sys
from pathlib import Path
import osmium as osm

source=Path(sys.argv[1])
with source.open("rb") as f:
    digest=hashlib.file_digest(f,"sha256").hexdigest()
assert digest+"  261225.osm.pbf" in Path("core/walk.sha256").read_text()
scene=json.loads(Path("data/costanera/scene.json").read_bytes())
ids={i for k,p,i in scene["ground"] if k in ("road","major","walk","canal","river")}
ways={}
for w in osm.FileProcessor(str(source),osm.osm.WAY).with_filter(osm.filter.KeyFilter("highway","waterway")):
    if w.id not in ids:continue
    tags={k:v for k,v in w.tags if k in ("width","lanes","crossing","sidewalk","oneway","bridge","layer")}
    if w.id in (195234374,1557777157):
        tags["junction_nodes"]=[n.ref for n in w.nodes if n.ref==607196182]
    if tags:ways[w.id]={"version":w.version,**tags}
print(json.dumps(dict(release=scene["release"],source=digest,ways=ways),separators=(",",":")))
