"""Build a private comparison extract from the same dated Chile PBF as Centro."""
from pathlib import Path
import hashlib,json,osmium,sys
from pyproj import Transformer

p=Path(sys.argv[1])
with p.open('rb') as f:
    digest=hashlib.file_digest(f,'sha256').hexdigest()
assert digest+'  261225.osm.pbf' in (Path(__file__).resolve().parents[2]/'core/walk.sha256').read_text()
t=Transformer.from_crs(4326,32719,always_xy=True)
rows=[]
for obj in osmium.FileProcessor(str(p)).with_locations().with_filter(
        osmium.filter.KeyFilter('natural','building','highway')):
    if obj.is_relation():continue
    node=obj.is_node()
    if node and obj.tags.get('natural')!='tree':continue
    if not node and (len(obj.nodes)<2 or ('building' not in obj.tags and 'highway' not in obj.tags)):continue
    a=obj.location if node else obj.nodes[0].location
    if not a.valid() or not (-70.67<a.lon< -70.60 and -33.46<a.lat< -33.43):continue
    pts=[a] if node else [n.location for n in obj.nodes if n.location.valid()]
    kind='tree' if node else 'roof' if 'building' in obj.tags else obj.tags['highway']
    rows.append([obj.id,kind,[[round(v,2) for v in t.transform(q.lon,q.lat)] for q in pts]])
print(json.dumps(dict(source=digest,features=rows)))
