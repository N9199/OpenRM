"""Private route experiment. No network access, no geographic updates."""

import json, sys
import numpy as np
from sparse_pairs import pairs
from patches import solve, shared_edges, camera
from interruptions import strips
from constrained import assess


def recover(packet, links=None):
    if packet["schema"] != "openrm.sparse.1":
        raise ValueError("schema")
    records = packet["records"]
    plain = [{k: v for k, v in r.items() if k not in ("points", "regions")} for r in records]
    before = assess(dict(schema="openrm.lines.1", records=plain))
    proposals = []
    for i, (v, original) in enumerate(zip(plain, before["views"])):
        if "flight" in original:
            continue
        trial = strips(v)
        if trial:
            proposals.append(dict(view=i, status="unverified-pattern", **trial))
    patches = []
    for link in pairs(packet) if links is None else links:
        fit = solve(link, plain)
        edges = shared_edges(link, plain)
        row = {**link, **fit, "edges": edges}
        if fit["status"] == "relative":
            if len(edges) < 3:
                row.update(status="withheld", reason="insufficient shared lines")
                row.pop("grids")
            else:
                n = np.array(fit["alternatives"][0]["normal"])
                xy = np.array(edges).reshape(-1, 2)
                rays = (
                    np.c_[xy, np.ones(len(xy))]
                    @ np.linalg.inv(camera(plain[link["pair"][0]])).T
                )
                row["segments"] = (
                    (rays / (rays @ n)[:, None]).reshape(-1, 2, 3).tolist()
                )
        patches.append(row)
    return dict(
        schema="openrm.route.1",
        before=before,
        patterns=proposals,
        patches=patches,
        mapEligible=False,
    )


if __name__ == "__main__":
    with open(sys.argv[1]) as f:
        print(json.dumps(recover(json.load(f)), allow_nan=False))
