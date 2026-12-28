# Santiago Centro · 27 December 2026

[Santa Lucía](https://n9199.github.io/OpenRM/?area=centro) · [Lastarria](https://n9199.github.io/OpenRM/?area=centro&view=lastarria) · [Bellas Artes](https://n9199.github.io/OpenRM/?area=centro&view=river) · [Baquedano](https://n9199.github.io/OpenRM/?area=centro&view=tower) · [Bellavista](https://n9199.github.io/OpenRM/?area=centro&view=bellavista)

Choose **Capas → Sector → Santa Lucía · Bellavista → Aplicar** in Three.js. **Caminar** offers five district starts in that order, also available through `&walk=1` to `&walk=5`. Use **Ficha** to inspect an object. The district includes only the portion of Bellavista inside the square. Changing sectors resets the view and layer defaults. The two areas are separate, with no continuous route between them.

## Evidence

- © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL 1.0. [Geofabrik Chile](https://download.geofabrik.de/south-america/chile.html), 25 December 2026. The [archived observations](../data/centro/observations.json.gz) contain 6,945 way and 3,907 point records, IDs, versions, selected features' tags, references and local metre coordinates before clipping. The source hash is checked against [the extract record](../core/walk.sha256). This is a filtered sample. Long ways beginning outside the extraction margin and multipolygon relations can be missed.
- [Ho and Hengl (2025), GEDTM30 v1.2](https://doi.org/10.5069/G9BV7DT1), OpenTopography, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The [window](../data/centro/elevation.json) records native WGS84 pixel values and affine transform. Heights are EGM2008 metres. The compiler interpolates to 20 m triangles, then samples a 5 m collision grid. This adds no survey detail. The scene subtracts 560 m for local rendering. No Costanera river profiles or bridge elevations are transferred.
- The square covers easting 346720–348720 and northing 6298180–6300180 in EPSG:32719. Local x goes east and z goes south. Compact scene coordinates use decimetres. Movement and point layers use metres.

## Foundational review

A building overlapping a road in plan may be an overhang, a mapping error or the result of an estimated road width. Cutting both to fit would erase the evidence. We preserve the observations and report the intersection, then apply only the decisions needed for each consumer.

| Conflict | Current decision | Evidence still needed |
|---|---|---|
| Width and lane tags | Numeric width from 2 to 35 m, else 3.2 m per tagged lane, else class default. The width table records the selection for each way. | Kerb lines, parking, lane direction and the scope of the width measurement |
| Same-grade asphalt, sidewalks and crossings | Union within class. Reserve reviewed landings, then avenues, minor streets and paths. Clip marked stripes to asphalt. | Crossing ends, grade, traffic islands and raised crossings |
| Vertical separation | Exclude tunnels from the surface pass. Allow river traversal on mapped bridge polygons. Keep decorative objects outside collision. | Deck surveys, clearances, retaining walls and safe pedestrian access |
| Competing building heights | Preserve explicit values and floor counts. Use one exterior per planar cell and expose alternatives in the inspector. Flag differences of 10 m or more from 3.2 m per floor. | Roof identity, podium heights and dated independent controls |
| Road through footprint | Record overlaps ≥1 m². Keep footprint collisions conservative. An overlapping road remains a review candidate. | Floor-level openings, arcades and authoritative cross-sections |

| Check | Costanera | Centro |
|---|---:|---:|
| Area | 2.25 km² | 4 km² |
| Avenue and minor street overlap before partition | 9,386.80 m² | 11,218.97 m² |
| Path and asphalt overlap before path clipping | 10,845.80 m² | 9,116.39 m² |
| Residual overlap for those two pairs | <0.000001 m² | <0.000001 m² |
| Footprints intersecting inferred asphalt by ≥1 m² | 46 | 162 |
| Height versus floor-count flags | 13 | 8 |

These are geometric checks, not measures of real-world accuracy. The path total includes intentional crossings. The two areas have different building densities and street coverage. See the [Costanera](https://n9199.github.io/OpenRM/data/costanera/review.json) and [Centro](https://n9199.github.io/OpenRM/data/centro/review.json) decision tables. The Tobalaba offset and San Carlos outlet remain site-specific hypotheses. Neither is a reusable rule.

## Coverage and limits

Centro contains 4,299 building and part records. Only 95 use explicit heights and 224 use levels. The remaining 3,980 use a 7 m placeholder, including the Bellas Artes museum and GAM. Ten clipped or complex footprints are flagged for review. The pilot represents building massing. Courtyards, façades, detailed monuments and station interiors are incomplete.

The 2,230 ground records include paths, steps, cycleways, parks, streets and the river. Unresolved steps retain markings on estimated terrain. The Mapocho uses a 30 m assumed channel and a linear water surface falling 9 m/km towards the west. The compiler requires at least 1.5 m of modelled separation at sampled bank edges and bridge vertices. This is an illustrative clearance check. It does not establish flood levels, a navigable route or a surveyed profile.

The viewer has 14 Metro entrance points, three additional station lift points and 110 bus markers. See the [station audit and field workflow](ingress.md). It shows 1,498 schematic street objects from 1,503 observations after suppressing five trees inside footprints. Historical comparisons, review submissions and the Bevy experiment remain confined to Costanera. Personal display edits are stored by sector.

## Santa Lucía and San Borja walkthrough

[Steps](https://n9199.github.io/OpenRM/?area=centro&walk=6) · [San Borja](https://n9199.github.io/OpenRM/?area=centro&walk=7) · [Foot underpass](https://n9199.github.io/OpenRM/?area=centro&walk=8) · [Carabineros](https://n9199.github.io/OpenRM/?area=centro&walk=9) · [U. Católica B](https://n9199.github.io/OpenRM/?area=centro&walk=1180651093)

The 883b040 walkthrough showed flat stripes at Santa Lucía and Universidad Católica, a street-level path across San Borja and flickering pale patches on San Cristóbal. Logarithmic depth reduced distant artifacts in the overview, but the walking camera still showed patches. Centro now partitions park and bare soil on the same terrain triangles. Hiding parks restores the soil colour. Building skirts sample perimeter dips every 2.5 m or less without changing the median roof datum.

The [level compiler](../experiments/terrain/levels.py) keeps estimates separate from observations. The older satellite screenshots prompted inspection only. No imagery was traced or bundled.

- 55 mapped stair ways pass terrain, slope and conflict checks. The sample on 675439117 gains about 1 m. The coarse elevation grid cannot resolve individual steps. Rendered treads approximate 16.5 cm risers. Movement follows continuous slopes.
- Nine entrances share an endpoint with stairs. Apply a trial descent of 45% of path length capped at 3.2 m. Stop at the mapped endpoint. Five other entrances have no such descent. Elevator-tagged entrance 4259498951 lies in building 1180651089. The link is inferred. No lift operation or underground station is simulated.
- San Borja stairs 1180651099 connect to 1180651105, then 1180651104 rises to 1180651107. Trial deck elevations are 14.70 and 15.35 m above the local datum. The walker switches levels at approach lines and uses separate supports when underneath. Pasarela PUC 1171264964 over Lira and stair 287979534 are display only.
- The pedestrian passage 162513730 and road corridors 1180651139 and 23321627/1181253233 use estimated portals. Carabineros de Chile 1190175785 has a raised deck. Road tests check geometry only. Access, widths, exact landings, headroom and connections beyond these segments remain unverified.

## Reproduction

The committed observations and elevation window suffice for offline builds in the existing [data workflow](../.github/actions/build-data/action.yml). To recreate the two inputs, use the pinned Chile extract and the original OpenTopography raster. Compare content before replacing the dated snapshot.

```sh
uv run --with osmium==4.4.0 --with pyproj==3.8.0 --with shapely==2.2.0 python pipelines/district_extract.py "$PBF" data/centro
uv run --with rasterio==1.5.2 python pipelines/centro_elevation.py
uv run --with pyproj==3.8.0 --with shapely==2.2.0 --with numpy==2.5.5 python experiments/terrain/district.py
node tests/district.mjs
```

Serve the staged Pages product for both sectors. The source tree keeps compiled products out of version control. The test walks 20 m forward and back from all five starts, checks a museum footprint and the map boundary, rejects open water and crosses Pío Nono.

Run `python tests/centro_tour.py OUTPUT_DIRECTORY` with Playwright and Chromium against staged `_site`. Set CHROMIUM to override the browser path. Frames 01–05 follow the hill path, 06–08 sample ground views and 09–20 use the free camera. Compare 13 and 16 for a 3 cm lateral translation. The Node tests also check the hill climb, nine Metro round trips, deck and street separation, and each tunnel from portal to portal.

## Evidence-driven checks · 27 December 2026

All three experiments use the pinned OpenStreetMap archive. The private evidence exercise guided the checks. No screenshot pixels, derived map coordinates or reviewer data enter the compiler.

- [Teatro Puente](https://n9199.github.io/OpenRM/?area=centro&view=teatro) uses bridge polygon 829530211 as well as pedestrian way 370100205. The model formerly used only a narrow path. An inset canopy and supports illustrate the theatre. Height, enclosure and access are unknown.
- [Parque Bustamante](https://n9199.github.io/OpenRM/?area=centro&view=bustamante) uses ornamental fountain 39925560. The basin excludes ground-level movement independently of the water layer. Water level, coping and fill are assumptions.
- [Puente Racamalac](https://n9199.github.io/OpenRM/?area=centro&view=racamalac) connects stair 987546539 to footbridge 29213269 at their common node. A sloping deck joins the north bank. Trial support height at Andrés Bello 346376353 is 5.5 m above the local terrain. The test traverses both directions and checks separate supports at the planar intersection. This check does not establish actual vehicle clearance.

### FAU interpretation, 4 November 2022

[FAU](https://n9199.github.io/OpenRM/?area=centro&view=fau) · [same view with the inference disabled](https://n9199.github.io/OpenRM/?area=centro&view=fau&hide=aerial).
Adapted from [Open Imagery Network contributors via OpenAerialMap](https://api.openaerialmap.org/meta/643e96a12155f00005463500), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The switch in Capas hides the forecourt and canopy estimates. The crowns also require street objects. A crown is a vegetation patch with an illustrative trunk. No collision or access changes. [Methods, review and comparison](../experiments/aerial/README.md).

### Universidad Católica outdoor plaza trial · 28 December 2026

[Walk from the upper approach](https://n9199.github.io/OpenRM/?area=centro&plaza=1&walk=16) or [inspect from above](https://n9199.github.io/OpenRM/?area=centro&plaza=1&view=uc). Without the plaza parameter the baseline remains active. Requires the buildings and pedestrian layers. This is an experimental interpretation of the outdoor plaza. No platform depth or lift operation is implied.

- Reproduce the minimal trial input with `python experiments/field/plaza_profile.py /private/path/plaza-derived.json > viewer/plaza-profile.js`. The local source stays private. Only the rounded drop (1.87 m), run between nosings (5.125 m) and 12 rows enter the module. See the [field checks](../experiments/field/README.md) for the alternate scales.
- The local frame follows OSM 1180651095. The lift replaces the default shell for 1180651089 at the existing elevator candidate. The solid footprint stays in collision data. Wall dimensions, shaft height, tiling, ramp alignment, post spacing and soffit colors are schematic. The ramp turns in front of the lift to preserve the wall behind it. Its trial slope is about 13%, with no accessibility claim.
- Triangle clipping affects the displayed ground inside the site. The deck, metro route and source observations remain separate. Walk mode uses a continuous stair support and independent rails, walls and pillar collisions. Run `node tests/plaza.mjs` after compiling Centro to check the loop, obstacles, grade and clipping.
- A private browser replay uses the same route and heading schedule with the experiment off and on. The lift, retaining wall and canopy align qualitatively. The GAM silhouette, closed lift base and underside details need independent checks.
