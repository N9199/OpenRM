# Open RM · Identity kernel 0.3

Start with TOPOLOGY.md for the investigation. This release adds explicit network and semantic selectors to the same journal and retains readers for 0.1 and 0.2. Run the commands from this folder using Python 3.11+ with SQLite. Tested with Python 3.12. Examples and geographic benchmarks run offline. Use a new database name for each example.

## Two historical selections

    python rm.py network.db load network.jsonl
    python rm.py network.db revisit crossing
    python rm.py network.db revisit replacement
    python rm.py network.db show crossing

The first selection follows a mapped crossing after the node sequence changed. The second finds another plausible crossing with a different ID and returns review. Both selections are anchored to a specific old way and its node order. Revisit verifies the original against the supplied January 2024 snapshot and searches the December 2026 snapshot. Its result is a display hypothesis about an archived tag. It never extends the observation interval. Paths contain the ordered node sequence and edges represented by way ID, zero-based segment index and direction relative to stored order.

Try lower-level graph queries with the bundled snapshots.

    python selectors_cli.py between 5635157818 4428237522 --role crossing_point
    python selectors_cli.py between 10261038928 10261038933
    python selectors_cli.py match 2726241652 --mode hybrid
    python selectors_cli.py match 2910186907 --mode cautious

Match deliberately hides the central identifier from scoring. The optional modes include nearest, structure, role, hybrid, guard, anchors, two and cautious. Between selects a unique interior vertex or a unique named role on a unique simple path within a bounded horizon. Edges represent sidewalk adjacency only. They do not imply passage rights or accessibility. The raw APIs reveal failure cases. Prefer revisit for the included same-source examples because it also checks whether the proposed node is the original.

## A road-side observation through four map representations

    python rm.py roles.db load roles.jsonl
    python rm.py roles.db resolve width 2024-06-01 lines --revision 2
    python rm.py roles.db resolve width 2024-06-01 areas --revision 2
    python rm.py roles.db resolve width 2024-06-01 faces --revision 2
    python rm.py roles.db resolve width 2024-06-01 areas --revision 3
    python rm.py roles.db resolve width 2024-06-01 areas --revision 4
    python rm.py roles.db resolve width 2024-07-01 areas --revision 4
    python rm.py roles.db resolve width 2024-06-01 areas --revision 5

Expect proposal, proposal, proposal, ambiguous, proposal, ambiguous, review. Inspect role_demo.py for the synthetic assertions. The face locator is illustrative external metadata over a polygon proxy. No mesh or surveyed width is supplied. All candidate facets in the named release are compared. IDs for corridor, landmarks and support are declared in a common project namespace. Resolution never inserts entity links.

## Reproduce the results

    python -m unittest -v
    python bounded.py
    python context_bench.py
    python audit_context.py
    python extended.py

context_bench.py regenerates vertices.csv and paths.csv. audit_context.py reads those two CSVs. extended.py regenerates extended.csv. In vertex.txt and audit.txt the five outcome columns after the method are hit, different, ambiguous, unresolved and review. extended.txt summarizes paired outcomes. The two .walk files contain OSM ways, the two .context files hold per-vertex context. OSM IDs here are local to the OSM namespace. Use snapshots.sha256 to verify the bundled input files.

The optional executables below need uv and first-time package downloads. verify_roles.py also regenerates examples/roles.asp. It checks the decision layer, with the comparison predicates supplied as facts. The Python numeric search and source normalization remain outside ASP.

    uv run --with clingo==5.8.3 logic.py
    uv run --with clingo==5.8.3 --with tree-sitter==0.27.0 --with tree-sitter-aspcore2==1.0.2 check_rules.py
    uv run --with clingo==5.8.3 --with tree-sitter==0.27.0 --with tree-sitter-aspcore2==1.0.2 verify_roles.py
    uv run --with clingo==5.8.3 python -m clingo examples/roles.asp

To rebuild the context from the full Chile extracts, first obtain and verify the two dated archives as explained in GEOMETRY.md. Keep the .walk files available. Use a copy of this directory for rebuilding. Run

    uv run --with osmium==4.4.0 --with pyproj==3.8.0 python extract_context.py /path/to/extracts

GEOMETRY.md and SELECTORS.md cover the 0.2 examples. HISTORY.md and MODEL.md cover 0.1. The historical documents describe those releases, including their limitations. Check the current code and tests for later behavior. The journal is an internal format. Earlier readers will reject v3.

## Data and terms

Geometries, tags and derived tables are based on [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright) via [Geofabrik](https://download.geofabrik.de/south-america/chile.html), distributed under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Older building examples also contain Google Open Buildings under its ODbL option. No software license was chosen on your behalf. This single-writer research prototype assumes trusted input.
