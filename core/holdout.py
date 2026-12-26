"""Predict an unseen middle node's station from bracketing nodes or geometry."""

import csv
from collections import Counter
from math import dist

from bench import read
from geographic import bracket, transfer


def run():
    old, new = read("240101"), read("261225")
    rows = []
    for w, (ids, p) in old.items():
        if w not in new:
            continue
        ids2, q = new[w]
        if p.p == q.p:
            continue
        opts = []
        for i in range(1, len(ids) - 1):
            triple = ids[i - 1 : i + 2]
            if any(ids2.count(x) != 1 or ids.count(x) != 1 for x in triple):
                continue
            a, j, b = map(ids2.index, triple)
            if (a - j) * (b - j) >= 0:
                continue
            span = min(p.m[i] - p.m[i - 1], p.m[i + 1] - p.m[i])
            if span < 1:
                continue
            opts.append((span, i, a, j, b))
        if not opts:
            continue
        _, i, a, j, b = max(opts)
        s = p.m[i]
        ctrl = [(p.m[i - 1], q.m[a]), (p.m[i + 1], q.m[b])]
        z = transfer(s, p.m[i + 1], ctrl)[0]
        d = dist(p.p[i], q.p[j])
        near = q.project(p.p[i])[0][1]
        fraction = s * q.L / p.L
        estimates = {
            "calibrated": z,
            "projected": near,
            "fraction": fraction,
            "oriented_fraction": fraction if a < b else q.L - fraction,
            "agree": z if abs(z - near) <= 0.5 else None,
        }
        estimates.update(bracket(p, i, q, a, b))
        for method, value in estimates.items():
            err = abs(value - q.m[j]) if value is not None else None
            rows.append(
                {
                    "way": w,
                    "old_index": i,
                    "new_index": j,
                    "method": method,
                    "group": "moved" if d > 0.5 else "stable",
                    "shift_m": round(d, 4),
                    "error_m": None if err is None else round(err, 4),
                    "result": "abstain"
                    if err is None
                    else "within"
                    if err <= 0.5
                    else "off",
                }
            )
    with open("holdout.csv", "w") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    print(Counter((r["group"], r["method"], r["result"]) for r in rows))


if __name__ == "__main__":
    run()
