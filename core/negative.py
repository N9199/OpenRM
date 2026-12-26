"""Stress test rank-based transfer when a vertex ID no longer exists locally."""

from collections import Counter

from bench import read

old, new = read("240101"), read("261225")
counts = Counter()
for w, (ids, p) in old.items():
    if w not in new:
        continue
    nn, q = new[w]
    if p.p == q.p:
        continue
    for i in range(1, len(ids) - 1):
        x, y, z = ids[i - 1 : i + 2]
        if (
            any(ids.count(n) != 1 for n in (x, y, z))
            or nn.count(x) != 1
            or nn.count(z) != 1
        ):
            continue
        if min(p.m[i] - p.m[i - 1], p.m[i + 1] - p.m[i]) < 1:
            continue
        a, b = nn.index(x), nn.index(z)
        key = (
            "same"
            if abs(a - b) == 2 and nn[(a + b) // 2] == y
            else "different"
            if abs(a - b) == 2
            else "abstain"
        )
        counts["missing" if y not in nn else "present", key] += 1
print(counts)
