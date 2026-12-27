"""Check private, atomic, replay-safe intake of contradictory observations."""
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"pipelines"))
from field import ingest

db=sqlite3.connect(":memory:")
note=dict(kind="openrm:field:1",area="centro",release="2026-12-25",
          target=dict(type="point",epsg=32719,east=347590,north=6298736),
          feature="lift",observed=None,source="fixture",rights="private",
          observation="Visible",interpretation="",photo=None)
photo=dict(width=1600,height=800,sha256="a"*64,region=[0.2,0.3,0.4,0.7])
ingest(db,[note,note,dict(note,observation="Hidden",photo=photo)])
for bad in [dict(note,target=dict(note["target"],east=0)),
            dict(note,photo=dict(photo,region=[0.2,0.3,1.2,0.4])),
            dict(note,photo=dict(photo,gps="forbidden")),dict(note,rights="")]:
    try:
        ingest(db,[dict(note,source="rollback"),bad])
    except ValueError:
        continue
    raise AssertionError("invalid note accepted")
assert db.execute("select count(*) from notes").fetchone()[0]==2
print("PASS replay, conflicting notes, rollback, photo bounds and CRS")

from copy import deepcopy
from field import validate_bundle

asset=dict(type="photo",viewpoint="street",width=800,height=600,sha256="b"*64)
bundle=dict(kind="openrm:field:2",id="original",area=None,release=None,target=None,
    source="fixture",observed=None,rights="private",asset=asset,
    activity=dict(method="manual",agent="first"),
    selectors=[dict(id="crop",type="box",coordinates=[0,.2,.9,.7])],
    subjects=[dict(id=k,label=k,selectors=["crop"]) for k in ("deck","flight")],
    observations=[dict(id=str(i),subject="flight",selectors=["crop"],property="visible_steps",
                       value=i,basis="visible",uncertainty="") for i in range(100)])
edge=dict(bundle["observations"][0],id="link",property="connects_to",value="deck",
          basis="inferred",uncertainty="Landing occluded")
bundle["observations"].append(edge)
second=dict(bundle,id="second",activity=dict(method="manual",agent="second"))
ingest(db,[bundle,bundle,second])
assert db.execute("select count(*) from observations").fetchone()==(202,)
assert db.execute("select count(*) from assets").fetchone()==(1,)
for view in ["street","window","rooftop","satellite","aerial","unknown"]:
    validate_bundle(dict(bundle,asset=dict(asset,viewpoint=view)))
manual=dict(bundle,id="manual",asset=dict(type="field_note"),
            selectors=[dict(id="crop",type="whole",coordinates=None)])
ingest(db,[manual])
for patch in [dict(value="ghost"),dict(value="flight"),dict(subject="ghost"),dict(id="1"),
              dict(selectors=["other"]),dict(uncertainty=""),dict(property="bogus"),
              dict(property="visible_steps",value=True),dict(property="width_range_mm",value=[20,1])]:
    bad=deepcopy(bundle)
    bad["observations"][-1].update(patch)
    try:
        validate_bundle(bad)
    except ValueError:
        continue
    raise AssertionError(patch)
for bad in [dict(bundle,source="changed"),dict(bundle,id="bad",asset=dict(asset,height=4))]:
    try:
        ingest(db,[dict(manual,id="temp"),bad])
    except ValueError:
        continue
    raise AssertionError("identity conflict accepted")
assert db.execute("select count(*) from observations").fetchone()==(303,)
print("PASS v2 multi-subject, 100 claims plus link, shared root, distinct agents, manual and rollback")

from field_review import replay,projection

def event(id,kind,item,action="accept",way=None,reviewer="a"):
    target=None if way is None else dict(type="way",area="centro",release="2026-12-25",id=way)
    return dict(id=id,kind=kind,item=item,action=action,reviewer=reviewer,
                reason="fixture",recorded="2026-12-27T16:00:00Z",target=target)

def apply(*events):
    replay(db,[dict(kind="openrm:reviews:1",submission="original",events=list(events))])

first=[event("a","subject","flight",way=987546539),event("b","observation","link")]
apply(*first)
assert not list(projection(db)), "missing second endpoint"
apply(*first,event("c","subject","deck",way=29213269))
assert len(list(projection(db)))==1
apply(event("d","subject","deck",way=370100205,reviewer="b"))
assert not list(projection(db)), "competing identities"
apply(event("e","subject","deck","withdraw",reviewer="b"))
assert len(list(projection(db)))==1
for invalid in [event("f","subject","deck",way=1),event("b","observation","link","reject"),
                event("new","observation","absent")]:
    try:
        apply(event("tmp","observation","link","withdraw"),invalid)
    except ValueError:
        continue
    raise AssertionError("invalid decision")
assert len(list(projection(db)))==1
apply(event("g","observation","link","reject"))
assert not list(projection(db))
print("PASS review replay, conflicts, independent withdrawals, reference validation and rollback")
