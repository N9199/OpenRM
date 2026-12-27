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
    validate_target(note)
    validate_metadata(note)
    for field in ("observation","interpretation"):
        value=note[field]
        require(isinstance(value,str) and len(value)<=(300 if field=="source" else 800)
                and (field=="interpretation" or value.strip()),field)
    require(note["feature"] in "lift stairs entrance passage building sidewalk other".split(),"feature")
    image=note["photo"]
    if image is not None:
        require(set(image)=={"width","height","region","sha256"},"photo fields")
        validate_photo(image)
        if image["region"] is not None:
            validate_box(image["region"])
    return json.dumps(note,sort_keys=True,separators=(",",":"),ensure_ascii=False)

def validate_metadata(note):
    label(note["source"],300)
    if note["observed"] is not None:
        require(date.fromisoformat(note["observed"]).isoformat()==note["observed"],"date")
    require(note["rights"] in ("unknown","own","private"),"rights")

def validate_target(note):
    require(note["area"] in AREAS,"area")
    releases=["2026-12-25"]
    if note["area"]=="costanera":
        releases.append("2024-01-01")
    require(note["release"] in releases,"snapshot")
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

def validate_photo(image):
    require(re.fullmatch("[a-f0-9]{64}",image["sha256"]),"hash")
    require(all(type(image[k]) is int and 0<image[k]<=1000000 for k in ("width","height")),"size")

def validate_box(box):
    require(isinstance(box,list) and len(box)==4 and all(map(number,box))
                    and 0<=box[0]<box[2]<=1 and 0<=box[1]<box[3]<=1,"photo region")
# v2 is an intake envelope. All child IDs are scoped to the submission.
PROPERTIES={
    "description":"text","classification":"category","sign_text":"text","map_label":"text",
    "visible_count":"count","visible_steps":"count","handrail_visible":"boolean",
    "width_mm":"quantity","height_mm":"quantity","width_range_mm":"interval",
    "bearing_deg":"direction","connects_to":"relationship","crosses":"relationship",
    "above":"relationship","adjacent_to":"relationship","occlusion":"category",
}

def exact(row,keys):
    require(type(row) is dict and set(row)==set(keys.split()),keys)

def label(value,limit=800):
    require(type(value) is str and 0<len(value.strip())<=limit,"text")

def identifier(value):
    require(type(value) is str and re.fullmatch(r"[a-zA-Z0-9_.-]{1,96}",value),"identifier")
    return value

def index(rows,keys):
    require(type(rows) is list and rows,"empty collection")
    result={}
    for row in rows:
        exact(row,keys)
        key=identifier(row["id"])
        require(key not in result,"duplicate local ID")
        result[key]=row
    return result

def references(ids,table):
    require(type(ids) is list and ids and all(type(i) is str and i in table for i in ids)
            and len(ids)==len(set(ids)),"references")

def check_value(prop,value,subjects,subject):
    require(prop in PROPERTIES,"property")
    kind=PROPERTIES[prop]
    if value is None:
        return  # Unknown, distinct from zero and false.
    if kind in ("text","category"):
        label(value)
    elif kind=="count":
        require(type(value) is int and 0<=value<=1000000,prop)
    elif kind=="boolean":
        require(type(value) is bool,prop)
    elif kind=="quantity":
        require(type(value) is int and 0<value<=10000000,prop)
    elif kind=="interval":
        require(type(value) is list and len(value)==2 and all(type(v) is int for v in value)
                and 0<value[0]<=value[1]<=10000000,prop)
    elif kind=="direction":
        require(number(value) and 0<=value<360,prop)
    elif kind=="relationship":
        require(identifier(value) in subjects and value!=subject,prop)
    else:
        raise ValueError("unhandled property")

def validate_bundle(b):
    exact(b,"kind id area release target source rights observed asset activity selectors subjects observations")
    require(b["kind"]=="openrm:field:2","schema")
    identifier(b["id"])
    if b["target"] is not None:
        validate_target(b)
    else:
        require(b["area"] is None and b["release"] is None,"unanchored context")
    validate_metadata(b)
    asset=b["asset"]
    photo=asset.get("type")=="photo"
    if photo:
        exact(asset,"type sha256 width height viewpoint")
        validate_photo(asset)
        require(asset["viewpoint"] in ("street","window","rooftop","satellite","aerial","unknown"),"viewpoint")
    else:
        exact(asset,"type")
        require(asset["type"]=="field_note","asset")
    activity=b["activity"]
    exact(activity,"method agent")
    label(activity["agent"],120)
    require(activity["method"] in ("manual","visual_review","measurement"),"method")
    selectors=index(b["selectors"],"id type coordinates")
    for s in selectors.values():
        if s["type"]=="whole":
            require(s["coordinates"] is None,"whole")
        else:
            require(photo and s["type"]=="box","image selector")
            validate_box(s["coordinates"])
    subjects=index(b["subjects"],"id label selectors")
    for s in subjects.values():
        label(s["label"],120)
        references(s["selectors"],selectors)
    obs=index(b["observations"],"id subject selectors property value basis uncertainty")
    for o in obs.values():
        require(identifier(o["subject"]) in subjects,"subject")
        references(o["selectors"],selectors)
        require(o["basis"] in ("visible","overlay","reported","measured","inferred"),"basis")
        if o["basis"]=="overlay":
            require(photo,"overlay")
        if o["uncertainty"]:
            label(o["uncertainty"])
        else:
            require(o["uncertainty"]=="","uncertainty")
        if o["basis"]=="inferred" or o["value"] is None:
            require(o["uncertainty"].strip(),"explain inference or unknown")
        check_value(o["property"],o["value"],subjects,o["subject"])
    return json.dumps(b,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False)

def save_bundle(db,b):
    payload=validate_bundle(b)
    key="v2:"+b["id"]
    existing=db.execute("SELECT payload FROM notes WHERE id=?",(key,)).fetchone()
    if existing:
        require(existing[0]==payload,"reused submission ID with different content")
        return
    a=b["asset"]
    root="sha256:"+a["sha256"] if a["type"]=="photo" else key
    dims=(a.get("width"),a.get("height"))
    db.execute("INSERT OR IGNORE INTO assets VALUES (?,?,?)",(root,*dims))
    require(tuple(db.execute("SELECT width,height FROM assets WHERE root=?",(root,)).fetchone())==dims,
            "asset dimension conflict")
    db.execute("INSERT INTO notes(id,payload) VALUES (?,?)",(key,payload))
    for o in b["observations"]:
        db.execute("INSERT INTO observations VALUES (?,?,?,?,?,?,?)",
                   (key,o["id"],root,o["subject"],o["property"],json.dumps(o["value"],ensure_ascii=False),o["basis"]))

def ingest(db,notes):
    with db:
        db.execute("""CREATE TABLE IF NOT EXISTS notes(
            id TEXT PRIMARY KEY, recorded TEXT DEFAULT CURRENT_TIMESTAMP,
            payload TEXT NOT NULL)""")
        db.execute("CREATE TABLE IF NOT EXISTS assets(root TEXT PRIMARY KEY,width INTEGER,height INTEGER)")
        db.execute("""CREATE TABLE IF NOT EXISTS observations(
            submission TEXT REFERENCES notes(id), id TEXT, root TEXT REFERENCES assets(root),
            subject TEXT, property TEXT, value_json TEXT, basis TEXT, PRIMARY KEY(submission,id))""")
        for note in notes:
            if note.get("kind")=="openrm:field:2":
                save_bundle(db,note)
                continue
            payload=validate(note)
            key=sha256(payload.encode()).hexdigest()
            db.execute("INSERT INTO notes(id,payload) VALUES (?,?) ON CONFLICT(id) DO NOTHING",(key,payload))

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database",type=Path)
    parser.add_argument("files",type=Path,nargs="+")
    args=parser.parse_args()
    db=sqlite3.connect(args.database)
    before=db.execute("SELECT count(*) FROM sqlite_master WHERE name='notes'").fetchone()[0]
    if before:before=db.execute("SELECT count(*) FROM notes").fetchone()[0]
    ingest(db,(json.loads(f.read_bytes()) for f in args.files))
    print(db.execute("SELECT count(*) FROM notes").fetchone()[0]-before,"new submissions")
