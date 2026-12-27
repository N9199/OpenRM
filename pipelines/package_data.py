"""Assemble and fingerprint the geographic payload. No renderer or site inputs."""
from hashlib import sha256
from pathlib import Path
import json
import shutil
import subprocess
import sys

from review import ROOT, DATA, compile_reviews, LOG, encode


CENTRO = ("scene.json", "transit.json", "street.json", "shell.json", "review.json",
          "tags.json", "GEDTM30.nav.json", "GEDTM30.json", "GEDTM30.bin", "GEDTM30.heights")


def stage_centro(district, target, release):
    """Only reviewed product names may cross the staging boundary."""
    if district.is_symlink():
        raise ValueError("linked district")
    for name in CENTRO:
        path = district / name
        if path.is_symlink() or not path.is_file():
            raise ValueError(name)
    source = json.loads((district/"scene.json").read_bytes())["source"]
    if not source:
        raise ValueError("missing district provenance")
    for name in CENTRO:
        if not name.endswith(".json") or name=="tags.json":
            continue
        item = json.loads((district/name).read_bytes())
        if item["release"] != release:
            raise ValueError(name)
        if name not in ("review.json", "shell.json") and item["id"] != "centro":
            raise ValueError(name)
        if name not in ("review.json", "shell.json", "GEDTM30.nav.json") and item["source"] != source:
            raise ValueError(name)
    target.mkdir()
    for name in CENTRO:
        shutil.copy(district/name, target/name)


def package(output):
    if output.exists():
        raise ValueError("choose a fresh output folder")
    base = output / "data/costanera"
    terrain = Path("experiments/terrain/generated")
    (base / "2024").mkdir(parents=True)
    (output / terrain).mkdir(parents=True)
    current, delta = compile_reviews([json.loads(line) for line in LOG.read_text().splitlines() if line.strip()])
    (base / "scene.json").write_text(encode(current))
    transit = json.loads((DATA/"transit.json").read_bytes())
    assert transit["release"] == current["release"]
    assert len({p["id"] for p in transit["points"]}) == len(transit["points"])
    street=json.loads((DATA/"street.json").read_bytes())
    assert street["source"]==transit["source"] and street["release"]==current["release"]
    ways=json.loads((DATA/"streets.json").read_bytes())
    assert ways["source"]==transit["source"] and ways["release"]==current["release"]
    shutil.copy(DATA/"streets.json",base/"streets.json")
    shutil.copy(terrain/"streets.json",output/terrain/"streets.json")
    shutil.copy(DATA/"street.json",base/"street.json")
    shutil.copy(DATA/"transit.json",base/"transit.json")
    (base / "journal-delta.jsonl").write_text("".join(encode(t)+"\n" for t in delta))
    with (base / "tags.json").open("w") as f:
        subprocess.run([sys.executable, ROOT/"pipelines/tags.py"],stdout=f,check=True)
    for name in ("scene.json","selectors.json","tags.json"):
        shutil.copy(DATA/"2024"/name,base/"2024"/name)
    old = json.loads((base/"2024/scene.json").read_bytes())
    assert old["release"] == "2024-01-01" and old["origin"] == current["origin"]
    for folder, scene in [(base,current),(base/"2024",old)]:
        shell="shell-"+scene["release"]+".json"
        shutil.copy(ROOT/terrain/shell,output/terrain/shell)
        assert scene["version"] == 1
        tags = json.loads((folder/"tags.json").read_bytes())
        assert all(str(row[2]) in tags for row in scene["ground"])
    for model in ("GEDTM30","ANADEM"):
        meta = json.loads((ROOT/terrain/(model+".json")).read_bytes())
        assert meta["release"] == current["release"]
        assert (ROOT/terrain/(model+".bin")).stat().st_size == 48*meta["triangles"]
        assert (ROOT/terrain/(model+".heights")).stat().st_size == 4*meta["side"]**2
        for suffix in (".json",".bin",".heights",".nav.json"):
            shutil.copy(ROOT/terrain/(model+suffix),output/terrain/(model+suffix))
    shutil.copy(terrain/"review.json",base/"review.json")
    district=terrain/"centro"
    stage_centro(district,output/"data/centro",current["release"])
    files={p.relative_to(output).as_posix():sha256(p.read_bytes()).hexdigest()
           for p in sorted(output.rglob("*")) if p.is_file()}
    manifest=dict(schema=1,scenes=[old["release"],current["release"]],
                  digest=sha256(encode(files).encode()).hexdigest(),sha256=files,
                  credits="https://n9199.github.io/OpenRM/experiments/terrain/",
                  terms="OSM ODbL 1.0. Elevation grids CC BY 4.0. Kimen adaptations for noncommercial use with attribution.")
    (output/"data/manifest.json").write_text(encode(manifest))
    print("Scene v1",manifest["digest"],len(files),"products")


if __name__=="__main__":
    package(Path(sys.argv[1]).resolve())
