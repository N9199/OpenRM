"""Open RM v3 semantic selectors. Match a declared span across carriers, never infer equality."""

from geographic import require

# A relation between a measured property, a feature role and admissible carriers.
SUPPORT = {
    "clear_width": ("walkway", {"road_side", "walk_line", "walk_area", "walk_face"}),
    "surface_material": ("walkway", {"walk_line", "walk_area", "walk_face"}),
    "kerb_height": ("kerb", {"kerb_line", "kerb_boundary", "kerb_face"}),
    "ramp_slope": ("ramp", {"ramp_line", "ramp_area", "ramp_face"}),
    "wall_material": ("wall", {"wall_line", "wall_face"}),
}


def validate_facet(x, record):
    require(
        x["carrier"] in set.union(*(c for _, c in SUPPORT.values())), "unknown carrier"
    )
    carrier = x["carrier"]
    require(
        any(x["role"] == r and carrier in carriers for r, carriers in SUPPORT.values()),
        "invalid carrier role",
    )
    require(
        x["first"] != x["last"] and x["side"] in ("left", "right", "center", "unknown"),
        "bad frame",
    )
    require(
        x["first"] != "?" and x["last"] != "?" and x["corridor"] != "?",
        "unresolved frame",
    )
    line = carrier.endswith("_line") or carrier == "road_side"
    require(
        record["shape"]["type"] == ("LineString" if line else "Polygon"),
        "carrier geometry mismatch",
    )
    require(x["part"] != "?", "specific part locator required")
    require(
        x["part"] != "whole" or not carrier.endswith(("_face", "_boundary")),
        "explicit face/boundary locator required",
    )


def validate_obs(x, objects):
    s = x["selector"]
    require(
        set(s) == {"type", "facet", "extent"} and s["extent"] == "between",
        "expected a whole bracket",
    )
    f = objects.get(s["facet"])
    require(
        f and f["kind"] == "facet" and f["record"] == x["record"],
        "source facet mismatch",
    )
    require(f["start"] <= x["start"] and x["end"] <= f["end"], "outside source support")
    require(supported(x["property"], f), "incompatible source property")


def supported(prop, f):
    return (
        prop in SUPPORT
        and f["role"] == SUPPORT[prop][0]
        and f["carrier"] in SUPPORT[prop][1]
    )


def conditions(prop, src, dst):
    flip = {"left": "right", "right": "left", "center": "center", "unknown": "unknown"}
    rev = src["first"] == dst["last"] and src["last"] == dst["first"]
    direct = src["first"] == dst["first"] and src["last"] == dst["last"]
    side = flip[src["side"]] if rev else src["side"]
    return {
        "property_role": supported(prop, dst) and supported(prop, src),
        "corridor": src["corridor"] == dst["corridor"],
        "bracket": rev or direct,
        "side": None if "unknown" in (side, dst["side"]) else side == dst["side"],
        "level": None
        if "?" in (src["level"], dst["level"])
        else src["level"] == dst["level"],
        "scope": None
        if "?" in (src["support"], dst["support"])
        else src["support"] == dst["support"],
    }


def decision(checks):
    keep = [k for k, d in checks.items() if all(d.values())]
    pending = any(
        None in d.values() and False not in d.values() for d in checks.values()
    )
    return (
        "ambiguous"
        if len(keep) > 1
        else "review"
        if pending
        else "proposal"
        if keep
        else "unresolved"
    ), keep


def resolve(model, oid, d, n, release):
    from rm import day

    day(d)
    require(0 <= n <= len(model.log), "bad revision")
    obs = model.obj[oid]
    require(
        obs["kind"] == "obs"
        and isinstance(obs["selector"], dict)
        and obs["selector"].get("type") == "rm:role:1",
        "role selector required",
    )
    require(model.visible(oid, d, n), "observation inactive")
    fid = obs["selector"]["facet"]
    require(model.visible(fid, d, n), "source facet inactive")
    src = model.obj[fid]
    checks = {}
    for k, x in model.at(d, n).items():
        if x["kind"] != "facet" or x["record"] == src["record"]:
            continue
        rec = model.obj[x["record"]]
        if rec["release"] == release:
            checks[k] = conditions(obs["property"], src, x)
    state, keep = decision(checks)
    return dict(
        source=fid,
        state=state,
        eligible=sorted(keep),
        revision=n,
        day=d,
        release=release,
        candidates={
            k: dict(
                record=model.obj[k]["record"],
                part=model.obj[k]["part"],
                evidence=model.obj[k]["evidence"],
                missing=[p for p, ok in c.items() if ok is None],
                contradictions=[p for p, ok in c.items() if ok is False],
            )
            for k, c in checks.items()
        },
    )
