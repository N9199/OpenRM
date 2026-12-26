"""Synthetic compact walk example. Coordinates are illustrative only."""

from rm import encode


def scenario():
    period = {"start": "2024-01-01", "end": "2025-01-01"}
    line = [[350000, 6300000], [350020, 6300000]]

    def pair(key, carrier, release, flip=False, **patch):
        y = patch.pop("offset", 6)
        pts = [[x, b + y] for x, b in line]
        if flip:
            pts.reverse()
        if carrier.endswith("_line") or carrier == "road_side":
            shape = dict(type="LineString", coordinates=pts)
        else:
            shape = dict(
                type="Polygon",
                coordinates=[pts + [[x, b + 2] for x, b in pts[::-1]] + [pts[0]]],
            )
        f = dict(
            id=key,
            kind="facet",
            record="r-" + key,
            role="walkway",
            carrier=carrier,
            part="whole" if not carrier.endswith("_face") else "mesh#face-71",
            first="east" if flip else "west",
            last="west" if flip else "east",
            side="right" if flip else "left",
            corridor="demo-road",
            level="0",
            support="through-zone",
            evidence="illustrative site inventory " + key,
            **period,
        )
        f.update(patch)
        return [
            dict(
                id="r-" + key,
                kind="record",
                source="invented",
                key=key,
                release=release,
                shape=shape,
                rights="synthetic",
                crs="EPSG:32719",
            ),
            f,
        ]

    def tx(i, why, add, cut=None):
        return dict(
            v=3,
            id="scenario-" + str(i),
            recorded=f"2026-01-0{i}",
            agent="fixture",
            why=why,
            add=add,
            cut=cut or [],
        )

    obs = dict(
        id="width",
        kind="obs",
        record="r-road",
        selector={"type": "rm:role:1", "extent": "between", "facet": "road"},
        scope="through-zone",
        property="clear_width",
        unit="mm",
        value=1450,
        root="illustration",
        **period,
    )
    yield tx(
        1,
        "original road-side attribution",
        pair("road", "road_side", "base", offset=0) + [obs],
    )
    yield tx(
        2,
        "surveyed line, area, face and distractors",
        pair("line", "walk_line", "lines", True)
        + pair("area", "walk_area", "areas")
        + pair("face", "walk_face", "faces")
        + pair("opposite", "walk_area", "areas", side="right", offset=-7)
        + pair("bridge", "walk_area", "areas", level="1")
        + pair("ramp", "ramp_area", "areas", role="ramp")
        + pair("partial", "walk_area", "areas", last="mid")
        + pair("edge", "walk_area", "areas", support="furniture-zone"),
    )
    yield tx(3, "second plausible area", pair("rival", "walk_area", "areas", offset=7))
    yield tx(
        4,
        "correct attribution for first half only",
        [],
        [{"target": "rival", "start": "2024-01-01", "end": "2024-07-01"}],
    )
    yield tx(
        5,
        "new possible area with missing level",
        pair("unknown", "walk_area", "areas", level="?"),
    )


if __name__ == "__main__":
    for t in scenario():
        print(encode(t))
