"""Compare independent gzip streams for building-only partitions."""

import json, gzip, statistics
from pathlib import Path
from collections import defaultdict
from math import floor

root = Path(__file__).resolve().parents[1]
scene = root / "data/costanera/scene.json"
files = [
    scene,
    root / "index.html",
    *sorted((root / "viewer").glob("*")),
    *sorted((root / "vendor").glob("*.js")),
]
print(
    "bytes, gzip",
    [
        (f.name, len(f.read_bytes()), len(gzip.compress(f.read_bytes(), mtime=0)))
        for f in files
    ],
)
print(
    "total",
    sum(len(f.read_bytes()) for f in files),
    sum(len(gzip.compress(f.read_bytes(), mtime=0)) for f in files),
)
data = json.loads(scene.read_bytes())
for size in (1500, 500, 250, 125):
    tiles = defaultdict(list)
    for row in data["buildings"]:
        # Assign each whole way to its bounding-box midpoint, clamped at the pilot edge.
        key = tuple(
            max(0, min(1500 // size - 1, floor(((min(a) + max(a)) / 20 + 750) / size)))
            for a in zip(*row[4])
        )
        tiles[key].append(row)

    def encoded(rows):
        return len(
            gzip.compress(
                json.dumps(rows, separators=(",", ":"), ensure_ascii=False).encode(),
                mtime=0,
            )
        )

    lengths = [encoded(v) for v in tiles.values()]
    print(
        size,
        len(tiles),
        sum(lengths),
        statistics.median(lengths),
        max(lengths),
        round(
            sum(encoded(v) * len(v) for v in tiles.values()) / len(data["buildings"])
        ),
    )
