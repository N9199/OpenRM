"""Import private field notes into a local research inbox. No scene writes."""
import argparse
from datetime import date
from hashlib import sha256
import json
import math
from pathlib import Path
import re
import sqlite3

AREAS={"centro":(347720,6299180,1000),"costanera":(350670,6301153,750)}

def require(ok,field):
    if not ok:
        raise ValueError("invalid "+field)

def number(v):
    return type(v) in (int,float) and math.isfinite(v)

def validate(note):
    require(set(note)==set("kind area release target feature observation interpretation observed source rights photo".split()),"fields")
    require(note["kind"]=="openrm:field:1" and note["area"] in AREAS,"schema")
    releases=["2026-12-25"]
    if note["area"]=="costanera":
        releases.append("2024-01-01")
    require(note["release"] in releases,"snapshot")
    if note["observed"] is not None:
        require(date.fromisoformat(note["observed"]).isoformat()==note["observed"],"date")
    for field in ("observation","interpretation","source"):
        value=note[field]
        require(isinstance(value,str) and len(value)<=(300 if field=="source" else 800)
                and (field=="interpretation" or value.strip()),field)
    require(note["rights"] in ("unknown","own","private"),"rights")
    require(note["feature"] in "lift stairs entrance passage building sidewalk other".split(),"feature")
    target=note["target"]
    if target["type"]=="point":
        require(set(target)=={"type","east","north","epsg"} and target["epsg"]==32719,"CRS")
        e,n,r=AREAS[note["area"]]
        for k,c in [("east",e),("north",n)]:
            require(number(target[k]) and abs(target[k]-c)<=r+.01,k)
    else:
        require(target["type"] in ("way","node"),"target")
        fields={"id","version"} if target["type"]=="node" else {"id"}
        require(set(target)==fields|{"type"},"OSM")
        require(all(type(target[k]) is int and target[k]>0 for k in fields),"OSM id")
    image=note["photo"]
    if image is not None:
        require(set(image)=={"width","height","region","sha256"} and
                re.fullmatch("[a-f0-9]{64}",image["sha256"]),"photo")
        require(all(type(image[k]) is int and image[k]>0 for k in ("width","height")),"size")
        box=image["region"]
        if box is not None:
            require(isinstance(box,list) and len(box)==4 and all(map(number,box))
                    and 0<=box[0]<box[2]<=1 and 0<=box[1]<box[3]<=1,"photo region")
    return json.dumps(note,sort_keys=True,separators=(",",":"),ensure_ascii=False)

def ingest(db,notes):
    with db:
        db.execute("""CREATE TABLE IF NOT EXISTS notes(
            id TEXT PRIMARY KEY, recorded TEXT DEFAULT CURRENT_TIMESTAMP,
            payload TEXT NOT NULL)""")
        for note in notes:
            payload=validate(note)
            key=sha256(payload.encode()).hexdigest()
            db.execute("INSERT INTO notes(id,payload) VALUES (?,?) ON CONFLICT(id) DO NOTHING",(key,payload))

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database",type=Path)
    parser.add_argument("files",type=Path,nargs="+")
    args=parser.parse_args()
    db=sqlite3.connect(args.database)
    ingest(db,(json.loads(f.read_bytes()) for f in args.files))
    print(db.total_changes,"new observations")
