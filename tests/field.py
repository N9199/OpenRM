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
