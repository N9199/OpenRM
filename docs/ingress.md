# Field evidence and vertical structure · 27 December 2026

**Decision.** Preserve the station graph, physical objects, observation locations and derived surfaces separately. Start with manual evidence and reversible matches. Use the same reviewed profile for collision and rendering. Revisit when we have independent measurements of level transitions.

## Field test

In [Centro](https://n9199.github.io/OpenRM/?area=centro&walk=1180651093) or Costanera, use **Inspeccionar** in walk mode or **Ficha** in the free camera. Open **Registrar evidencia de terreno** on a building, point symbol or surface. Select the subject, record what is visible and the source, and put guesses in the interpretation field. Leave the date empty if unknown. With a local photo, tap opposite corners of a region, then choose **Descargar nota JSON**. Download before closing the inspector. The browser has no saved draft or sync.

The file includes the selected target and text. A point is a hit on the model in EPSG 32719, not the camera GPS position or surveyed object position. A way is anchored by ID and snapshot. An optional photo reference includes a hash of the original bytes, oriented pixel dimensions and a normalised box [left, top, right, bottom] from the upper left. Keep originals separately. No photo bytes, filename or EXIF fields are exported. Text and coordinates can still be sensitive. Keep the inbox private.

```sh
python pipelines/field.py /tmp/openrm.sqlite /path/to/openrm-centro-stairs.json
python tests/field.py
```

Use a persistent private path for actual fieldwork. The importer validates the envelope and pilot bounds and writes each distinct note once per SQLite database. A malformed batch rolls back. The content hash identifies equal submissions. Two independent observers submitting identical fields would collapse. Conflicts with different contents survive. Import time is distinct from observation date. An ID still needs a source lookup. The inbox never changes the public model. Rights declarations remain unreviewed.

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
