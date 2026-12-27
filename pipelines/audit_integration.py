"""Recompute cross-layer diagnostics after building the pilot."""
from collections import Counter
import json
from pathlib import Path
import numpy as np
import shapely as s

root=Path("data/costanera")
read=lambda name:json.loads((root/name).read_bytes())
scene=read("scene.json")
old=read("2024/scene.json")
transit=read("transit.json")
street=read("street.json")
assert scene["release"]==transit["release"]==street["release"]
assert scene["origin"]==old["origin"]==[350670,6301153]
assert transit["source"]==street["source"]
buildings=scene["buildings"]
previous={r[0]:r for r in old["buildings"]}
common=[r for r in buildings if r[0] in previous]
print("Shared way IDs",len(common),"changed height or levels",sum(r[2:4]!=previous[r[0]][2:4] for r in common))
print("Building height classes",Counter("height" if r[2] else "levels" if r[3] else "fallback" for r in buildings))
footprints=s.union_all([s.Polygon(r[4]).buffer(0) for r in buildings])
s.prepare(footprints)
print("Street observations",Counter(r[2] for r in street["observations"]))
print("Inside footprints",Counter(k for _,_,k,x,z in street["observations"] if s.contains_xy(footprints,10*x,10*z)))
grids=[]
for model in ["GEDTM30","ANADEM"]:
    path=Path("experiments/terrain/generated")/model
    nav=json.loads(path.with_suffix(".nav.json").read_bytes())
    assert nav["release"]==scene["release"] and nav["model"]==model
    linked={p["id"]:p["stairs"]["way"] for p in transit["points"] if "stairs" in p}
    for d in nav["metro"]:
        assert linked[d["node"]]==d["way"]
    print(model,"stairs linked",len(linked),"modeled descents",len(nav["metro"]))
    grids.append(np.fromfile(path.with_suffix(".heights"),dtype="<f4"))
print("Absolute grid differences in m, p50 p95 max",np.round(np.percentile(abs(grids[0]-grids[1]),[50,95,100]),2))
