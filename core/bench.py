"""Blind geometry retrieval against a surviving OSM node-pair proxy."""

import csv
import itertools
import json
import math
from collections import Counter, defaultdict

from geographic import Path, candidates, decide, transfer


def read(stamp):
    with open(stamp + ".walk") as f:
        data = json.load(f)
    out = {}
    for k, (ids, xy) in data.items():
        try:
            p = Path(xy)
        except ValueError:
            continue
        out[k] = (ids, p)
    return out


def box(p, r):
    x, y = zip(*p)
    for i in range(math.floor((min(x) - r) / 50), math.floor((max(x) + r) / 50) + 1):
        for j in range(
            math.floor((min(y) - r) / 50), math.floor((max(y) + r) / 50) + 1
        ):
            yield i, j


def run():
    old, new = read("240101"), read("261225")
    print(len(old), len(new))
    grid = defaultdict(set)
    pairs = defaultdict(list)
    for k, (ids, p) in new.items():
        for cell in box(p.p, 0):
            grid[cell].add(k)
        for j, (a, b) in enumerate(itertools.pairwise(ids)):
            pairs[tuple(sorted((a, b)))].append((k, j))
    rows = []
    for w, (ids, p) in old.items():
        choices = []
        for i, (a, b) in enumerate(itertools.pairwise(ids)):
            dest = pairs[tuple(sorted((a, b)))]
            if len(dest) != 1:
                continue
            k, j = dest[0]
            ids2, q = new[k]
            f, g = q.m[j : j + 2]
            if ids2[j] != a:
                f, g = g, f
            l, h = p.m[i : i + 2]
            if h - l < 5 or abs(g - f) < 5:
                continue
            choices.append((min(h - l, 40), -i, k, j, f, g, l, h))
        if not choices:
            continue
        _, neg, k, j, f, g, l, h = max(choices)
        i = -neg
        ids2, q = new[k]
        # Select up to 20 m centered on the old edge. Preserve fractional labels.
        width = min(0.3, 10 / (h - l))
        s, t = [l + (h - l) * x for x in (0.5 - width, 0.5 + width)]
        a, b = [f + (g - f) * x for x in (0.5 - width, 0.5 + width)]
        src = p.section(s, t)
        change = max(math.dist(src[0], q.at(a)), math.dist(src[-1], q.at(b)))
        group = (
            "moved" if change > 0.5 else "edited" if w != k or p.p != q.p else "same"
        )
        paths = {u: new[u][1] for c in box([src[0]], 3) for u in grid[c]}

        def report(
            method,
            r=None,
            state="unresolved",
            *,
            a=a,
            b=b,
            w=w,
            k=k,
            i=i,
            group=group,
            f=f,
            g=g,
            change=change,
        ):
            err = None
            if r:
                key, x, y = r
                if key != k:
                    state = "other_way"
                else:
                    err = max(abs(x - a), abs(y - b))
                    state = "within" if err <= 0.5 and (x - y) * (a - b) > 0 else "off"
            rows.append(
                {
                    "old": w,
                    "new": k,
                    "edge": i,
                    "group": group,
                    "reverse": int(f > g),
                    "changed_id": int(w != k),
                    "shift_m": round(change, 4),
                    "method": method,
                    "result": state,
                    "error_m": None if err is None else round(err, 4),
                }
            )

        z = new.get(w)
        report("fraction", (w, s * z[1].L / p.L, t * z[1].L / p.L) if z else None)
        report("distance", (w, s, t) if z and t <= z[1].L else None)
        ctrl = None
        if z:
            controls = [
                (p.m[ii], z[1].m[z[0].index(node)])
                for ii, node in enumerate(ids)
                if node not in ids[i : i + 2] and z[0].count(node) == 1
            ]
            try:
                ctrl = (w, *transfer(s, t, controls))
            except ValueError:
                pass
        report("outer_controls", ctrl)
        for method in ("curve", "endpoints"):
            hits = list(candidates(src, paths, radius=3.0, method=method))
            for radius, gap in [(1.0, 500), (2.0, 500), (3.0, 500), (2.0, 0)]:
                d = decide([x for x in hits if x["error_mm"] <= radius * 1000], gap)
                r = None
                if d["state"] == "proposal":
                    x = d["alternatives"][0]
                    r = x["target"], x["start_m"], x["end_m"]
                report(f"{method}_{radius:g}_{gap}", r, d["state"])
    with open("walk_results.csv", "w") as out:
        w = csv.DictWriter(out, fieldnames=rows[0])
        w.writeheader()
        w.writerows(rows)
    for group in ("same", "edited", "moved"):
        rr = [r for r in rows if r["group"] == group]
        for method in sorted({r["method"] for r in rr}):
            print(
                group, method, Counter(r["result"] for r in rr if r["method"] == method)
            )


if __name__ == "__main__":
    run()
