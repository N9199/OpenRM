# Field evidence and vertical structure · 27 December 2026

**Decision.** Preserve the station graph, physical objects, observation locations and derived surfaces separately. Start with manual evidence and reversible matches. Use the same reviewed profile for collision and rendering. Revisit when we have independent measurements of level transitions.

## Field test · version 2

In [Centro](https://n9199.github.io/OpenRM/?area=centro&walk=1180651093) or Costanera, choose **Inspeccionar** in walk mode or **Ficha** in free camera. Open **Registrar evidencia de terreno** on a building, point symbol or surface.

1. Give the source and optional observer alias. Leave the date blank if unknown. Uncheck the map selection when documenting a different place. The selection is scene context only.
2. For a field note, skip the file picker. For a photo, select it before adding any object. Choose the viewpoint. A window or rooftop view does not establish camera height, range or scale.
3. Tap opposite corners for an optional box, name the object and press **Añadir objeto**. Add properties with **+ Dato**. Create other objects before relating them. Use **Valor desconocido** and explain any obscuration. Distinguish an overlay label from text actually painted on a sign.
4. Download the JSON for review. Drafts save locally without cross-device sync. Keep originals separately. The export excludes image bytes, filenames and raw EXIF. JPEG DateTimeOriginal can suggest a local calendar day. Only pressing the date button copies it to the editable observation date. The photo panel uses GPS locally. Camera identifiers are ignored. The browser handles display orientation. IndexedDB drafts on this origin retain the original including all metadata until deleted or evicted. Coordinates, text and hashes can still be sensitive.

```sh
python pipelines/field.py /tmp/openrm.sqlite /path/to/openrm-*.json
python tests/field.py
```

Use a persistent private path for actual fieldwork. A failed batch rolls back. Nothing in this inbox changes the public scene or confers permission to reuse a source.

### Data contract and decisions

One `openrm:field:2` submission records one asset, one activity and any number of local objects and observations. Only the combination of submission ID and local ID identifies an assertion. A photo is deduplicated by SHA-256 over the original bytes. Two people reporting the same thing get independent submission IDs but share the photo root. Replaying an export is harmless. Changing a payload in place under the same ID is rejected. Exporting edits creates a new submission. A field note has its own root. Legacy v1 payloads retain their old content keys and stay readable in notes.

| Component | Meaning |
|---|---|
| Context | Optional snapshot and OSM target or EPSG 32719 ray hit. A point is a hit on the model. Object identity and camera position remain unresolved. |
| Asset | Field note or photo with oriented width and height and a street, window, rooftop, satellite, aerial or unknown viewpoint. Private rights and dates stay on each submission. |
| Activity | Manual, measurement or visual review and an agent label. Independent of capture date and SQLite import time. |
| Selector | Whole source or normalized [left, top, right, bottom] in the oriented image from the upper left. Overlapping boxes and references to multiple boxes are permitted. |
| Subject | A local label with one or more selectors. No global entity ID is required. |
| Observation | A property from the [registry](../pipelines/field.py), a typed value, selector references, basis and uncertainty text. Counts are integers, dimensions are positive integer mm, ranges are inclusive, bearings are degrees clockwise from north. Unknown is JSON null. A relation references another local subject. |

The SQLite notes table preserves the complete payload. Assets and observations are queryable projections for v2. To count independent image roots for visible evidence, group by property and count distinct roots after filtering by basis. Distinct files can still be crops of a shared source. No automatic voting or promotion to the identity journal occurs. Example query for all claims about a selected subject:

```sql
SELECT id,property,value_json,basis,root FROM observations
WHERE submission = :submission AND subject = :subject;
```

### Reopening and reviewing

Open the draft menu under **Registrar evidencia de terreno** and choose **Abrir**. IndexedDB retains the draft and selected photo in this browser on this origin, including unfinished boxes and relationships. The original map context stays with the draft. **Nuevo** starts a separate note. **Eliminar** deletes the selected draft and its image copy. Browser storage can be cleared or evicted. Other pages on the same origin can access it. Keep sensitive originals off shared devices. Use the JSON export and a separate original as a backup.

Under **Revisar evidencia local**, open the frozen v2 JSON once. Reopen it from the review list later. Choose either a local subject to resolve its identity or an individual observation to judge its contents. Enter a reviewer alias and a reason. An inspected way or node can be selected directly. A surface provides nearby candidates. Use the manual OSM ID field for other objects in the current snapshot. Candidates remain provisional until checked. A decision about a subject does not accept its properties. Download **Exportar historial** for each submission. Deleting a review is independent of deleting its draft.

```sh
python pipelines/field.py private.sqlite notes/*.json
python pipelines/field_review.py private.sqlite reviews/*.json > private-projection.json
```

Keep files outside the checkout. The importer checks membership against the pinned Centro node and way archive or the Costanera scene and available transit nodes. It records the OSM version where available. A valid identifier establishes existence only. Replay histories chronologically. Reimporting identical events is harmless. Reusing an event ID with changed content fails the transaction. The last event per reviewer and item supersedes earlier decisions in replay order, while the full journal remains queryable. Distinct reviewer aliases can disagree. Conflicts, proposals, deferrals, null values and unresolved endpoints stay out of the projection. Withdrawal removes the reviewer's active position. Inspect the basis, rights and date on each projected record. A decision may accept a label as text on an overlay without establishing a physical feature. No projection automatically edits the public map. Reviewer aliases are local assertions without authentication.

## What failed and why

| Case | Weak assumption | Decision and next check |
|---|---|---|
| Metro | A node labelled subway entrance captures every lift | Preserve node and way versions, station membership, access and level tags. A direct relation supports station affiliation. Indoor status, operating status, shaft identity and street opening each need separate evidence. |
| Lira | A roof below the terrain at OSM nodes remains buried between them | Bound every roof panel by the minimum over its full width on the clipped terrain triangles. Limit longitudinal slope by lowering points only. Test a second sampling grid across the tunnel and walk all three passages. The 30 cm cover margin and 10% internal slope limit are modelling assumptions. External ramps can be steeper. |
| Scene identity | A ray hit or nearby road names a real object | Record a location unless the hit resolves a source object. Preserve candidates separately. Add primitive-to-profile IDs for portals, road decks and stairs. |
| Historical review | Both compilers have equivalent review support | The Costanera height workflow uses the journal. Centro compiles filtered dated observations directly. A common inbox now precedes review. The next adapter should produce independently reviewable claims with source hashes, review reasons and validity intervals in the existing kernel. |
| Scale | A level label, number of risers or DEM value fixes a structure's height | Retain observed counts, connectivity and geometry independently. Require a scale reference and vertical datum for a measured height. |

## Lift evidence

[OSM lift extract](../data/centro/lifts.json) covers both pilots. © OpenStreetMap contributors, ODbL 1.0. Recreate using the pinned 25 December Geofabrik Chile PBF with `uv run --with osmium==4.4.0 --with pyproj==3.8.0 python pipelines/lifts.py "$PBF"`. The extract contains 11 nodes and two indoor room polygons. Six nodes have direct station membership. Three of those have no subway entrance tag. A single node can belong to two lines. The marker count is per node. The two Costanera pilot nodes without station membership remain unassigned. The hill lift labelled closed in OSM is distinct from Santa Lucía Metro.

[DTPM archive](https://www.dtpm.cl/descargas/gtfs/GTFS_20261226.zip) · V173.20261226 · SHA-256 `2f048eb316028264232afb4f7caef5b9585907b472ebd9181736d03726b7ecae`. Run `python pipelines/station_paths.py GTFS_20261226.zip > station-audit.json`. This comparison is external to the published geometry. Retain the feed's identifier and terms for any future import.

The [GTFS pathways](https://gtfs.org/getting-started/features/pathways/) audit follows parent IDs and directed walkways (mode 1), reversing only bidirectional edges. Each of 126 station parents has an elevator connection (mode 5). There are 509 such edges and zero positioned endpoints. An edge can represent part of one shaft. For 110 stations an entrance reaches an elevator endpoint using only walkway links. The other 16 warrant checking gates and intermediate levels. This test does not evaluate accessible routes or outages.

| Station | OSM Metro lift nodes | GTFS lift edges | Entrances reaching a lift endpoint via walkways |
|---|---:|---:|---|
| Universidad Católica | 1 | 3 | B |
| Santa Lucía | 0 | 3 | A |
| Bellas Artes | 1 | 3 | A |
| Baquedano | 1 | 6 | A |
| Patronato | 1 | 3 | A |
| Parque Bustamante | 1 | 3 | B |
| Tobalaba | 1 | 7 | B, C |
| Los Leones | 0 | 11 | C, E |
| Pedro de Valdivia | 0 | 3 | ASC03 |

At UC B the feed provides an 8 m walkway to ASC03 and a separate 18-step downward edge. Do not apply that count to the whole OSM stair without matching landings. At Los Leones, D and E share feed coordinates but differ in connectivity. At Pedro de Valdivia a separately positioned entrance describes an elevator. These cases make useful field checks before attempting nearest-neighbour matching.

## Photo research

1. Collect permission-cleared views of UC B, Santa Lucía A and Los Leones D/E. Include a wide view and overlapping oblique views. Record the visible entrance letter, sign, rail, landing, step count and occlusions. Keep unknowns explicit.
2. Compare unaided manual entry with proposals for sign transcription, object boxes and visible-step counts. Freeze a separate station for evaluation. Track agreement, review time, false station assignments, missed lifts and count errors. Keep the original region, extractor version and proposal for every result.
3. Test multi-view localisation only after identifying stable control points. [Mapillary](https://help.mapillary.com/hc/en-us/articles/115002332165-Map-features) illustrates why repeated detections matter. The [COLMAP workflow](https://colmap.github.io/tutorial.html) is a candidate for camera and geometry recovery. Check metre errors against withheld controls. A single uncalibrated photo cannot establish absolute depth on its own.
4. Before public use, resolve reuse terms and redact personal details. Keep recognisable people and licence plates out of the evaluation set. Nothing in the current field tool performs recognition or uploads photos.

## Additional source leads

The [Providencia municipal map](https://dac.providencia.cl/Mapa/?Key=gxSvW4ZIwOk%3D&UsoSuelo=SI%3D) lists Soleras. Check survey dates, CRS, coverage and reuse before comparing kerbs with road buffers. The [regional Veredas service](https://geo.gobiernosantiago.cl/server/rest/services/Hosted/Veredas/FeatureServer/0/query) timed out during inspection. Check whether it covers all sidewalks or selected works. [DTPM shelter information](https://dtpm.cl/index.php/infraestructura/refugios-y-puntos-de-parada) motivates a shelter-by-stop inventory. Aggregate counts cannot locate individual shelters. No features were imported from those three leads.


### Private camera preview · 27 December 2026

Read JPEG APP1 or HEIF Exif item GPS position, optional horizontal error, image direction and reference, focal length and 35 mm equivalent in memory. Use only the already loaded scene. No geocoding, external tiles or upload. Approximate WGS84 to south-positive local metres with the derivative of EPSG:32719 at each pilot centre. Hide the map outside the active pilot. IndexedDB retains the original photo including EXIF. On reopen recompute the preview. The temporary heading correction stays in memory. Do not put camera fields or suggestions in the JSON, URL or review history. The existing optional map anchor represents an independently selected feature or point and can reveal a location. Uncheck it to omit this context.

Treat GPS as the camera location. Use true image direction only, never movement or uncorrected magnetic north. For a level rectilinear camera use diagonal 35 mm equivalence and oriented aspect ratio to approximate the horizontal field. A marked box narrows that range. Physical mm alone cannot determine field of view. Intersections of the middle ray with building footprints within 100 m are hypotheses. Camera pitch, roll, lens distortion, crops, occlusion, GPS and compass error can invalidate them. No automatic feature assignments. Test with real phone JPEGs, including portrait orientation. HEIC uses the native image decoder, available in Safari 17 and later. For a converted or stripped copy try picking the original from Files. An import without usable GPS still permits manual annotation.

### Local multi-view trial

In each draft, make a tight box around the same fixed landmark. Prefer the centre of one sign or a specific corner over an entire facade. Use Nuevo for each new photo. Open Triangular entre fotos and select one marked region per photo. Older drafts need one edit after reopening to save the oriented dimensions. Match choices and output are temporary. Camera overrides in this panel are true camera azimuths, separate from the preview overrides. No link or coordinates are written to the public scene, URL or evidence export.

The browser reads only selected local images for the fit. In the active pilot, project camera centres and derive horizontal rays through the box centres using the equivalent focal length. Minimize the sum of squared perpendicular distances to the rays via a two by two normal system. Require distinct files, at least one pair with a baseline of 5 m or more exceeding or matching combined reported GPS errors, and a crossing angle between 20 and 160 degrees. Reject backward intersections, ranges above 300 m, out-of-sector estimates and large residuals. These thresholds are heuristics. Two rays can agree perfectly on the wrong point. A third independent view helps expose mistakes. A low residual alone cannot measure absolute accuracy.

HEIF support handles one unambiguous Exif item via local file or idat extents. No external data references or auxiliary image guesses. Unsupported metadata layouts fall back to manual entry. The simulator test used generated HEICs decoded by a local test codec in Chromium and independent JPEGs. Three ideal bearings recovered the constructed test point. Test real Safari capture, orientation, file picker conversion and error against independent ground control before promotion.
