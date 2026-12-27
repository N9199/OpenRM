"""Compare startup bytes for one visit, compressing each asset separately."""

import gzip
from pathlib import Path

app = Path(__file__).resolve().parent
root = app.parents[1]
shared = [root / "viewer" / name for name in (
    "model.js", "layers.js", "snapshots.js", "walk.js", "ground.js", "evidence.js", "proposal.js"
)] + [root / "data/costanera/scene.json"]
for title, paths in [
    (
        "Three.js",
        [
            root / "index.html",
            root / "viewer/app.js",
            root / "viewer/style.css",
            *sorted((root / "vendor").glob("*.js")),
        ],
    ),
    (
        "Bevy",
        [
            app / "index.html",
            app / "pkg/relieve.js",
            app / "pkg/relieve_bg.wasm",
            *sorted((app / "pkg/snippets").rglob("*.js")),
        ],
    ),
]:
    raw = compressed = 0
    for path in paths + shared:
        b = path.read_bytes()
        n = len(gzip.compress(b, compresslevel=9, mtime=0))
        print(path.relative_to(root), len(b), n)
        raw += len(b)
        compressed += n
    print(title, raw, compressed)
