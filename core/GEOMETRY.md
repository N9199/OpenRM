# Open RM · Identity kernel 0.2

Read SELECTORS.md for the research, experiments and limitations. MODEL.md and HISTORY.md describe the original 0.1 design and history examples. Version 0.2 adds path selectors, projected line records and separate logic rules for deciding among candidate intervals. Legacy v1 data still loads.

## Try the reversal

From this directory, run with Python 3.11+ and SQLite. Tested on Python 3.12. No dependencies for this example or the geographic benchmarks.

    python rm.py walk.db load sidewalk.jsonl
    python rm.py walk.db locate curb new
    python rm.py walk.db locate curb new --method endpoints --radius 1
    python rm.py walk.db show curb
    python rm.py walk.db view 2024-01-01

The old and new snapshots are genuine geometries of OSM way 585754458. The curb measurement and intent are fictional. Expect a proposal on new from 101.683 m down to 81.683 m. Side +1 becomes −1. The observation remains unassigned in the historical view. No write occurs on locate. A location proposal alone cannot establish an entity link, reactivate evidence or verify a physical change.

Supply one or more candidate record IDs after the observation ID. Locate compares archived records provided by the caller at their pinned versions. It does not discover the relevant region, filter by date or choose the target set for you. For polygons it considers the exterior as a target. Use geographic.path_of(record, ring) for explicit ring selection in Python. Records must be in EPSG:32719. Legacy OSM history examples are in longitude and latitude and require separate projection before spatial use.

## Add an observation

Use a v2 transaction with fresh IDs, a record ID and a selector modelled on sidewalk.jsonl. A record contains a LineString or Polygon in its shape field. This local geometry representation carries its CRS separately. Select an ordered subinterval in integer millimetres from the start of the line or ring. Ring is null for lines, zero for polygon exteriors and a positive index for an interior. The side sign is relative to digitization. Intent is follow, fixed or measure. Fixed returns the original path. Measure requests external calibration. Follow searches supplied target geometry. Use transfer(s,t,controls) with caller-provided monotone station pairs, or join(parts) for explicitly ordered connected paths. Both functions use metres.

The old text-only selectors lack geometric bounds and stay inspectable as text. No automatic migration can infer the precise interval. New data can use v2 in the same journal after v1. Old software will reject new v2 transactions. Export with the 0.2 reader to preserve both.

## Reproduce the results offline

    python -m unittest -v
    python bounded.py
    python bench.py
    python holdout.py
    python negative.py
    python bend.py

The benchmark scripts overwrite only their generated CSVs. The two .walk files contain way IDs mapped to node ID sequences and projected XY coordinates. walk_results.csv summarizes each transfer by source way, zero-based edge, method, outcome and maximum along-path endpoint error where defined. holdout.csv reports the hidden station test. bends.csv covers bends and negative.txt contains the missing-node stress counts. summary.txt, bends.txt and holdout.txt preserve reference output. Groups across experiments overlap. Keep results separate.

## Execute the formal models

These optional checks need uv and package downloads on first use.

    uv run --with clingo==5.8.3 logic.py
    uv run --with clingo==5.8.3 --with tree-sitter==0.27.0 --with tree-sitter-aspcore2==1.0.2 check_rules.py
    uv run --with clingo==5.8.3 python -m clingo examples/selection.asp
    uv run --with clingo==5.8.3 python -m clingo examples/attribution.asp

The .asp examples are self-contained, directive-free inputs. Expect contested in the first answer because the gap equals the threshold. In the second, field and copy should be ambiguous at revision 4. ASP-Core-2 is the intended input language for the rule files. Parsing and one solver's behavior are tested. Clingo output preferences live in display.lp. The grounded numeric geometry search is external to the selection rules. These examples are not general interchange standards for geographic data.

## Regenerate the paths from upstream

Optional only. Obtain the 240101 and 261225 Chile extracts from https://download.geofabrik.de/south-america/chile.html if still available. Store them as 240101.osm.pbf and 261225.osm.pbf, respectively. Check the hashes in walk.sha256 before replacing the prepared paths. To leave the originals intact, run in a separate directory and provide the paths directory to extract_walk.py.

    uv run --with osmium==4.4.0 --with pyproj==3.8.0 python extract_walk.py /path/to/extracts

## Terms

Sidewalk geometries, excerpts and derivative databases are based on [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright) via Geofabrik under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). The building fixtures also use Google Open Buildings under its ODbL option, as specified in HISTORY.md. No public software license has yet been selected. Use trusted local input. This single-writer research prototype does not provide access control, geometry repair, surveying guarantees or a production synchronization protocol.
