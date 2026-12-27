"""Synthetic decisions only. Never add these observations to the pilot."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/"pipelines"))
from review import DATA, compile_reviews, Store

way=1179710949
p=dict(kind="openrm:height:1",way=way,release="2026-12-25",observed="2026-12-24",
       height_mm=299800,uncertainty_mm=500,method="synthetic",evidence="fixture",rights="test only")
e=dict(action="accept",proposal=p,reviewer="test",recorded="2026-12-27",reason="test only")
other=dict(e,proposal=dict(p,height_mm=301000,evidence="second fixture"))
def height(scene):
    row=next(r for r in scene["buildings"] if r[0]==way)
    assert row[2]==300000
    return row[6:] or None

assert height(compile_reviews([dict(e,action="reject")])[0]) is None
conflict, _=compile_reviews([e,other])
assert height(conflict) is None and conflict["conflicts"]==[way]
scene,delta=compile_reviews([e,other,dict(other,action="withdraw")])
assert height(scene)==[299800]
store=Store()
store.append(json.loads((DATA/"costanera.jsonl").read_bytes()))
for c in delta:store.append(c)
assert store.query("2026-12-24",4)==store.model.edges("2026-12-24",4)
assert len(store.query("2026-12-24",3))==2 and len(store.query("2026-12-24",4))==1
for bad in [[e,e],[dict(e,action="withdraw")],[dict(e,proposal=dict(p,release="2024-01-01"))],
            [dict(e,proposal=dict(p,height_mm=-5))],[dict(e,proposal=dict(p,way=0))]]:
    try:compile_reviews(bad)
    except ValueError:continue
    raise AssertionError(bad)
with tempfile.TemporaryDirectory() as d:
    d=Path(d)
    log=d/"log"
    log.touch()
    proposal=d/"example.json"
    proposal.write_text(json.dumps(p))
    cmd=[sys.executable,root/"pipelines/review.py","--log",log]
    subprocess.run(cmd+["decide","accept",proposal,"--reviewer","test","--recorded","2026-12-27","--reason","fixture"],check=True)
    for prefix,expected in [(0,None),(1,[299800])]:
        subprocess.run(cmd+["--prefix",str(prefix),"build",d],check=True)
        assert height(json.loads((d/"scene.json").read_text()))==expected
print("PASS review, journal replay, conflict, withdrawal and prior scene")
