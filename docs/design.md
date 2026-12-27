# Relieve 01 • Which parts of a city should a game engine own?

This design review describes the initial flat pilot. See the [current integrated pilot](pilot.md) for walking, terrain, observation review and historical comparisons.

Decision record, 26 December 2026. Scope is Costanera–Tobalaba on static hosting. All measurements below use the checked-in extract. Comparisons with other engines are architectural. Only Relieve was benchmarked here.

## Start with a person who knows the place

A resident should be able to pick the tower from across the Mapocho, see what the map claims, test a height, send a link to the same way and challenge the evidence. A second person should be able to disagree without deleting the first observation. That last step requires a review process. Today the browser opens a draft issue and leaves submission to the contributor. Local scenarios stay out of the journal.

I looked directly at [Open Cambridge, snapshot 7a883ee](https://github.com/burhanazeem/open-cambridge/tree/7a883eecd97f33f18c4d09466025704ebe673202). Four design choices travel particularly well.

* [Berkshire Street](https://github.com/burhanazeem/open-cambridge/blob/7a883eecd97f33f18c4d09466025704ebe673202/BUILD.md) gives a developer one small JSON example beside the full tables. Relieve serves one compiled scene and keeps the source journal independently queryable. A way anchor is meaningful within this release. Long-lived public links will need a release identifier and selector history.
* [The local reader](https://github.com/burhanazeem/open-cambridge/blob/7a883eecd97f33f18c4d09466025704ebe673202/layers/records.py) checks index keys. We test each rendered source row against a dated journal record, including the coordinate transform and missing values. Parcel, structure and address deserve separate keys when municipal evidence arrives.
* [The evidence workflow](https://github.com/burhanazeem/open-cambridge/tree/7a883eecd97f33f18c4d09466025704ebe673202/evidence) keeps findings traceable through review. Our Spanish template asks for location, date, method, uncertainty and reuse terms. A street-side photograph may establish a door count while saying little about roof height. Review each claim independently.
* [The shadow study](https://github.com/burhanazeem/open-cambridge/tree/7a883eecd97f33f18c4d09466025704ebe673202/shadow) distinguishes experiments from plans. Relieve's afternoon lighting is artistic. A defensible shadow comparison needs a timed solar vector, ground elevations, roof geometry, error bounds and independent reference checks. Never give a municipality a screenshot as a solar calculation.

## Engine choices and their consequences

| Reference | Mechanism worth keeping | Santiago decision and failure condition |
| --- | --- | --- |
| [Three.js batching](https://threejs.org/manual/en/optimize-lots-of-objects.html) | Merge static geometry to reduce submission cost | One ground mesh and one building mesh. Each building triangle resolves to a source row. Rebuild buildings on edits for now. Once updates visibly stall, rebuild one dirty cell or update contiguous buffer ranges. |
| [Epic World Partition and HLOD](https://dev.epicgames.com/documentation/fortnite/streaming-and-hlods-in-unreal-editor-for-fortnite) | Stream around moving viewpoints and keep distant proxies | A street camera needs the next intersection behind the corner and the skyline beyond it. A map camera needs full regional coverage. Rank by visibility, projected error and predicted travel. Always retain a parent until all replacement children arrive. |
| [Guerrilla procedural placement](https://www.guerrilla-games.com/read/gpu-based-procedural-placement-in-horizon-zero-dawn) | Derive near-field detail as the player moves | Windows are already procedural. Future scenery should use deterministic seeds from feature ID, rule version and element index. Exclude crossings, door swings and clear footpaths. Surveyed objects supersede generated decorations. Keep decorations out of routing, shade and clearance queries. |
| [Insomniac lighting tools](https://www.gdcvault.com/play/1026315/-Marvel-s-Spider-Man) | Automate repetitive environment lighting work | Recompute shadows on changes and reuse while orbiting. Add probes only after measuring visual improvement near street level. Keep illumination independent from evidence colours. |
| [OGC 3D Tiles 1.1](https://docs.ogc.org/cs/22-025r4/22-025r4.pdf) | Bounding volumes, geometric error, hierarchical refinement, metadata | Prefer an export when multiple clients need scalable 3D. Preserve feature keys in a lookup across every LOD. A grouped city block must refine before an individual building can be selected. |
| [Cesium relative coordinates](https://cesium.com/downloads/cesiumjs/releases/b16/Documentation/czm_translateRelativeToEye.html) | Transform positions relative to the camera before low-precision rendering | Keep projected coordinates in the journal and subtract local origins before GPU conversion. Near 6.3 million metres binary32 spacing is 0.5 m. At 750 m it is about 0.061 mm. A 10 cm scene grid now dominates rounding error. Keep kerb measurements upstream. |
| [Losasso and Hoppe, SIGGRAPH 2004](https://hhoppe.com/proj/geomclipmap/) | Nested terrain grids that move with the viewer | Consider clipmaps for the cordillera or large continuous terrain. In this pilot a surface model with roofs would raise buildings twice. Require bare-earth provenance, vertical datum, bridge treatment and a surveyed slope check first. |
| [PMTiles](https://docs.protomaps.com/pmtiles/) | Bundle immutable tile snapshots and retrieve ranges | Good candidate for a 2D overview or cold releases after testing HTTP range support. Rewriting the archive per sidewalk edit is expensive. Serve hot cell replacements separately and compact periodically. |
| [OSM2World](https://osm2world.org/blog/2026/05/31/object-viewer-launch/) and [Simple 3D Buildings](https://wiki.openstreetmap.org/wiki/Simple_3D_Buildings) | Understand building parts, height offsets, materials and roofs | Compare complex malls against a second renderer. The next extractor needs relations, inner rings, min_height, min_level and roof tags. A parent with complete parts should generally cede its volume to them. |

The game idea I would prioritize is a short, repeatable route. Begin at an identifiable tower, cross a real bridge and follow a sidewalk to an entrance. At every turn ask what is known, disputed or missing. A walk mode needs connected surfaces and independent eye height. Orbiting a metre model alone cannot establish that a person using a wheelchair can make that journey.

## What the pilot actually costs

Run `python pipelines/measure.py`. Sizes are bytes. Gzip is computed per resource locally. This excludes HTTP headers, TLS, caching, parsing, textures, shadow passes and GPU memory. The browser requests eight application resources. Core archives, the screenshot and GeoJSON are outside the startup path.

| Resource | Raw | Gzip |
| --- | ---: | ---: |
| Scene | 289,080 | 99,956 |
| Three.js modules and controls | 758,751 | 187,396 |
| HTML, CSS and application modules | 20,702 | 8,188 |
| Total | 1,068,533 | 295,540 |

At the default view Chromium with SwiftShader reported **38,399 triangles in two main-pass draws** at 1280×810 and 390×810. Read the canvas data attributes to reproduce. This tells us about geometry and draw submission. It says little about fragment load, mobile thermals, battery use or latency. Test actual iOS Safari and low-end Android before choosing a sustained frame budget. The renderer draws on demand. Selecting a building currently rebuilds the whole building buffer.

### A small experiment in edit locality

Assign each of the 1,555 complete source ways to the cell containing its bounding-box midpoint. Encode each nonempty list independently as UTF-8 JSON with gzip. For one uniformly random way, estimate the expected current size of the affected compressed list by weighting each cell's bytes by its number of ways. The experiment models a height-only edit. It excludes manifests and secondary products.

| Cell side | Nonempty cells | Combined bytes | Median | Largest | Expected bytes touched |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1,500 m | 1 | 63,252 | 63,252 | 63,252 | 63,252 |
| 500 m | 9 | 62,942 | 6,744 | 9,149 | 7,135 |
| 250 m | 36 | 63,978 | 1,637 | 5,556 | 2,197 |
| 125 m | 133 | 69,844 | 477 | 2,699 | 767 |

**Keep one pilot download. Test 250 m rebuild units next.** The 250 m case reduces expected replacement bytes by about 29 times for 1.15% more aggregate building bytes. With 125 m cells even small request overhead can exceed the median payload. Bundle multiple cells for first visit. Let warm clients reuse unchanged cell hashes. These figures measure neither actual network traffic nor the sizes of binary meshes. Run the same test on peripheral housing, industrial estates and hillside streets before standardizing a grid.

### Migration experiment to run next

1. Pin the source release and compiler version. Emit a manifest mapping logical cells to content digests, coverage bounds, dependencies and a fallback parent. A building has a single owning cell. Index its full extent in every intersecting cell to prevent culling across seams.
2. Replay three edits in two orders. Change a height, move a footprint across a cell boundary and split a sidewalk. Invalidate old and new extents, neighboring topology and any dependent coarse models. Compare a fresh compile with the incremental result by stable feature ID. An unrelated cell must retain its digest.
3. Request content by digest and publish the manifest last. Delay and reorder responses, then kill the connection. A late old cell cannot replace a newer selection. Offline operation must identify its cached release.
4. Compare our scene with one glTF/3D Tiles export on the same camera path. A useful first approximation for projected error in pixels is world error times viewport height divided by twice the distance times the tangent of half the vertical field of view. Refine early for selected objects, use hysteresis, measure 95th-percentile frame time and log missing or changed picks.
5. A source split yields multiple candidates. Keep the original observation and route ambiguous replay through the existing [selector model](../core/TOPOLOGY.md). Never silently assign a tower measurement to a new podium because the meshes overlap.

## Uncertainty that a good rendering could hide

The source contains 176 ways with heights, 575 more with levels and 804 without either. Parts and envelopes overlap. These figures describe records, not a building census. The renderer uses 3.2 m per level, then a 7 m default. Both are uncalibrated. The tower exception keeps a single outer extrusion and skips 13 same-height parts in this release. The rest of the scene can still contain coincident geometry, especially at podiums. Ground is flat, roads are buffered lines with category widths, and bridge ordering is schematic. The façade shader does not encode actual floors.

For the next validation round, sample height-tagged, levels-only and unknown records separately. Record the datum, roof reference and measurement uncertainty. Hold out entire blocks to avoid leakage between parts. Publish median absolute error, signed bias and coverage by type. For the pedestrian route, count verified traversable connections and false connections separately. Allow an explicit unknown result. That makes fieldwork useful even if a plausible-looking model is wrong.
