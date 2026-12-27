"""Archive relevant nodes and ways before clipping, tagging or surface inference."""
import gzip,hashlib,json,sys
from pathlib import Path

import osmium as o
from pyproj import Transformer
import shapely as s

source=Path(sys.argv[1])
with source.open('rb') as f:
    digest=hashlib.file_digest(f,"sha256").hexdigest()
assert digest+"  261225.osm.pbf" in Path("core/walk.sha256").read_text().splitlines()
folder=Path(sys.argv[2])
config=json.loads((folder/"area.json").read_bytes())
east,north=config["origin"]
r=config["radius"]
extent=s.box(-r,-r,r,r)
project=Transformer.from_crs(4326,32719,always_xy=True)
def local(n):
    x,y=project.transform(n.lon,n.lat)
    return [round(x-east,2),round(north-y,2)]
ways=[]
points=[]
for n in o.FileProcessor(str(source),o.osm.NODE).with_filter(o.filter.KeyFilter(
        "railway","highway","public_transport","natural","amenity","barrier","tourism")):
    if not (-70.68<n.lon<-70.59 and -33.48<n.lat<-33.4):continue
    p=local(n)
    if max(map(abs,p))<=r:
        points.append([n.id,n.version,dict(n.tags),p])
for w in o.FileProcessor(str(source)).with_locations().with_filter(o.filter.EntityFilter(o.osm.WAY)).with_filter(
        o.filter.KeyFilter("building","building:part","highway","natural","landuse","leisure","waterway","water","railway","bridge","man_made")):
    if len(w.nodes)<2 or not w.nodes[0].location.valid():continue
    n=w.nodes[0]
    if not (-70.73<n.lon<-70.54 and -33.53<n.lat<-33.35) and "waterway" not in w.tags:continue
    if not all(p.location.valid() for p in w.nodes):continue
    xy=[local(p) for p in w.nodes]
    if not extent.intersects(s.LineString(xy)):continue
    ways.append([w.id,w.version,dict(w.tags),xy,[p.ref for p in w.nodes]])
data=dict(area=config,source=digest,ways=ways,points=points)
with (folder/"observations.json.gz").open("wb") as f,gzip.GzipFile(filename="",fileobj=f,mode="wb",mtime=0) as out:
    out.write(json.dumps(data,ensure_ascii=False,separators=(",",":")).encode())
print(len(ways),len(points))
