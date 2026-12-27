"""Replay independent, append-only field reviews against a pinned source catalogue."""
import argparse
from datetime import datetime
from functools import lru_cache
import gzip
import json
from pathlib import Path
import sqlite3
from field import exact, identifier, label, require, validate_bundle, ingest

DATA=Path(__file__).resolve().parents[1]/"data"

@lru_cache(maxsize=4)
def catalog(area,release):
    if area=="centro":
        require(release=="2026-12-25","snapshot")
        with gzip.open(DATA/"centro/observations.json.gz") as f:
            data=json.load(f)
        require(data["area"]["release"]==release,"catalogue release")
        return {("way",i):v for i,v,*_ in data["ways"]}|{("node",i):v for i,v,*_ in data["points"]}
    require(area=="costanera" and release in ("2026-12-25","2024-01-01"),"snapshot")
    root=DATA/"costanera"
    scene=json.loads((root/("2024/scene.json" if release.startswith("2024") else "scene.json")).read_bytes())
    require(scene["release"]==release,"catalogue release")
    result={("way",r[0]):None for r in scene["buildings"]}
    result.update({("way",r[2]):None for r in scene["ground"] if len(r)>2})
    if release.startswith("2026"):
        result.update({("node",r["id"]):r["version"] for r in json.loads((root/"transit.json").read_bytes())["points"]})
    return result

def check_target(t,area,release):
    exact(t,"area release type id")
    require(type(t["id"]) is int and t["type"] in ("way","node"),"reference")
    if area is not None:
        require((t["area"],t["release"])==(area,release),"cross-snapshot match")
    objects=catalog(t["area"],t["release"])
    key=t["type"],t["id"]
    require(key in objects,"unknown OSM object")
    return objects[key]

def replay(db,documents):
    # Subject matches are independent of accepting a particular reading.
    db.execute("""CREATE TABLE IF NOT EXISTS field_events(
        seq INTEGER PRIMARY KEY, event TEXT UNIQUE, submission TEXT, item TEXT,
        kind TEXT, reviewer TEXT, action TEXT, target TEXT, version INTEGER, payload TEXT)""")
    db.execute("""CREATE VIEW IF NOT EXISTS current_field_reviews AS
        SELECT * FROM field_events WHERE seq IN
        (SELECT max(seq) FROM field_events GROUP BY submission,item,kind,reviewer)
        AND action!='withdraw'""")
    with db:
        for document in documents:
            exact(document,"kind submission events")
            require(document["kind"]=="openrm:reviews:1" and type(document["events"]) is list,"review")
            sub="v2:"+identifier(document["submission"])
            row=db.execute("SELECT payload FROM notes WHERE id=?",(sub,)).fetchone()
            require(row,"missing submission")
            b=json.loads(row[0])
            validate_bundle(b)
            ids={k:{r["id"] for r in b[k+"s"]} for k in ("subject","observation")}
            for event in document["events"]:
                exact(event,"id kind item action reviewer reason recorded target")
                eid=identifier(event["id"])
                k=event["kind"]
                item=identifier(event["item"])
                require(k in ids and item in ids[k],"review item")
                reviewer=event["reviewer"]
                label(reviewer,120)
                label(event["reason"])
                require(datetime.fromisoformat(event["recorded"]).tzinfo is not None,"timestamp")
                action=event["action"]
                require(action in ("accept","reject","defer","withdraw","propose"),"decision")
                target=event["target"]
                version=None
                if k=="subject" and action in ("accept","reject","propose"):
                    version=check_target(target,b["area"],b["release"])
                else:
                    require(target is None and action!="propose","unexpected target")
                raw=json.dumps(event,sort_keys=True,ensure_ascii=False)
                previous=db.execute("SELECT submission,payload FROM field_events WHERE event=?",(eid,)).fetchone()
                if previous:
                    require(tuple(previous)==(sub,raw),"reused review ID")
                    continue
                if action=="withdraw":
                    require(db.execute("""SELECT 1 FROM current_field_reviews
                        WHERE submission=? AND item=? AND kind=? AND reviewer=?""",
                        (sub,item,k,reviewer)).fetchone(),"nothing to withdraw")
                db.execute("""INSERT INTO field_events
                    (event,submission,item,kind,reviewer,action,target,version,payload)
                    VALUES(?,?,?,?,?,?,?,?,?)""",
                    (eid,sub,item,k,reviewer,action,json.dumps(target,sort_keys=True) if target else None,version,raw))

def resolved(db):
    # Never arbitrate between competing reviews by counting votes.
    choices={}
    for sub,item,kind,decision,target in db.execute(
            "SELECT submission,item,kind,action,target FROM current_field_reviews"):
        choices.setdefault((sub,kind,item),set()).add((decision,target))
    return {key:next(iter(values))[1] for key,values in choices.items()
            if len(values)==1 and next(iter(values))[0]=="accept"}

def projection(db):
    links=resolved(db)
    for sub,payload in db.execute("SELECT id,payload FROM notes WHERE id LIKE 'v2:%' ORDER BY id"):
        bundle=json.loads(payload)
        for obs in bundle["observations"]:
            if (sub,"observation",obs["id"]) not in links:continue
            src=links.get((sub,"subject",obs["subject"]))
            if not src or obs["value"] is None:continue
            other=None
            if obs["property"] in ("crosses","connects_to","above","adjacent_to"):
                ref=links.get((sub,"subject",obs["value"]))
                if not ref or ref==src:continue
                other=json.loads(ref)
            yield dict(submission=sub,observation=obs,source=json.loads(src),destination=other,
                       rights=bundle["rights"],observed=bundle["observed"])

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("database")
    p.add_argument("files",nargs="*",type=Path)
    args=p.parse_args()
    db=sqlite3.connect(args.database)
    ingest(db,[])
    replay(db,(json.loads(f.read_bytes()) for f in args.files))
    print(json.dumps(list(projection(db)),ensure_ascii=False,indent=2))
