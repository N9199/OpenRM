"""Snapshot-bound selections with actual OSM tags, not observed accessibility claims."""

from rm import encode
from topology import Graph, role


def example():
    old = Graph.load("240101")
    objects = []
    for key, n, label in [
        ("79788258", 2726241652, "crossing"),
        ("259284763", 2910186907, "replacement"),
    ]:
        ids, pts = old.ways[key]
        j = ids.index(n)
        objects.append(
            dict(
                kind="record",
                id=key,
                source="OSM via Geofabrik",
                key="way/" + key,
                release="2024-01-01",
                shape=dict(type="LineString", coordinates=pts),
                crs="EPSG:32719",
                rights="ODbL-1.0",
            )
        )
        objects.append(
            dict(
                kind="obs",
                id=label,
                record=key,
                selector=dict(
                    type="rm:between:1",
                    role="crossing_point",
                    nodes=ids,
                    index=j,
                    first=j - 2,
                    last=j + 2,
                ),
                scope="source tag",
                property="mapped_crossing",
                unit="boolean",
                value=int("crossing_point" in role(old.ctx[n])),
                root="osm/node/" + str(n),
                start="2024-01-01",
                end="2024-01-02",
            )
        )
    return dict(
        v=3,
        id="real",
        recorded="2026-12-26",
        agent="network_demo.py",
        why="locate historical tag subjects",
        add=objects,
        cut=[],
    )


if __name__ == "__main__":
    print(encode(example()))
