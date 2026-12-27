"""Synthetic canary. No private attachments should be staged."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"pipelines"))
from package_data import CENTRO, stage_centro

with TemporaryDirectory() as tmp:
    src=Path(tmp)/"input"
    src.mkdir()
    meta=dict(id="centro",release="test",source="a")
    for name in CENTRO:
        (src/name).write_text(json.dumps(meta))
    (src/"photo.heic").write_text("canary")
    (src/"private").mkdir()
    (src/"private"/"notes.db").touch()
    target=Path(tmp)/"out"
    stage_centro(src,target,"test")
    assert {p.name for p in target.iterdir()} == set(CENTRO)
    assert len(CENTRO)==10
    for key in meta:
        (src/"street.json").write_text(json.dumps({**meta,key:"wrong"}))
        try:
            stage_centro(src,Path(tmp)/"bad","test")
        except ValueError:
            continue
        raise AssertionError(key)
    (src/"street.json").unlink()
    (src/"street.json").symlink_to(src/"photo.heic")
    try:
        stage_centro(src,Path(tmp)/"bad","test")
    except ValueError:
        pass
    else:
        raise AssertionError("linked file")
print("PASS staging canary, mismatched district, release, source and symlink")
