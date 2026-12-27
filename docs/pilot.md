# Costanera pilot · 27 December 2026

[Walk from Suecia](https://n9199.github.io/OpenRM/?terrain=GEDTM30&walk=1) · [Same view in Bevy](https://n9199.github.io/OpenRM/experiments/bevy/?terrain=GEDTM30&walk=1) · [January 2024](https://n9199.github.io/OpenRM/?snapshot=2024) · [Data manifest](https://n9199.github.io/OpenRM/data/manifest.json)

## 1. Traverse the model

With WebGL 2, **Caminar** starts three metres before the south end of Avenida Suecia. Choose a different crossing in the top menu. Push the circle up to advance or down to reverse, drag elsewhere to look, and use **Inspeccionar** to query the centre dot. On a keyboard use WASD, the arrow keys, Shift to move faster and Escape to leave. **Salir** restores the orbit view. For a custom start, open a terrain, tap **Ficha**, tap a visible piece of ground and choose **Caminar desde aquí**. Building and bridge layers must be visible. Starting from the flat 2026 viewer loads GEDTM30. Both terrain models remain available under **Capas**.

Both renderers share [movement](../viewer/walk.js) and [collision queries](../viewer/ground.js). The controller consumes a separate navigation file, a 5 m height grid and source footprints. It never reads the triangle colors, display offsets or layer filters. Buildings are indexed in 15 m cells. The eye is 1.65 m above the floor. Speeds are 1.65 and 4 m/s. Each frame is capped at 80 ms with steps of at most 12 cm.

The joystick snaps near-axis input to straight travel. When a diagonal step is blocked, the controller tests shorter steps up to 60 degrees either side of the request, with the same support and collision checks. This approximates sliding along a rail. Head-on obstacles still require turning or reversing.

Footprints and parapets have 38 cm of clearance. Four support samples check the surrounding 34 cm. A step above 56 cm or a support difference above 65 cm blocks movement. River decks have explicit end and midpoint grades and a 2 m transition on each approach. The 18 m boundary warning includes a turn-back button. These are simulation choices. The rendered path markings do not imply legal access.

**Pasarela · ensayo** starts on a separate upper level for OSM way 159710318. The endpoint heights are a trial 5 m above ground. The evidence identifies a viaduct but does not establish its clearance, ramp geometry or connections. Street movement stays below. The two levels do not automatically connect. Stair stripes identify tagged steps. Indoor access, actual risers and arcade geometry remain unknown, so solid footprints still block them.

### Three.js building surfaces

[The plan compiler](../experiments/terrain/envelope.py) splits intersecting boundaries into cells and indexes each edge once. [The viewer](../viewer/shell.js) evaluates local edits at display time. For identical plans, priority is local trial, reviewed correction, tagged height, level estimate, then fallback. A tie uses the smaller way ID for repeatability. Across distinct overlapping polygons the highest roof wins each cell. The shared wall spans only the exposed height difference. This is a display policy. Records stay separate in the inspector. The flat fallback without generated files and experimental Bevy renderer still use original volumes.

The regression suite checks 1,054 lateral probes per terrain, each with and without sliding, and the five center lines in both directions. Run `python tests/draw_order.py` with Playwright Chromium and Pillow after building the scene to measure pixels sensitive to triangle order. The test reverses the triangle order within each building tile and restores it at six fixed cameras. This measures depth conflicts, not a frame rate or an iOS flicker rate.

[The traversal test](../tests/walk.mjs) checks five bridge centre lines in both directions on two terrains, edge blocking, outer bounds and a synthetic 10 cm wall. The three report matches and two inferred decks remain distinct. The local names Nueva Tobalaba and Nueva Tajamar come from OSM. The two Tajamar labels in the report remain unresolved. See [source credits and assumptions](../experiments/terrain/README.md).

## 2. Inspect evidence

**Ficha** arms the next map tap. The inspector casts a ray through the visible terrain and building triangles in Three.js. It tests the flat ground plane in flat mode. A building pick leads to the dated source way, original height or levels, displayed height policy, any local trial and the other snapshot by way ID. A ground pick shows coordinates, the kind of surface, model elevation when available and nearby candidate ways with their archived tags. The method uses distance to the displayed centre line or inclusion in the polygon. A merged mesh can have several candidates. No inferred match becomes an OSM fact.

The small viewfinder in walking mode targets the visible surface. Kimen grade readings from Table 3, longitudinal profiles from Figures 22, 29 and 35, model assumptions and OSM identifiers stay auditable separately. An elevation shown to a decimal place is a value in the rendering, with no claim of corresponding survey precision.

## 3. Review a height observation

Open a current building's **Ficha de evidencia** and expand **Proponer una observación**. Enter metres above local ground, any uncertainty, date, method, evidence and reuse rights. Download the JSON. A draft GitHub issue opens only on request and requires manual submission. A local scenario export is a different format and does not enter this process.

A reviewer checks the dated footprint and building part, units, reference surface, evidence independence, public disclosure, attribution and permission to redistribute the observation with the ODbL dataset. Review records and the source repository are public. Exclude private attachments, personal data and material with incompatible terms. Keep sensitive rejections outside this public log.

For a reviewed file, set the shell variables to the actual reviewer, civil date and rationale. Run from the repository root. The log is single-writer. Inspect the diff before committing it.

```sh
python3 pipelines/review.py decide accept observation.json \
  --reviewer "$REVIEWER" --recorded "$REVIEW_DATE" --reason "$RATIONALE"
python3 pipelines/review.py build /tmp/openrm-reviewed
python3 pipelines/review.py --prefix 0 build /tmp/openrm-original
python3 tests/review.py
```

Use **reject** to record a publishable rejection or **withdraw** with the same proposal to retract an acceptance. Preserve the earlier lines. The stable observation ID comes from the canonical proposal. Rejections remain review decisions. Acceptances generate observation and link transactions through the [identity kernel](../core/rm.py). Withdrawals issue cuts. The observation interval covers its civil day. Applying a reviewed value to the named display snapshot is a separate interpretation. The source journal and original height column stay intact.

Distinct active reviewed heights on one way produce a conflict. The display keeps its source policy and lists the evidence. A single distinct accepted value supplies a reviewed display height. Browser-local experiments take precedence in the ordinary view. The original comparison ignores both. Review decisions travel with the staged scene, and journal additions are in data/costanera/journal-delta.jsonl. Only current building heights use this workflow. No observation from the synthetic tests enters the public log.

## 4. Revisit a snapshot

Under **Capas → Mapa OSM**, choose 1 January 2024 or 25 December 2026. January uses a flat view so it cannot acquire 2026 bridge geometry accidentally. Building selections compare raw fields by OSM way ID. A disappeared ID can reflect remapping, clipping or a change of tagging. Changed vertex order alone can change a ring comparison.

| Pilot evidence | 2024 | 2026 |
| --- | ---: | ---: |
| Building and part records | 1,387 | 1,555 |
| Explicit heights | 175 | 176 |
| Only a level count | 491 | 575 |
| Neither | 721 | 804 |

The snapshots share 1,360 building way IDs. Of these, 73 differ in the parsed height or level fields. The counts describe the extracts. They cannot measure construction activity.

**Capas → Historial peatonal** groups the 107 distinct 2024 node and role pairs by result. **Ver** centres the camera on the proposed position for 2026 when present, otherwise on the old position. Of these observations, 39 have one proposed correspondence, 61 lack a usable bracket on the selected source way, six are unresolved and one is ambiguous. The search uses the first archived occurrence of each node and role, with its immediate predecessor and successor where available. The [topological selector](../core/topology.py) checks the pinned source sequence before searching the 2026 graph. A proposal is never written back as continuity.

## Build and release decisions

A [renderer workflow](../.github/workflows/renderer.yml) compiles or restores the locked Rust module and exercises the WebGL and fallback paths. A separate job uploads only the bindings, WASM and checksums to a commit-specific prerelease. It leaves the live site unchanged. To promote a tested pair, update [renderer.lock](../experiments/bevy/renderer.lock) with the tag and two verified SHA-256 lines. To roll back the binary, restore the previous lock. Never substitute the latest release implicitly.

[Pages](../.github/workflows/pages.yml) downloads the selected release and checks both hashes before staging. The published module URL contains the renderer tag. Data updates leave that URL unchanged. No Rust installation or Cargo cache is required by Pages. GitHub Pages still receives a complete site per deployment. A missing release or failed compatibility check stops promotion before deployment.

[Geographic packaging](../pipelines/package_data.py) has no dependency on Rust or browser code. It produces a scene-v1 manifest, per-file SHA-256 values and a digest of the ordered file map. The data build caches the historical projection and triangle surfaces by their inputs. It always replays the review log and verifies walking. Two local assemblies from the same inputs yielded identical files. This measures repeatability of packaging, not cross-platform equality of GIS compilation.

### Walking camera and browser cache

The layer panel restores the saved orbit before starting a requested walk. Salir returns to that orbit. The Pages staging step stamps relative viewer imports with one build fingerprint. Terrain downloads use the independent data digest. Failed walking data loads offer Reintentar. The staged mobile test compares actual frames on entry, exit, reload with a saved orbit, and retry after a missing navigation file.

### Reproduce locally

The following commands use the archived 2024 subset and the 2026 journal. Run them from the repository root. Choose a fresh destination for each package.

```sh
uv run --with shapely==2.2.0 --with pyproj==3.8.0 python pipelines/history.py
python3 pipelines/tags.py > data/costanera/tags.json
uv run --with shapely==2.2.0 --with numpy==2.5.5 --with rasterio==1.5.2 --with pyproj==3.8.0 python experiments/terrain/build.py experiments/terrain/evidence
uv run --with numpy==2.5.5 python experiments/terrain/check.py
uv run --with shapely==2.2.0 python experiments/terrain/envelope.py
node tests/walk.mjs
python3 pipelines/package_data.py _products
uv run --with playwright==1.62.0 python -m playwright install chromium
uv run --with playwright==1.62.0 python tests/pilot.py
```

For both-engine testing, also [build or download the renderer](../experiments/bevy/README.md) and run `uv run --with playwright==1.62.0 python tests/layers.py`. The browser tests use Chromium with software WebGL. They cannot establish iPhone performance.

The compressed historical subset is derived from © OpenStreetMap contributors via Geofabrik under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). To regenerate it, verify 240101.osm.pbf against [the source digest](../core/walk.sha256). Run [extract.py](../pipelines/extract.py) in a scratch directory containing [places.csv](../pipelines/places.csv), with osmium and pyproj installed. Pass the resulting ways.ndjson to `pipelines/history.py --archive-from /path/to/ways.ndjson`. The historical compiler checks the uncompressed subset and both sidewalk snapshots before projecting them. Preserve the [terrain notices](../experiments/terrain/README.md) with any redistribution.

### Normal camera and edge rendering

Q and E translate both eye and target along world Y. All three movement axes share one speed limit. Walking still follows the navigation surface.

The Three.js viewer groups terrain and building triangles separately in 187.5 m cells at load time. Each triangle belongs to its centroid cell. Bounds include all three vertices so long triangles remain visible across cell boundaries. Tiles share vertex buffers and preserve face-to-building lookup. This changes rendering only. Downloads and collision geometry are unchanged.

Run `python tests/edge_profile.py` after building the pilot to sample 2 m steps near each edge and a return track looking west from the east edge. Chromium uses SwiftShader at 800 × 500 with GEDTM30. Each sample forces completion with a pixel readback. The script discards two warmup frames and reports twelve timings in milliseconds plus one representative triangle and draw count. Treat timings as comparative measurements on the same machine. Inward views can still draw most of the city with many more draw calls. See V06.
