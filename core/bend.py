"""Multi-edge bend transfer without target IDs during candidate generation."""

import csv
from collections import Counter, defaultdict
from math import dist

from bench import box, read
from geographic import candidates, decide

old, new = read("240101"), read("261225")
grid = defaultdict(set)
for key, (_, q) in new.items():
    for cell in box(q.p, 0):
        grid[cell].add(key)
rows = []
for w, (ids, p) in old.items():
    if w not in new:
        continue
    nn, q = new[w]
    if p.p == q.p:
        continue
    opts = []
    for i in range(1, len(ids) - 1):
        x, y, z = ids[i - 1 : i + 2]
        if nn.count(x) != 1 or nn.count(z) != 1 or x == z:
            continue
        if not 4 <= p.m[i + 1] - p.m[i - 1] <= 60:
            continue
        u, v, r = p.p[i - 1 : i + 2]
        sides = dist(u, v) * dist(v, r)
        cos = sum((a - b) * (b - c) for a, b, c in zip(u, v, r)) / sides
        if cos > 0.966:
            continue
        opts.append((cos, i, nn.index(x), nn.index(z)))
    if not opts:
        continue
    _, i, a, b = min(opts)
    src = p.p[i - 1 : i + 2]
    targets = {k: new[k][1] for c in box([src[0]], 2) for k in grid[c]}
    for method in ("endpoints", "curve"):
        res = decide(candidates(src, targets, method=method))
        state = res["state"]
        if state == "proposal":
            r = res["alternatives"][0]
            state = (
                "other_way"
                if r["target"] != w
                else "within"
                if max(abs(r["start_m"] - q.m[a]), abs(r["end_m"] - q.m[b])) <= 0.5
                and r["direction"] * (b - a) > 0
                else "off"
            )
        rows.append({"way": w, "mid": i, "method": method, "result": state})
print(Counter((r["method"], r["result"]) for r in rows))
with open("bends.csv", "w") as f:
    writer = csv.DictWriter(f, fieldnames=rows[0])
    writer.writeheader()
    writer.writerows(rows)
