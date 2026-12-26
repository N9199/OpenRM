"""Rebuild the incident edge and role evidence used in the Santiago benchmark."""

import json
import sys
from collections import defaultdict
from pathlib import Path

import osmium as osm
from pyproj import Transformer

tr = Transformer.from_crs(4326, 32719, always_xy=True)


class Context(osm.SimpleHandler):
    def __init__(self):
        super().__init__()
        self.ways = {}
        self.nodes = {}

    def node(self, n):
        if not n.tags or not n.location.valid():
            return
        if not (-70.85 <= n.lon <= -70.45 and -33.65 <= n.lat <= -33.30):
            return
        keep = (
            "kerb",
            "barrier",
            "crossing",
            "tactile_paving",
            "highway",
            "level",
            "layer",
            "kerb:height",
        )
        tags = {k: n.tags[k] for k in keep if k in n.tags}
        if tags:
            self.nodes[n.id] = tags

    def way(self, w):
        h = w.tags.get("highway")
        if not h or w.tags.get("area") == "yes" or len(w.nodes) < 2:
            return
        a = w.nodes[0]
        if not a.location.valid() or not (
            -70.87 <= a.lon <= -70.43 and -33.67 <= a.lat <= -33.28
        ):
            return
        ids = [n.ref for n in w.nodes]
        if h in ("footway", "path", "steps", "pedestrian", "cycleway"):
            role = w.tags.get("footway") or h
            if role not in ("sidewalk", "crossing", "steps", "cycleway"):
                role = "path"
        elif h in (
            "primary",
            "secondary",
            "tertiary",
            "residential",
            "unclassified",
            "service",
            "trunk",
            "living_street",
        ):
            role = "road"
        else:
            return
        self.ways[w.id] = (ids, role, w.tags.get("name", "") if role == "road" else "")


for stamp in ("240101", "261225"):
    m = Context()
    m.apply_file(str(Path(sys.argv[1]) / (stamp + ".osm.pbf")), locations=True)
    walk = json.loads(Path(stamp + ".walk").read_text())
    vertices = {n for ids, _ in walk.values() for n in ids}
    roads = defaultdict(set)
    for ids, r, name in m.ways.values():
        if name:
            for n in ids:
                roads[n].add(name)
    data = {
        i: {"tags": m.nodes.get(i, {}), "edges": [], "roads": set()}
        for i in sorted(vertices)
    }
    for w, (ids, r, _) in m.ways.items():
        names = (
            set().union(*(roads.get(n, set()) for n in ids))
            if r == "crossing"
            else set()
        )
        for j, i in enumerate(ids):
            if i not in data:
                continue
            if names:
                data[i]["roads"].update(names)
            for k in (j - 1, j + 1):
                if 0 <= k < len(ids):
                    data[i]["edges"].append([r, ids[k], w])
    for d in data.values():
        d["roads"] = sorted(d["roads"])
    print(stamp, len(data), sum(bool(d["roads"]) for d in data.values()), flush=True)
    Path(stamp + ".context").write_text(
        json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    )
