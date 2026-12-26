# Open RM · Identity kernel 0.1

A small working model for a difficult question. When someone revises which building a measurement describes, can we still reproduce what the map used to say and why? Start with the example, then read MODEL.md and the executable rules in semantics.lp.

## Run locally

Use Python 3.11 or later with SQLite. Tested with Python 3.12. The core, bundled data and standard tests work offline. In the extracted directory run

    python rm.py city.db load demo.jsonl
    python rm.py city.db view 2026-12-26 --revision 3
    python rm.py city.db view 2026-12-26 --revision 4
    python rm.py city.db view 2026-12-26 --revision 5
    python rm.py city.db view 2027-01-02 --known 2027-01-06
    python rm.py city.db show original
    python rm.py city.db show r0

The first date is the day we are asking about. Revision is the number of accepted commits. The optional known date includes all commits recorded through that day. Omitting both uses the latest revision. The following rows describe the field reading on December 26.

| Revision | Interpretation |
|---|---|
| 1 | One actual OSM footprint and two Google polygons grouped for comparison. No measured height yet. |
| 2 | A field report of 8400 mm linked to A. |
| 3 | A copy with the same root, an independent report of 9000 mm and a separate 10600 mm roof peak. The two eave values conflict. |
| 4 | B also proposed for the field report and copy. Both are withheld as ambiguous. |
| 5 | Earlier attachment to A withdrawn through December 31. The 8400 mm reading now resolves to B on December 26. On January 2 both targets remain possible. |
| 6 | A hypothetical split on January 3 creates a lineage assertion. No readings are automatically transferred. |

All measurements, group interpretation, event, actors and commit dates in this scenario are invented. The footprints are real. The measurement period is deliberately longer than a day to exercise partial corrections. No claim about these actual buildings follows from the example.

## Try the real extract history

Use a fresh database. This separate example treats an OSM way itself as the subject. It makes no claim about the enduring identity of a physical building.

    python rm.py tags.db load osm.jsonl
    python rm.py tags.db view 2024-01-01
    python rm.py tags.db view 2025-07-01
    python rm.py tags.db view 2026-12-25

| OSM way | 2024-01-01 | 2025-01-01 | 2026-01-01 | 2026-12-25 |
|---|---:|---:|---:|---:|
| [40223284](https://www.openstreetmap.org/way/40223284/history) | 5 | 5 | 13 | 13 |
| [41546811](https://www.openstreetmap.org/way/41546811/history) | 5 | 4 | 4 | 4 |

These are building:levels tag values. The first and last polygon coordinates are identical per way. July 2025 returns no readings because each source statement covers only its extract date. The four imports share a study recording date and have separate revisions.

To regenerate osm.jsonl from the previous RM-identity-lab bundle, use the directory containing 240101.parquet and its three counterparts. Extra numeric arguments select ways. Only closed polygon rows with decimal digit levels are imported. Each run produces one batch per nonempty release. Use separate databases or change the batch IDs for different selections.

    uv run --with duckdb==2.0.1 --with shapely==2.2.0 python osm.py ../local > regenerated.jsonl

## Verify and migrate

    python -m unittest -v
    python bounded.py
    uv run --with clingo==5.8.3 logic.py
    python rm.py city.db export > history.jsonl
    python rm.py restored.db load history.jsonl
    python rm.py restored.db export > again.jsonl
    cmp history.jsonl again.jsonl

The clingo check is optional. It requires a package download on first use. The exported journal is the interchange contract. SQLite tables are disposable projections plus the journal. Export preserves ordered commits and all original model fields, including rejected attachments. It reserializes JSON and does not preserve arbitrary input whitespace or raw upstream files. Keep upstream archives separately where permitted.

## Add a contribution

Start with city.db from the demo. Save this single line as field.jsonl, then run the two commands below.

    {"v":1,"id":"survey-7","recorded":"2027-01-07","agent":"local","why":"Independent reading on the same wall","add":[{"kind":"obs","id":"o7","record":"r0","selector":"east facade on r0","property":"east_eaves_above_ground","scope":"east-wall-1","unit":"mm","root":"survey7","value":8500,"start":"2026-12-26","end":"2026-12-27"},{"kind":"link","id":"l7","obs":"o7","entity":"B","start":"2026-12-26","end":"2026-12-27"}],"cut":[]}

    python rm.py city.db load field.jsonl
    python rm.py city.db view 2026-12-26

B now has two competing values. Reloading the identical transaction has no effect. Use new IDs for new assertions. References must resolve within the commit or its prefix. A multi-line load commits one line at a time. Treat files as trusted input.

## Data and software

The geometry excerpts and OSM tags in footprints.json, demo.jsonl and osm.jsonl derive from [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright) via [Geofabrik](https://download.geofabrik.de/south-america/chile.html) and, for the footprint comparison, [Google Open Buildings v3](https://sites.research.google/open-buildings/) under its ODbL option. These database excerpts are provided under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Demo polygons are projected to EPSG:32719. OSM history polygons are longitude, latitude in CRS84. Google keys here are sample labels, with local IDs for uniqueness. The software is a draft for the project. No public license has been selected for the original code.
