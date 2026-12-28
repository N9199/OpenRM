"""Find repeated edges on a shared visible strip. Never extend treads through a mask."""

import numpy as np


def strips(v):
    w, h = v["w"], v["h"]
    rows = [
        (a, (b + d) / 2, c, b, d)
        for a, b, c, d, s, _ in v["lines"]
        if s < 0 and c - a > 0.036 * w and abs(b - d) < 0.2 * (c - a)
    ]
    screens = [
        (x, y, u, z)
        for x, y, u, z in v["dark"]
        if z - y > 0.18 * h and u - x < 0.05 * w
    ]
    best = None
    for x in range(0, w, 10):
        seen = []
        for r in sorted((r for r in rows if r[0] <= x <= r[2]), key=lambda r: r[1]):
            if not seen or r[1] - seen[-1][1] > 4:
                seen.append(r)
        for a in range(len(seen) - 6):
            for b in range(a + 7, min(a + 24, len(seen)) + 1):
                group = seen[a:b]
                l, y, r, *_ = np.transpose(group)
                if y[-1] < 0.48 * h or y[0] < 0.27 * h or y[-1] - y[0] < 0.115 * h:
                    continue
                spacing = np.diff(y)
                if spacing.max() > h * 0.12 or min(spacing) < 6:
                    continue
                trend = np.polyval(
                    np.polyfit(np.arange(b - a - 1), spacing**-0.5, 1),
                    np.arange(b - a - 1),
                )
                error = np.sqrt(np.mean((spacing * trend**2 - 1) ** 2))
                if error > 0.175 or not 1.16 < trend[0] / trend[-1] < 2.3:
                    continue
                width = np.median(r - l)
                mask = []
                if width < 0.12 * w:
                    for edge in (l, r):
                        candidates = [
                            s
                            for s in screens
                            if s[1] < y[0] + 5
                            and s[3] > y[-1] - 5
                            and np.median(abs(edge - (s[0] + s[2]) / 2)) < 0.018 * w
                        ]
                        if candidates:
                            mask.append(
                                min(
                                    candidates,
                                    key=lambda s: abs(s[0] - np.median(edge)),
                                )
                            )
                    if len(mask) != 2 or mask[0] == mask[1] or b - a < 8:
                        continue
                elif np.median(r - l) < 0.14 * w or np.percentile(r - l, 90) < 0.2 * w:
                    continue
                score = len(group) - error
                if best is None or score > best[0]:
                    best = (score, dict(rows=group, mask=mask, error=error))
    return best and best[1]
