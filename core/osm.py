"""Adapt four extracts from RM-identity-lab. Conversion alone needs DuckDB and Shapely."""

import json
import sys
from datetime import date, timedelta
from pathlib import Path

from rm import encode


def convert(folder, ids):
    import duckdb
    import shapely

    seen = set()
    for stamp in ("240101", "250101", "260101", "261225"):
        d = date.fromisoformat("20" + stamp)
        period = {"start": str(d), "end": str(d + timedelta(days=1))}
        add = []
        for w, v, tags, g in duckdb.execute(
            "SELECT id,version,tags,geom FROM read_parquet(?) WHERE id IN (SELECT unnest(?)) ORDER BY id",
            [str(folder / (stamp + ".parquet")), ids],
        ).fetchall():
            levels = json.loads(tags).get("building:levels", "")
            if not levels.isdecimal():
                continue
            entity = f"osm:way:{w}"
            if w not in seen:
                add.append({"kind": "entity", "type": "OSM way", "id": entity})
                seen.add(w)
            r = f"{entity}@{d}"
            add.append(
                {
                    "kind": "record",
                    "id": r,
                    "source": "OpenStreetMap via Geofabrik",
                    "key": f"way/{w}/v{v}",
                    "release": str(d),
                    "rights": "ODbL-1.0",
                    "shape": json.loads(shapely.to_geojson(shapely.from_wkb(g))),
                    "crs": "OGC:CRS84",
                }
            )
            add.append(
                dict(
                    kind="obs",
                    id=r + "/levels",
                    record=r,
                    selector="tag building:levels",
                    property="reported_levels",
                    unit="count",
                    scope="way",
                    value=int(levels),
                    root=entity,
                    **period,
                )
            )
            add.append(
                dict(
                    kind="link",
                    id=r + "/subject",
                    entity=entity,
                    obs=r + "/levels",
                    **period,
                )
            )
        if add:
            yield {
                "id": "osm-import-" + stamp,
                "v": 1,
                "recorded": "2026-12-26",
                "why": "Report the tag on the extract date only",
                "agent": "osm.py",
                "add": add,
                "cut": [],
            }


if __name__ == "__main__":
    for t in convert(
        Path(sys.argv[1]), list(map(int, sys.argv[2:])) or [40223284, 41546811]
    ):
        print(encode(t))
