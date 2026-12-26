"""Two-hop controls around old tagged locations. Target middle ID is withheld."""

import csv
from collections import Counter

from topology import Graph, between, role

a, b = Graph.load("240101"), Graph.load("261225")
seen = set()
counts = Counter()
with open("extended.csv", "w") as f:
    out = csv.writer(f)
    out.writerow(
        ["node", "role", "first", "last", "present", "method", "state", "target"]
    )
    for w, (ids, pts) in a.ways.items():
        for i in range(2, len(ids) - 2):
            n = ids[i]
            x, y = ids[i - 2], ids[i + 2]
            if (
                len(set(ids[i - 2 : i + 3])) != 5
                or n in seen
                or x not in b.xy
                or y not in b.xy
            ):
                continue
            types = role(a.ctx[n])
            if not types:
                continue
            typ = next(
                t
                for t in ("kerb", "crossing_contact", "steps_contact", "crossing_point")
                if t in types
            )
            if any(typ in role(a.ctx[m]) for m in [ids[i - 1], ids[i + 1]]):
                continue
            seen.add(n)
            present = n in b.xy
            answer = between(b, x, y, typ)
            for method in ("middle", "role"):
                v = answer["node"]
                state = answer["state"]
                if method == "middle":
                    ps = answer["paths"]
                    v = ps[0][0][2] if len(ps) == 1 and len(ps[0][0]) == 5 else None
                    state = "abstain"
                if v is not None:
                    state = "hit" if v == n else "different"
                counts[present, method, state] += 1
                out.writerow([n, typ, x, y, present, method, state, v])
print(counts)
