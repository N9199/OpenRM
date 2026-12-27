import json, csv, re, shapely as S
import os
from datetime import date, timedelta

release = os.environ.get("OPENRM_RELEASE", "2026-12-25")
end = (date.fromisoformat(release)+timedelta(days=1)).isoformat()
from decimal import Decimal
from pyproj import Transformer
from shapely.geometry import mapping
from shapely.geometry.polygon import orient
from shapely.ops import transform
from collections import Counter

T = Transformer.from_crs(32719, 4326, always_xy=True)
centres = list(csv.DictReader(open("scores.csv")))


def bounds(r):
    x, y, h = int(r["x"]), int(r["y"]), int(r["side_m"]) / 2
    return S.box(x - h, y - h, x + h, y + h)


def fc(features, path):
    json.dump(
        dict(type="FeatureCollection", features=features),
        open(path, "w"),
        ensure_ascii=False,
        separators=(",", ":"),
    )


def feature(g, t):
    return dict(
        type="Feature",
        geometry=mapping(transform(T.transform, orient(g))),
        properties=t,
    )


fc(
    [
        feature(bounds(r), {k: r[k] for k in ["name", "id", "side_m", "x", "y"]})
        for r in centres
    ],
    "sites.geojson",
)
co = [r for r in centres if r["id"] == "CO"]
fc(
    [
        feature(
            bounds(r),
            {
                "id": "core" if r["side_m"] == "1000" else "context",
                "side_m": int(r["side_m"]),
            },
        )
        for r in co
    ],
    "costanera.geojson",
)
aoi = bounds(co[0])
core = bounds(co[1])
add = []
fs = []
ct = Counter()
for line in open("ways.ndjson"):
    w, t, c = json.loads(line)
    if (
        not (
            t.get("building") not in (None, "no", "construction", "proposed")
            or t.get("building:part") not in (None, "no")
        )
        or len(c) < 4
        or c[0] != c[-1]
    ):
        continue
    g = S.Polygon(c)
    if not g.is_valid or g.area < 1 or not aoi.covers(g.centroid):
        continue
    where = "core" if core.covers(g.centroid) else "context"
    e = f"osm:way:{w}"
    r = f"{e}@{release}"
    part = t.get("building:part") not in (None, "no")
    if t.get("building") not in (None, "no", "construction", "proposed"):
        ct[where] += 1
    if part:
        ct["parts"] += 1
    fs.append(feature(g, dict(t, osm_way=w, zone=where)))
    add.append(dict(id=e, kind="entity", type="OSM way"))
    add.append(
        dict(
            id=r,
            kind="record",
            key="way/" + str(w),
            release=release,
            rights="ODbL-1.0",
            source="OSM via Geofabrik",
            crs="EPSG:32719",
            shape=mapping(g),
        )
    )
    for k, prop, scale, unit in [
        ("height", "reported_height", 1000, "mm"),
        ("building:levels", "reported_levels", 1, "count"),
    ]:
        val = t.get(k, "").strip().replace(",", ".")
        if k == "height":
            val = val.lower().removesuffix("m").strip()
        if not re.fullmatch("[0-9]+(?:[.][0-9]+)?", val) or Decimal(val) <= 0:
            continue
        v = Decimal(val) * scale
        if v != int(v):
            continue
        obs = r + "/" + k
        ct[prop] += 1
        period = dict(start=release, end=end)
        add.append(
            dict(
                id=obs,
                kind="obs",
                record=r,
                selector="tag " + k,
                scope="way",
                property=prop,
                value=int(v),
                unit=unit,
                root=e,
                **period,
            )
        )
        add.append(dict(id=obs + "/link", kind="link", obs=obs, entity=e, **period))
fc(fs, "buildings.geojson")
with open("costanera.jsonl", "w") as f:
    print(
        json.dumps(
            dict(
                id="costanera-"+release.replace("-", "")[2:],
                v=3,
                agent="seed.py",
                recorded="2026-12-26" if release=="2026-12-25" else "2026-12-27",
                why="Preserve source tags on extract day",
                add=add,
                cut=[],
            ),
            separators=(",", ":"),
            sort_keys=True,
            ensure_ascii=False,
        ),
        file=f,
    )
print(ct, len(fs), len(add))
