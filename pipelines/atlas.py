"""Offline GBA.LoD1 comparison. No OSM edits or replacement height product."""
from collections import defaultdict
import hashlib
import json
import mmap
from pathlib import Path
import re
from statistics import median
import sys
from openlocationcode import openlocationcode as olc
from pyproj import Transformer
import shapely as s

rows=json.loads(Path("data/costanera/scene.json").read_bytes())["buildings"]
polys=[s.Polygon(r[4]).buffer(0) for r in rows]
tree=s.STRtree(polys)
to_utm=Transformer.from_crs(4326,32719,always_xy=True)
prefixes={olc.encode(i/1000,j/1000)[:6] for i in range(-33427,-33409) for j in range(-70616,-70595)}
pattern=re.compile(rb'"google((?:'+b"|".join(p.encode() for p in sorted(prefixes))+rb')[^"]+)CHL": (\{[^}]+\})')
hits=defaultdict(list)
count=0
with open(sys.argv[1],"rb") as f:
    assert hashlib.file_digest(f,"sha256").hexdigest()=="c7cac89c5852d584b3f5b22341db048330bd337ded6de49724b6f5f9b7f25d15"
    with mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as data:
        for m in pattern.finditer(data):
            cell=olc.decode(m[1].decode())
            east,north=to_utm.transform(cell.longitudeCenter,cell.latitudeCenter)
            x,z=east-350670,6301153-north
            if max(abs(x),abs(z))>750:
                continue
            count+=1
            p=s.Point(x*10,z*10)
            owners=tree.query(p,predicate="within")
            for i in owners:
                hits[i].append((json.loads(m[2])["height"],len(owners),p.distance(polys[i].boundary)))
pairs=[]
for i,records in hits.items():
    if len(records)!=1:
        continue
    h,n,d=records[0]
    if h>0 and n==1 and d>=10:
        pairs.append((rows[i],h))
print("codes",count,"footprints with hits",len(hits),"single candidates",len(pairs))
print("fallback",sum(not (r[2] or r[3]) for r,h in pairs),"levels only",sum(bool(r[3] and not r[2]) for r,h in pairs))
for low,high in [(0,1000),(0,20),(20,1000)]:
    sample=[(r[2]/1000,h) for r,h in pairs if r[2] and low<=r[2]/1000<high]
    if sample:
        print(low,high,len(sample),"median absolute difference",round(median(abs(a-b) for a,b in sample),2),
              "median signed",round(median(b-a for a,b in sample),2))

if "--overlap" in sys.argv:
    file=Path(sys.argv[sys.argv.index("--overlap")+1])
    by_id={r[0]:r for r in rows}
    centers={r[0] for r,h in pairs}
    with file.open() as f:
        roofs={i for match in map(json.loads,f) if match["composite"] for i in match["ids"]}
    for label,ids in [("shared",centers&roofs),("added",roofs-centers),("either",centers|roofs)]:
        print(label,len(ids),"fallback",sum(not any(by_id[i][2:4]) for i in ids),
              "levels only",sum(bool(by_id[i][3] and not by_id[i][2]) for i in ids),
              "explicit",sum(bool(by_id[i][2]) for i in ids))
