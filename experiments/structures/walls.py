"""Recover wall observations omitted by the original Centro feature filter."""
import hashlib,json,sys
from pathlib import Path
import osmium
from pyproj import Transformer

source=Path(sys.argv[1])
with source.open('rb') as f:
    digest=hashlib.file_digest(f,'sha256').hexdigest()
assert digest+'  261225.osm.pbf' in (Path(__file__).resolve().parents[2]/'core/walk.sha256').read_text()
t=Transformer.from_crs(4326,32719,always_xy=True)
rows=[]
for obj in osmium.FileProcessor(str(source)).with_locations().with_filter(osmium.filter.KeyFilter('barrier')):
    if not obj.is_way() or obj.tags.get('barrier')!='wall':continue
    a=obj.nodes[0].location
    if not a.valid() or not (-70.67<a.lon< -70.60 and -33.46<a.lat< -33.43):continue
    p=[(round(x-347720,2),round(6299180-y,2)) for x,y in
       [t.transform(q.lon,q.lat) for q in obj.nodes]]
    if "--surveys" in sys.argv or all(-390<=x<=240 and 315<=z<=995 for x,z in p):
        rows.append([obj.id,obj.version,dict(obj.tags),p])
print(json.dumps(dict(source=digest,ways=rows),separators=(',',':')))
