import csv
from collections import Counter
from math import dist

from topology import Graph, between, context_match, role


def run():
    a, b = Graph.load("240101"), Graph.load("261225")
    modes = "nearest margin structure role hybrid guard anchors two cautious".split()
    count = Counter()
    with open("vertices.csv", "w") as f:
        writer = csv.writer(f)
        writer.writerow(["source", "group", "role", "mode", "state", "target"])
        for n, p in a.xy.items():
            d = dist(p, b.xy[n]) if n in b.xy else None
            group = (
                "absent"
                if d is None
                else "stable"
                if d <= 0.5
                else "moved"
                if d <= 8
                else "far"
            )
            label = "+".join(sorted(role(a.ctx[n]))) or "other"
            for mode in modes:
                res = context_match(
                    a,
                    b,
                    n,
                    "nearest" if mode == "margin" else mode,
                    margin=0 if mode == "nearest" else 0.5,
                )
                result = (
                    res["state"]
                    if res["node"] is None
                    else "hit"
                    if res["node"] == n
                    else "different"
                )
                count[group, mode, result] += 1
                writer.writerow([n, group, label, mode, result, res["node"]])
    for group in ("stable", "moved", "far", "absent"):
        for m in modes:
            print(
                group,
                m,
                *(
                    count[group, m, x]
                    for x in ["hit", "different", "ambiguous", "unresolved", "review"]
                ),
            )
    paths = Counter()
    with open("paths.csv", "w") as f:
        writer = csv.writer(f)
        writer.writerow(["source", "a", "b", "class", "ways", "result", "target"])
        for n in a.xy:
            adj = sorted({v for v, *_ in a.out[n]})
            if len(adj) != 2 or not all(v in b.xy for v in adj):
                continue
            r = between(b, *adj)
            if r["node"] is not None:
                state = "hit" if r["node"] == n else "different"
            else:
                state = r["state"]
            ways = (
                len({e[0] for e in r["paths"][0][1]}) if len(r["paths"]) == 1 else None
            )
            cat = (
                "absent"
                if n not in b.xy
                else "moved"
                if dist(a.xy[n], b.xy[n]) > 0.5
                else "stable"
            )
            writer.writerow([n, *adj, cat, ways, state, r["node"]])
            paths[cat, state] += 1
    print(paths)


if __name__ == "__main__":
    run()
