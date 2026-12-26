"""Context selectors over versioned sidewalk multigraphs. Coordinates are in metres."""

import json
from collections import Counter, defaultdict
from functools import lru_cache
from itertools import pairwise
from math import dist, floor
from pathlib import Path


def role(d):
    tags = d["tags"]
    out = set()
    if any(edge[0] == "crossing" for edge in d["edges"]):
        out.add("crossing_contact")
    if tags.get("barrier") == "kerb" or tags.get("kerb") not in (None, "no"):
        out.add("kerb")
    if tags.get("highway") == "crossing":
        out.add("crossing_point")
    if any(edge[0] == "steps" for edge in d["edges"]):
        out.add("steps_contact")
    return out


class Graph:
    def __init__(self, ways, ctx):
        self.xy = {}
        self.out = defaultdict(list)
        self.ctx = ctx
        self.grid = defaultdict(list)
        self.ways = ways
        for w, (ids, pts) in ways.items():
            if len(ids) != len(pts):
                raise ValueError("way coordinates")
            for n, p in zip(ids, pts):
                if n in self.xy and self.xy[n] != p:
                    raise ValueError("node has two positions")
                self.xy[n] = p
            for j, (u, v) in enumerate(pairwise(ids)):
                if u == v:
                    continue
                self.out[u].append((v, w, j, 1))
                self.out[v].append((u, w, j, -1))
        for n, (x, y) in self.xy.items():
            self.grid[floor(x / 10), floor(y / 10)].append(n)
        self.signature = lru_cache(None)(self._signature)

    @classmethod
    def load(cls, stamp):
        return cls(
            json.loads(Path(stamp + ".walk").read_text()),
            {
                int(k): v
                for k, v in json.loads(Path(stamp + ".context").read_text()).items()
            },
        )

    def near(self, p, r):
        x, y = p
        for i in range(floor((x - r) / 10), floor((x + r) / 10) + 1):
            for j in range(floor((y - r) / 10), floor((y + r) / 10) + 1):
                for n in self.grid.get((i, j), []):
                    if dist(p, self.xy[n]) <= r:
                        yield n

    def _signature(self, n):
        d = self.ctx[n]
        arms = Counter(e[0] for e in d["edges"])
        neighbors = Counter(len(self.ctx[x]["edges"]) for x, *_ in self.out[n])
        return (
            len(d["edges"]),
            arms,
            neighbors,
            role(d),
            set(d["roads"]),
            d["tags"].get("level"),
        )

    def paths(self, start, end, max_edges=8, budget=400):
        """All simple paths in a finite horizon. Incomplete search fails closed."""
        if start == end:
            raise ValueError("distinct anchors required")
        pending = [([start], [])]
        answers = []
        while pending:
            if budget <= 0:
                return [], False
            budget -= 1
            ns, es = pending.pop()
            if ns[-1] == end:
                answers.append((ns, es))
            elif len(es) < max_edges:
                for v, w, i, d in self.out.get(ns[-1], []):
                    if v not in ns:
                        pending.append((ns + [v], es + [(w, i, d)]))
        return answers, True


def context_match(old, new, n, mode="cautious", radius=8.0, margin=0.5):
    """Compare unlabeled-by-ID candidates. Stable neighbors used only in anchored modes."""
    if mode not in (
        "cautious",
        "nearest",
        "structure",
        "role",
        "hybrid",
        "guard",
        "anchors",
        "two",
    ):
        raise ValueError("bad mode")
    p = old.xy[n]
    degree, arms, neighbors, roles, names, level = old.signature(n)
    # Leave the central node ID out. Only adjacent vertex IDs are reference points.
    anchors = {v for v, *_ in old.out[n] if v in new.xy}
    ranked = []
    for v in new.near(p, radius):
        d = dist(p, new.xy[v])
        deg, e, h, r, roads, l = new.signature(v)
        structure = abs(degree - deg) + 0.5 * sum(
            ((neighbors - h) + (h - neighbors)).values()
        )
        semantic = 2 * len(roles ^ r) + 0.5 * sum(((arms - e) + (e - arms)).values())
        if names and roads and names.isdisjoint(roads):
            semantic += 4
        common = sorted(anchors & {x for x, *_ in new.out[v]})
        reason = []
        if level and l and level != l:
            reason.append("level")
        if roles - r:
            reason.append("missing_role")
        if names and roads and names.isdisjoint(roads):
            reason.append("street")
        if mode == "two" and len(common) < 2:
            reason.append("anchors")
        cost = d
        if mode in ("structure", "hybrid", "cautious", "guard", "anchors", "two"):
            cost += structure
        if mode in ("role", "hybrid", "cautious", "guard", "anchors", "two"):
            cost += semantic
        if mode in ("anchors", "two"):
            cost += 4 * len(anchors - set(common))
        ranked.append(
            dict(
                node=v,
                distance=d,
                cost=cost,
                roles=sorted(r),
                common=common,
                blocked=reason
                if mode in ("cautious", "guard", "anchors", "two")
                else [],
            )
        )
    ranked.sort(key=lambda x: (x["cost"], x["node"]))
    if mode == "cautious" and ranked:
        best = ranked[0]
        closest = min(x["distance"] for x in ranked)
        veto = best["blocked"] or any(
            x["blocked"] and x["distance"] == closest for x in ranked
        )
        if veto or (best["distance"] > closest and len(best["common"]) < 2):
            return dict(state="review", node=None, alternatives=ranked)
    valid = [x for x in ranked if not x["blocked"]]
    status = (
        "unresolved"
        if not valid
        else "ambiguous"
        if len(valid) > 1 and valid[1]["cost"] - valid[0]["cost"] <= margin
        else "proposal"
    )
    return dict(
        state=status,
        node=valid[0]["node"] if status == "proposal" else None,
        alternatives=ranked,
    )


def between(g, a, b, role_required=None, max_edges=8, budget=400):
    paths, ok = g.paths(a, b, max_edges, budget)
    if not ok:
        return dict(state="incomplete", node=None, paths=[])
    eligible = set()
    for ns, _ in paths:
        interior = ns[1:-1]
        if role_required:
            eligible.update(n for n in interior if role_required in role(g.ctx[n]))
        elif len(interior) == 1:
            eligible.add(interior[0])
    status = (
        "unresolved"
        if not eligible
        else "ambiguous"
        if len(eligible) > 1 or len(paths) != 1
        else "proposal"
    )
    return dict(
        state=status,
        node=next(iter(eligible)) if status == "proposal" else None,
        paths=paths,
    )


ROLES = ("crossing_contact", "kerb", "crossing_point", "steps_contact")


def validate_between(record, s):
    if (
        set(s) != {"type", "role", "nodes", "index", "first", "last"}
        or s["type"] != "rm:between:1"
        or s["role"] not in ROLES
    ):
        raise ValueError("unsupported topological selector")
    ids = s["nodes"]
    if (
        record["shape"]["type"] != "LineString"
        or record["crs"] != "EPSG:32719"
        or not isinstance(ids, list)
        or len(ids) != len(record["shape"]["coordinates"])
        or not all(type(v) == int and v > 0 for v in ids)
    ):
        raise ValueError("invalid source node sequence")
    i, j, k = s["first"], s["index"], s["last"]
    if (
        not all(type(v) == int for v in (i, j, k))
        or not 0 <= i < j < k < len(ids)
        or len(set(ids[i : k + 1])) != k - i + 1
    ):
        raise ValueError("invalid source bracket")


def revisit(record, s, old, new):
    validate_between(record, s)
    ids = s["nodes"]
    key = record["key"].removeprefix("way/")
    if (
        key not in old.ways
        or old.ways[key][0] != ids
        or old.ways[key][1] != record["shape"]["coordinates"]
    ):
        raise ValueError("source does not match pinned way")
    x, n, y = [ids[s[k]] for k in ("first", "index", "last")]
    matches = [
        i for i in ids[s["first"] + 1 : s["last"]] if s["role"] in role(old.ctx[i])
    ]
    if matches != [n]:
        raise ValueError("source role not unique inside original bracket")
    result = between(new, x, y, s["role"])
    result["selected_source"] = n
    result["source_in_target"] = n in new.xy
    result["same_node"] = None if result["node"] is None else result["node"] == n
    result["search_state"] = result["state"]
    if result["same_node"] is False:
        result["state"] = "review"
    return result
