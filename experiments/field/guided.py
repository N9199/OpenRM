"""Guided private correspondence proposals. No raw pixels or EXIF."""

import numpy as np
import cv2 as cv
from itertools import combinations
from scipy.spatial.distance import cdist
from sparse_pairs import unpack
from joint_route import project


def reciprocal(cost, ratio, limit):
    if min(cost.shape) < 2:
        return []
    order = cost.argmin(axis=1)
    rev = cost.argmin(axis=0)
    alt = np.partition(cost, 1, axis=1)[:, 1]
    return [
        (int(i), int(j))
        for i, j in enumerate(order)
        if rev[j] == i and cost[i, j] < min(limit, ratio * alt[i])
    ]


def axial(H, source, target):
    # Compare finite overlapping line intervals, allowing for different endpoints.
    if not len(source) or not len(target):
        return []
    a, b = np.array(source, float), np.array(target, float)
    ends = project(H, a[:, :4].reshape(-1, 2)).reshape(-1, 2, 2)
    d = b[:, 2:4] - b[:, :2]
    length = np.linalg.norm(d, axis=1)
    u = d / np.maximum(1, length[:, None])
    diff = ends[:, :, None, :] - b[None, None, :, :2]
    dist = np.abs(diff[:, :, :, 0] * u[:, 1] - diff[:, :, :, 1] * u[:, 0])
    along = (diff * u).sum(axis=3)
    overlap = np.minimum(length, along.max(axis=1)) - np.maximum(0, along.min(axis=1))
    support = np.minimum(
        length, np.linalg.norm(ends[:, 1] - ends[:, 0], axis=1)[:, None]
    )
    valid = (
        (overlap >= np.maximum(16, 0.55 * support))
        & (dist.max(axis=1) < 5)
        & (a[:, 4, None] * b[:, 4] * np.sign(along[:, 1] - along[:, 0]) > 0)
    )
    cost = np.where(valid, dist.mean(axis=1) + 3 / np.maximum(overlap, 1), 100.0)
    return reciprocal(cost, 0.85, 3.5)


def match(records, feats, i, j, H, seed=()):
    x, a = feats[i]
    y, b = feats[j]
    if min(len(a), len(b)) < 2:
        return dict(pair=[i, j], points=[], lines=[], seed=list(seed))
    d = cdist(project(H, x), y)
    rev = cdist(x, project(np.linalg.inv(H), y))
    # Keep the two-view search window wider than the geometric tolerance.
    cost = np.full(d.shape, 999.0)
    p, q = np.where((d <= 26) & (rev <= 26))
    cost[p, q] = np.unpackbits(a[p] ^ b[q], axis=1).sum(axis=1)
    cost[(d > 26) | (rev > 26)] = 999
    g = reciprocal(cost, 0.86, 56)
    locked = dict(seed)
    blocked = set(locked.values())
    g = [(u, v) for u, v in g if u not in locked and v not in blocked]
    return dict(
        pair=[i, j],
        points=list(seed) + g,
        lines=axial(H, records[i]["lines"], records[j]["lines"]),
        seed=list(seed),
    )


def closed(links, key):
    u, v, w = [dict(a[key]) for a in links]
    return [(x, y, v[y]) for x, y in u.items() if y in v and w.get(x) == v[y]]


def search(packet, seeds):
    records = packet["records"]
    feats = list(map(unpack, records))
    H = {}
    links = {}
    for p in seeds:
        i, j = p["pair"]
        h = np.array(p["H"])
        H[i, j] = h
        H[j, i] = np.linalg.inv(h)
        links[i, j] = match(records, feats, i, j, h, p["features"])
    # Propose absent edges via a two-hop path, retaining only three-way support.
    edges = list(links)
    for i, j, k in combinations(sorted(set(t for e in edges for t in e)), 3):
        keys = [(i, j), (j, k), (i, k)]
        missing = [key for key in keys if key not in edges]
        if len(missing) != 1:
            continue
        u, v = missing[0]
        t = next(a for a in (i, j, k) if a not in (u, v))
        m = match(records, feats, u, v, H[t, v] @ H[u, t])
        ls = [m if e == (u, v) else links[e] for e in keys]
        if len(closed(ls, "points")) >= 6 and len(closed(ls, "lines")) >= 3:
            if (u, v) not in links or len(m["points"]) > len(links[u, v]["points"]):
                links[u, v] = m
    return list(links.values())


def triples(links):
    lookup = {tuple(l["pair"]): l for l in links}
    for i, j in lookup:
        for a, k in lookup:
            if j == a and (i, k) in lookup:
                yield [lookup[i, j], lookup[j, k], lookup[i, k]]
