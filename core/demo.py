"""Create the portable example from one real footprint group. All claims are fictional."""

import json
from pathlib import Path

from rm import encode

here = Path(__file__).parent
span = {"start": "2026-12-25", "end": "2027-01-05"}


def commit(i, why, add, cut=None):
    return {
        "v": 1,
        "id": f"t{i}",
        "recorded": f"2027-01-{i:02}",
        "agent": "demo",
        "why": why,
        "add": add,
        "cut": cut or [],
    }


def link(name, obs, entity, period=span):
    return dict(id=name, kind="link", obs=obs, entity=entity, **period)


def observation(i, value, root, prop="east_eaves_above_ground"):
    return dict(
        id=i,
        kind="obs",
        record="r0",
        selector="east facade, original outline r0"
        if prop.startswith("east")
        else "roof on r0",
        scope="east-wall-1" if prop.startswith("east") else "roof",
        property=prop,
        unit="mm",
        value=value,
        root=root,
        **span,
    )


def demo():
    g = json.loads((here / "footprints.json").read_text())
    records = [
        {
            "id": f"r{i}",
            "kind": "record",
            "source": r["side"],
            "key": r["key"],
            "release": "2026-12-25" if r["side"] == "OSM" else "v3/967",
            "crs": "EPSG:32719",
            "shape": r["geometry"],
            "rights": "ODbL-1.0",
        }
        for i, r in enumerate(g)
    ]
    entities = [{"kind": "entity", "id": i, "type": "building"} for i in "ABC"]
    group = dict(
        id="candidate",
        kind="group",
        left=["r0"],
        right=["r1", "r2"],
        relation="candidate_coverage",
        **span,
    )
    yield commit(
        1,
        "Import footprints and propose a coverage correspondence",
        records + entities + [group],
    )
    yield commit(
        2,
        "Record field evidence and initial attachment",
        [observation("field", 8400, "survey1"), link("original", "field", "A")],
    )
    yield commit(
        3,
        "Add republication, conflicting survey and distinct roof property",
        [
            observation("copy", 8400, "survey1"),
            observation("other", 9000, "survey2"),
            observation("peak", 10600, "survey1", "peak_above_ground"),
        ]
        + [link(i + "-A", i, "A") for i in ("copy", "other", "peak")],
    )
    yield commit(
        4,
        "Alternative interpretation of the facade",
        [link("new", "field", "B"), link("copy-B", "copy", "B")],
    )
    yield commit(
        5,
        "Reject original target for these dates only",
        [],
        [
            {"target": i, "start": "2026-12-25", "end": "2027-01-01"}
            for i in ("original", "copy-A")
        ],
    )
    yield commit(
        6,
        "A hypothetical physical split, independently asserted",
        [
            {
                "id": "split",
                "kind": "event",
                "relation": "split",
                "left": ["A"],
                "right": ["B", "C"],
                "start": "2027-01-03",
                "end": "2027-01-04",
            }
        ],
    )


if __name__ == "__main__":
    for t in demo():
        print(encode(t))
