"""Stream the pinned GBA polygon file on stdin. Height JSON is argv[1].
Report candidates only. Use --rows to write a local evidence table to stdout.
"""
import hashlib
import json
import mmap
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median

import shapely as s
from pyproj import Transformer

scene=json.loads(Path("data/costanera/scene.json").read_bytes())
rows=scene["buildings"]
# Retain aliases as evidence but score identical geometries only once.
groups=defaultdict(list)
for row in rows:
    shape=s.normalize(s.Polygon(row[4]).buffer(0))
    groups[shape].append(row)
targets=list(groups)
tree=s.STRtree(targets)
project=Transformer.from_crs(3857,32719,always_xy=True)
def local(x,y):
    e,n=project.transform(x,y)
    return 10*(e-350670),10*(6301153-n)

digest=hashlib.sha256()
candidates={}
for line in sys.stdin.buffer:
    digest.update(line)
    # The source has one record per line in EPSG:3857. Coarse X prefilter
    # spans the full pilot plus a margin before exact reprojection.
    if not any(key in line for key in (b"-7858",b"-7859",b"-7860",b"-7861")):
        continue
    if not any(key in line for key in (b"-3950",b"-3951",b"-3949",b"-3952")):
        continue
    f=json.loads(line.rstrip().rstrip(b","))
    p=f["properties"]
    if p["region"]!="CHL":continue
    src=s.transform(s.geometry.shape(f["geometry"]),local,interleaved=False).buffer(0)
    if src.is_empty:continue
    if len(tree.query(src)):
        candidates[p["source"]+p["id"]+p["region"]]=src
assert digest.hexdigest()=="cc9d8e88f8514eaf77fc470300f874a77f0c637c3ee7d0605d00da3a6eeed9f5"
with open(sys.argv[1],"rb") as f:
    assert hashlib.file_digest(f,"sha256").hexdigest()=="c7cac89c5852d584b3f5b22341db048330bd337ded6de49724b6f5f9b7f25d15"
    with mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as data:
        estimates={m[1].decode():json.loads(m[2]) for m in re.finditer(
            rb'"([a-z]+47RF[^"]+CHL)": (\{[^}]+\})',data) if m[1].decode() in candidates}

by_target=defaultdict(list)
by_source=defaultdict(list)
for key,src in candidates.items():
    for i in tree.query(src):
        dst=targets[i]
        area=src.intersection(dst).area
        if area<100:continue
        iou=area/(src.area+dst.area-area)
        by_target[i].append((iou,key,area/src.area,area/dst.area))
        by_source[key].append((iou,i))
def report(name,results):
    counts=Counter()
    errors=[]
    parts=0
    for group,h in results:
        heights={r[2]/1000 for r in group if r[2]}
        if len(heights)==1:
            counts["explicit"]+=1
            parts+=all(r[5] for r in group)
            errors.append(abs(h-next(iter(heights))))
        elif heights:counts["conflicting"]+=1
        elif any(r[3] for r in group):counts["levels"]+=1
        else:counts["fallback"]+=1
    print(name,dict(counts),"explicit part-only",parts,"median absolute difference",round(median(errors),2) if errors else None,file=sys.stderr)
print("unique targets",len(groups),"overlapping",len(by_target),"sources",len(by_source),file=sys.stderr)
strict=[]
loose=[]
review=[]
combined=[]
def composite(i,edges):
    # Allow source segmentation of the roof. Require each contributor
    # to be mostly inside the target and to prefer it over any other.
    members=[]
    for score,key,inside,share in edges:
        height=estimates.get(key,{}).get("height",-1)
        if inside>=0.5 and height>0 and max(by_source[key])[1]==i:
            members.append((height,share,key))
    if not members:return None
    roof=targets[i]
    coverage=s.union_all([candidates[key] for _,_,key in members]).intersection(roof).area/roof.area
    total=sum(w for _,w,_ in members)
    if coverage<0.5 or total>coverage*1.1:return None
    cumulative=0
    for h,w,_ in sorted(members):
        cumulative+=w
        if cumulative>=total/2:
            return dict(coverage=coverage,median=h,members=members)

for i,edges in sorted(by_target.items()):
    result=composite(i,edges)
    if result:combined.append((groups[targets[i]],result["median"]))
    iou,key,a,b=max(edges)
    h=estimates.get(key,{}).get("height",-1)
    if h<=0:continue
    mutual=max(by_source[key])[1]==i
    gap=min(iou-max([score for score,other,_,_ in edges if other!=key] or [0]),
            iou-max([score for score,j in by_source[key] if j!=i] or [0]))
    group=groups[targets[i]]
    rank="review"
    if mutual and iou>=0.5:
        loose.append((group,h))
        rank="loose"
        if iou>=0.65 and gap>=0.15:
            strict.append((group,h))
            rank="strict"
    review.append((group,h))
    if "--rows" in sys.argv:
        print(json.dumps(dict(ids=[r[0] for r in group],source=key,iou=iou,
              source_fraction=a,target_fraction=b,margin=gap,rank=rank,
              estimate=estimates[key],composite=result,alternatives=sorted(edges,reverse=True))))
report("combined coverage >=0.5",combined)
report("any overlap (diagnostic only)",review)
report("reciprocal >=0.5",loose)
report("reciprocal >=0.65, gap >=0.15",strict)
