"""Keep current OSM source tags separate from the rendering stream."""
import gzip, os
import json
from pathlib import Path

folder = Path(os.environ.get("OPENRM_DATA", Path(__file__).resolve().parents[1] / "data/costanera"))
tags = {i:t for i,t,_ in map(json.loads, gzip.open(folder / "surface.ndjson.gz"))}
scene = json.loads((folder/"scene.json").read_text())
print(json.dumps({i:tags[i] for _,_,i in scene["ground"]},sort_keys=True,ensure_ascii=False,separators=(",",":")))
