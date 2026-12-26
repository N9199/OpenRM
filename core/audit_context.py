"""What a stable ID hides. Descriptive counts are per distinct sidewalk vertex."""

import csv
from collections import Counter

from topology import Graph, role

a, b = Graph.load("240101"), Graph.load("261225")
print("ways, vertices, typed vertices, crossing names")
for g in (a, b):
    print(
        len(g.ways),
        len(g.xy),
        sum(bool(role(d)) for d in g.ctx.values()),
        sum(bool(d["roads"]) for d in g.ctx.values()),
    )
    print(Counter(x for d in g.ctx.values() for x in role(d)))
print("persisting vertices", len(a.xy.keys() & b.xy.keys()))
for k in [
    "crossing_contact",
    "kerb",
    "steps_contact",
    "crossing_point",
    "kerb:height",
    "tactile_paving",
    "level",
    "crossed_road",
]:

    def val(g, n):
        t = g.ctx[n]
        if k == "crossed_road":
            return t["roads"]
        if k in ("kerb:height", "tactile_paving", "level"):
            return t["tags"].get(k)
        return k in role(t)

    counts = Counter()
    for i in a.xy.keys() & b.xy.keys():
        x, y = val(a, i), val(b, i)
        counts[
            "same"
            if x and x == y
            else "changed"
            if x and y
            else "lost"
            if x
            else "added"
            if y
            else "absent"
        ] += 1
    print(k, counts)
print("matches for vertices with any of four source roles")
C = Counter()
with open("vertices.csv") as f:
    for r in csv.DictReader(f):
        if r["role"] == "other":
            continue
        C[r["group"], r["mode"], r["state"]] += 1
for group in ("stable", "moved", "far", "absent"):
    for (
        mode
    ) in "nearest margin structure role hybrid guard anchors two cautious".split():
        print(
            group,
            mode,
            *(
                C[group, mode, s]
                for s in ("hit", "different", "ambiguous", "unresolved", "review")
            ),
        )
with open("paths.csv") as f:
    print(
        "paths spanning multiple records",
        Counter(
            (r["class"], r["result"])
            for r in csv.DictReader(f)
            if int(r["ways"] or 0) > 1
        ),
    )
