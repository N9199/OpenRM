# Relieve-Trama · OpenRM backlog

Snapshot of 27 December 2026. [Pilot guide and decisions](docs/pilot.md). The [terrain comparison](experiments/terrain/README.md) uses existing evidence. No outreach has been sent. Resume here when a source arrives, when a task below needs better evidence, or before adding a new source.

## Local scanner · 29 December 2026
- [x] Add first-failure counters, multiscale tracking, tentative vanishing-point calibration, adaptive acquisition and end-to-end synthetic sequences.
- [ ] Validate 60 Hz delivery, recover lateral motion under general rotations and independently check focal estimates. Compare time per stage and busy skips on iPhone and Android.
- [x] Add experimental lateral pose, relative depth checks, optional gyro prior, 15 Hz mode, P99 and three luminance backends.
- [ ] Validate a measured side step against a stationary pan on iPhone 13 mini with Low Power Mode enabled and disabled. Check gyro signs and drift in portrait and landscape.
- [x] [Add live capture, local replay, diagnostics and synthetic checks](docs/live-scanner.md).
- [ ] Compare iPhone Safari and Android Chrome on sustained load, permission handling and interruption recovery.
- [ ] Test rotation against lateral motion before estimating surface coverage. Keep evidence export disabled.

## Camera poses · 28 December 2026
- [x] [Measure outside coverage, arch contours, repeated structures and plane roles](experiments/field/README.md#beyond-gam--28-december-2026).
- [x] [Freeze church v1 and test private record reconstruction and gallery linkage](experiments/field/README.md#church-v1-and-disclosure--28-december-2026).
- [ ] Score new church views and lateral video as held-out visits against a rotation-only control. Measure extraction on phone. Keep raw and derived camera data local.
- [ ] Test repeated assertions with public anchors, independent galleries, sensitive text and bystanders before any release. Include alternative descriptors and clips.
- [x] [Compare observed boundaries, joint image charts and architectural priors](experiments/field/README.md#architectural-boundaries-and-shared-views--28-december-2026).
- [ ] Check repeated upright spacings against unseen views. Test an additional lateral image linking the split groups and collect parallax at the court.
- [x] [Benchmark guided correspondences, plane-constrained point and line adjustment and competing planes](experiments/field/README.md#guided-points-lines-and-competing-planes--28-december-2026).
- [ ] Validate the GAM corner with an independent lateral view. Compare orientation-based surface grouping with axis splits and preserve held-out line and point scores.
- [x] [Check joint camera fits, patch boundaries, flat markings and adaptive local extraction](experiments/field/README.md#joint-surface-review--28-december-2026).
- [ ] Collect independent GAM lateral views and street negatives. Test distinct façade planes across corners, roof versus pavement ambiguity and device timing on an iPhone.
- [x] [Benchmark generic matches, relative planes, interrupted rows and coarse tiles on the entire route](experiments/field/README.md#shared-views-and-relative-patches--28-december-2026).
- [ ] Separate road markings from treads using independent side profiles and visibility. Split mixed GAM supports and test plane consistency across three cameras. Benchmark native iPhone scans and redaction before considering any transfer.
- [x] [Run both sparse detectors across the full route and compare the procedural outputs](experiments/field/README.md#whole-route-sparse-replay--28-december-2026).
- [ ] Distinguish foreground fences from supports and recover interrupted stair rows behind bars. Test short flights, ramps and court edges separately. Track lost valid outputs as well as rejected clutter.
- [x] [Freeze the detector, check multi-view bearings and propagate withheld scale through review geometry](experiments/field/README.md#constrained-plaza-replay--28-december-2026).
- [ ] Score a new plaza visit before tuning. Collect independent scale and lateral lift views. Establish a private scanner-to-pose association without relying on file order.
- [x] [Benchmark local sparse observations and automatic plaza hypotheses](experiments/field/README.md#local-sparse-survey--28-december-2026).
- [ ] Measure native iPhone HEIC memory and interruptions. Freeze rules before a second independently scaled plaza capture. Resolve repeated structures, rails and cross-view floor registration before map adoption.
- [x] [Compare the opt-in Three.js plaza, lift, stair and ramp loop](docs/centro.md#universidad-católica-outdoor-plaza-trial--28-december-2026).
- [ ] Verify ramp and lower lift access, canopy extent and plaza elevations against additional field controls. Retain the baseline until confirmed.
- [x] [Test contextual matches, post occlusion, joint plaza fit and map checks](experiments/field/README.md#contextual-plaza-experiment--28-december-2026).
- [ ] Resolve the lower post outlier, check stair endpoints and rail alignment against surveyed scale, and verify the GAM corner before adopting a plaza elevation.
- [x] [Compare joint camera and parallel plane fits, check stair context and gate court updates](experiments/field/README.md#cross-view-architecture-and-context--28-december-2026).
- [ ] Add a third overlapping view for façade depth and independent surveyed scale for the stair landing. Check the far parapet against an unobstructed view.
- [x] [Extract architectural lines and compare façade, flight and court evidence](experiments/field/README.md#automatic-architectural-evidence--28-december-2026).
- [ ] Validate shared bands with independent façade corners and setbacks. Reject conflicting stereo edges using a separate check view. Resolve the initial sidewalk poses with mapped landmarks.
- [x] [Test local bundles, nonconsecutive tracks, architectural constraints and withheld views](experiments/field/README.md). Separate the approach flight from the gated flight using the photographer’s clarification.
- [ ] Resolve the UC façade heading outlier independently and survey one known distance in each stair and court group. Repeat the wider plaza test before promoting geometry.

- [x] [Local graph](experiments/field/README.md) and synthetic tests. Compare phone and fitted poses, withhold palm observations and check the court and plaza.
- [ ] Obtain independent scale at the court and broad plaza stairs. Revisit the weak façade corner and acquire overlapping views of the gated flight. Validate on surveyed control before changing public geometry.

## Data requests

[Spanish drafts and official routes](experiments/terrain/requests-es.md) · Update the state, date, reference, response location and reuse conditions in this table after each action.

| ID | State | Revisit when | What would resolve it |
|---|---|---|---|
| D01 · MOP Kimen | Draft 1, unsent | Before refining channel shape or ordinary water levels | Request TOPO V9 DU, LA-PER-TOPOBATIMETRICOS, survey checks and existing-condition Iber mesh. Confirm station origin, vertical benchmarks, rights to publish originals and derivatives separately. |
| D02 · Providencia / SAF | Draft 2, unsent | Before adding street-level grades and foundations | Request the 2019 flight products, bare-earth MDT, LAS classification, coverage, 0.5 m contours and accuracy report. Record permission for a downloadable mesh. |
| D03 · INH / DOH | Draft 3, unsent | Before replacing the upstream extrapolation | Request Lo Saldes study 01-2014, contemporary profiles, Tajamar bridge plans and reuse terms. Identify the concessionaire contact if rights are held elsewhere. |
| D04 · SPOT / CIREN | Deferred | If D02 is unavailable or coverage is incomplete | Check [SPOT 2014](https://doi.org/10.5069/G97M064K) point coverage and unknown vertical datum, then price and rights for [CIREN contours](https://www.ciren.cl/productos/curvas_de_nivel). |
| D05 · Water level | Missing | Before presenting real water depth | Obtain timestamped local stage tied to a surveyed benchmark. Do not substitute a flood simulation or upstream discharge. |

## Evidence intake

- [x] [Local drafts and independent review](docs/ingress.md) with replay, unresolved matches and withdrawals. Validate photo restoration, synthetic conflicts, bridge separation and basin collision.
- [ ] Evaluate storage eviction and parallel edits on physical devices. Benchmark OCR on held-out street signs. Verify the Racamalac profile, Teatro roof and fountain water level against field records.

- [x] Field phases 1–2. [Version 2](docs/ingress.md) supports photo and manual assets, reusable boxes, local subjects, typed observations and relationships. Keep the private test imagery and annotations out of Git.
- [ ] Validate street, window and roof captures against known scales and check viewpoint-specific occlusion.

- [x] [Review the model](docs/ingress.md), collect direct station memberships, test full-width tunnel cover and add local manual notes with photo regions.
- [ ] Verify GTFS lift associations at Santa Lucía A, Los Leones C and E, Tobalaba C and Pedro de Valdivia ASC03. Check the 16 station graphs without direct walkway reach.
- [ ] Bind notes to versioned evidence, support separate review of individual claims and preserve independent observers. Link profile IDs to rendered triangles.
- [ ] Compare photo-assisted labels against a held-out station before automating any changes. Check Providencia soleras and regional sidewalk coverage.

## Geometry and provenance

- [x] Apply common street decisions and publish the [two-area review](docs/centro.md). Verify five Centro walking starts and Pío Nono.
- [ ] Inspect the 162 Centro and 46 Costanera building–asphalt candidates by grade, arcade, bridge and width source. Trace original way pairs before modifying collision.
- [x] Replay Santa Lucía and free-camera views. Separate park terrain, model 55 terrain stair ways, nine Metro descents and selected San Borja levels. See [assumptions and tests](docs/centro.md).
- [ ] Verify San Borja and Lira deck heights, portal positions, private boundaries, the UC lift association and the five unlinked Metro entrances. Check side access and railing collisions. Compare hill motion on iOS hardware.
- [ ] Review unresolved Centro hill paths, relation courtyards, GAM and museum heights.
- [ ] Keep San Carlos open. Check the outlet against measured sections and the tunnel portal independently of the river fit.

- [x] Compare roof overlap, multi-polygon coverage and code centres. Record competing matches and uncertainty in the [integration review](docs/datasets.md).
- [x] Separate asphalt and Metro landings, mark crossings and connect the open San Carlos outlet in both relief models.
- [ ] Verify Luis Thayer Ojeda kerb lines against a dated plan. Replace the temporary axis shift and check crossing endpoints. Obtain the Providencia tree inventory coordinates and compare the 14 existing SECTRA lines against OSM for duplicate geometry.

- [ ] **G01** Verify that the historical station axis and the current river alignment correspond. Reconcile the report's UTM 18S label with Santiago's 19S location. Check vertical offsets independently before treating either grid as a survey.
- [ ] **G02** Resolve Tajamar Oriente and Poniente against plans and way history. The two crossings are schematic until then. Check approaches and the 14 pedestrian bridge ways previously classified as walks across the pilot.
- [ ] **G03** Replace constant-width channel, synthetic banks outside the profile and flat bridge assumptions with measured sections. Survey the San Carlos outlet and covered reaches. The current join checks topology and elevation continuity only.
- [ ] **G04** Check foundations, overpasses, residual road clipping and park boundaries at pedestrian eye height. Compare measured control points against both rasters before choosing a baseline.
- [ ] **G05** Add a Kimen-free terrain mode for wider reuse. Reassess ODbL before any combined database export.

## Viewer and performance

- [ ] **V01** Compare the same Suecia view on iPhone in both renderers. Record download, WASM initialization, mesh upload and first interactive frame separately.
- [ ] **V02** Measure indexed geometry, compressed transport and tile updates against the current unindexed stream. Keep terrain optional.
- [ ] **V03** Distinguish interpolated and extrapolated segments at the actual pick position. Add coverage bounds and per-feature uncertainty where the source supplies them.
- [ ] **V04** Test both banks and custom starts on a physical iPhone. Include pinch, two-finger movement, rotation, exit immediately after dragging and return to orbit.
- [ ] **V05** Model parallel floors at underpasses and test ramps, internal openings, legal access and measured curb transitions separately.
- [ ] **V06** Trace the reported edge stall on desktop hardware. Capture camera position, heading and frame times on approach and reversal. Compare inward views with fewer, larger tiles.

## Completed

- [x] Keep the OSM scene independent and compute building placement at runtime in the noncommercial comparison.
- [x] Bevy touch controls, camera presets, picking and links on the flat pilot.
- [x] Extract the 2017 historical profile and compare GEDTM30 against ANADEM.
- [x] Compile and exercise a shared local terrain mesh in both renderers.

## Integrated pilot · 27 December 2026

- [x] Choose one ground surface and toggle six display groups in both WebGL viewers. Keep the measured profiles and schematic channel tied to the terrain.
- [x] 4. Walk the shared terrain in Three.js and Bevy. Exercise five crossings in both directions, deck sides, solid footprint collision and map limits.
- [x] 1. Inspect surfaces and building height evidence. Show candidate OSM records and the basis of estimates. Mark unresolved bridge identity explicitly.
- [x] 3. Replay synthetic observations through manual review, kernel journal, staged scene, original comparison, conflicts and withdrawal.
- [x] 2. Switch between two OSM extracts and revisit 107 historical sidewalk roles with the topology kernel.
- [ ] Validate the correction workflow with a real, rights-cleared observation. Extend review beyond current building heights.
- [ ] Evaluate alternate brackets for the 61 roles without usable immediate neighbours. Preserve ambiguity and record the search policy.
- [ ] Support building splits, merges and changing way IDs in the GUI. Current building comparison uses equal IDs only.
- [ ] Evaluate transit, curb observations and unmatched building candidates independently before adding them as dated overlays.
- [ ] Compare live layer updates with the current reload on iPhone, including peak memory and viewpoint drift.

## Deployment · 27 December 2026

- [x] Package the tested Bevy pair as a separate release. Pin promotion independently and fingerprint the 12 geographic files. Check both engines against the staged site.
- [ ] Exercise a renderer rollback on a test deployment. Keep the data digest fixed and check the reverse case after the first accepted observation.
- [x] [Measure finished Bevy artifact reuse](docs/bevy.md#initial-measurements) on Pages with both mobile renderers tested.
- [ ] On the next Rust source edit, record dependency restore time, crates recompiled and final link time. Compare with a clean build under the same locked profile.

## Street-level follow-up · 27 December 2026

- [x] Separate walking height, bank exclusions, decks and rail constraints from the display stream. Check lateral escape along all five crossings.
- [x] Split overlapping Three.js volumes into an exterior shell. Preserve source alternatives and retest the six fixed views after edits.
- [ ] Verify the ends and clearance of way 159710318 and survey the other bridge-tagged paths. Keep the mall end closed pending entrance evidence.
- [ ] Review staircase endpoints at Cenco Costanera and Estación Tobalaba. Classify the 790 footprint-blocked samples before adding doors or passages.
- [ ] Recheck depth stability and mobile performance on iOS. Track residual edge pixels separately from large coincident faces.
- [x] Connect the mapped uphill flight 159710317 to the deck at its shared OSM node. Test both directions on both terrain grids.
- [x] Add optional transit observations and compare against dated DTPM stop IDs and entrance candidates. See [pilot evaluation](docs/pilot.md#evaluation--27-december-2026).
- [ ] Resolve PC394 and the three missing stop codes. Check the ambiguous Los Leones entrance pair against station plans.
- [ ] Compare independently sourced heights on a held-out sample before replacing fallback volumes.
- [ ] Benchmark conservative occlusion during street turns with frame comparisons and hardware timings. Compare building LOD separately from path detail.
- [ ] Inspect unsupported stop locations PC187, PC270 and PC209 and Metro nodes 301706936, 4259250232, 5219059071, 5219059072 and 5219059073. Reproduce with `node tests/access.mjs`. Do not move source points to clear collisions.
- [x] Link eight Metro stairs by shared node, model four open descents and test both directions on both terrains. Audit point placement separately from access.
- [x] Compare two external height sources and [review the integrated datasets](docs/datasets.md). Expose street detail as a display-only layer.
- [ ] Check Atlas acquisition dates and resolve roof versus part identity for the nine explicit comparisons. Check tall buildings against independent evidence before changing any default heights.
- [ ] Review the ten suppressed trees, two kerb conflicts and street object orientations. Check the four indoor stairways against entrances and openings.

## Aerial evidence · 27 December 2026

- FAU pilot shipped as a reversible interpretation. Compare with street views of the forecourt edge, entrance gates and vegetation. Check roof displacement against ground control before any footprint edits.
- Review the 13 December Sentinel clusters against independent images. Extend coverage 140 m north with the neighbouring tile and compare more seasons. Verify source rights and look for newer flights via IDE Chile before adding SECTRA products.
- Check phone JPEG and HEIC behaviour on real iOS photos. Keep location and camera identifiers out of exports. Validate the local camera preview with known control points, magnetic corrections, portrait images and real heading uncertainty.

- HEIC and local multi-view trial · validate original versus Photos picker on iPhone, test repeated landmarks against independent control, then assess consented persistent links and on-device crop descriptors. Keep the 2D experiment separate from any future calibrated 3D solver.

## Camera registration · 27 December 2026

- [Worker benchmark](experiments/registration/README.md) runs on public examples and generated controls. Measure on physical iPhone Safari, including native HEIC decoding, repeated-session memory and thermal behaviour. Keep an isolated worker and require a build compatible with the deployed content security policy before integration.
- Benchmark overlapping street, window and rooftop captures with manually verified point correspondences and held-out landmarks. Include repeated windows, different entrances with the same number, reflections and seasonal change.
- Evaluate candidate suggestions with explicit rejection, manual linking and undo. Keep OCR, camera metadata, visual descriptors and tie points local. Separate private evidence exports from minimal reviewed map changes before any shared submission flow.

## Depth and privacy · 27 December 2026

- [Offline exposure and geometry study](experiments/depth/README.md) completed. Keep camera-space rasters private. No automated upload or anonymous designation.
- Test the same filters against real calibrated depth and repeated street views. Validate bystander, reflection, plate, text, interior and location leakage separately. Use manually reviewed negatives, including missed small and occluded pedestrians.
- Compare local high-resolution plane, curb and stair fits with coarsened object-relative patches. Test a server mock using approved dimensions and uncertainty only. Check whether linking contributions reveals camera locations before enabling any transmission.

## Foundation review · 27 December

- [x] [Repeatable depth and disclosure control](experiments/depth/TRANSFER.md) with paired releases, storage and isolated receiver. Restrict Centro staging and verify unchanged public products.
- [ ] P0 · [Bridge reviewed evidence to one signed landing difference](docs/foundation.md). Require rights, disclosure, disagreement, withdrawal and replay checks before any public promotion.
- [ ] P1 · Track dependencies and shared photo support. Give both districts typed anchors, vertical references and product provenance including tags. Migrate one Centro level rule and test both walking directions.
- [ ] P1 · Repeat local multi-view fitting with calibrated, consented street views and hard negatives. Measure changing illumination, pose error, false alarms, abstentions and stronger linked-release attacks. Keep raw trials private.
- [ ] P2 · Compare per-district rebuilds against whole-product digests and verify renderer capability flags against each data schema.

## Aerial validation · 27 December

- [x] [FAU revision 2](experiments/aerial/VALIDATION.md) with review withdrawal, three external survey controls, paired renders and unchanged navigation.
- [ ] Request the FAU flight index and overlapping frames or a calibrated DSM/DTM pair. Confirm licence, ground control and vertical datum first. Providencia coverage is separate.
- [ ] Label additional stratified controls with a second reader. Investigate Ñuñoa image smearing and Santo Domingo roof displacement. Keep unresolved time differences and ground-level access out of collision.

## FAU roof and ground review · 27 December

- [x] [Revision 3](experiments/aerial/SURFACES.md) with separate withdrawal, unchanged walls and navigation, 320 sampled locations across four mosaics and five paired views.
- [ ] [Prepared inquiries](experiments/aerial/access-es.md), unsent. Check the 2022 FAU WebODM project, Providencia 2019 delivery index and SAF 2020 coverage. Record quotes, licence evidence, ground classification and vertical reference per product.
- [ ] Verify the illustrative roof rise and four eaves from calibrated views. Sample near disputed edges separately from uniform tests. Check missing structures before extending hard surfaces, especially at Sucre.

## San Borja structures · 27 December 2026

- [x] [Screen missing buildings and test grade separation](experiments/structures/README.md). Render seven mapped canopies and two raised links. Retain ground clearance.
- [ ] Obtain oblique views near −33.444594, −70.636604 and the long hospital wing. Record wall, column and through-route evidence separately. Check hospital landings and floor elevations before adding navigation.
- [ ] Label local positive examples of covered passages and validate across non-overlapping flights with height evidence. Keep uncertain proposals outside the collision model.

## Vertical structure trial · 27 December 2026

- [x] [Separate roof, enclosure, deck and lower clearance](experiments/structures/LEVELS.md) on the San Borja sample. Fit deck heights and UC roof forms, test two mapped through-streets and repeat four drone checks.
- [ ] Measure deck slopes and stair runs near the northern bend, find support columns and compare underside heights with the inferred plane. Validate Manterola and Arrieta widths and clearance.
- [ ] Extend the trial beyond single-owner cells only after testing multi-owner passages, vertical overlap, closed gates and partial-height obstructions.

## Partial walls and connected passages · 27 December 2026

- [x] [San Borja detail trial](experiments/structures/DETAILS.md) with OSM wall recovery, switchable inferred posts, a three-building service route, paired renders and drone edge controls.
- [ ] Check the positions of the northern deck supports, gate openings beside Universidad Católica and wall heights with oblique field evidence before treating supports as obstacles.
- [ ] Validate service clearance and access at Huérfanos. Extend the adjacent-host approach to overlapping cells, enclosed courts and independent interior floors.

### Centro · [Aerial trials](experiments/urban/README.md)
- [x] Compare Google Temporal heights and presence, native roof graphs, shadow fitting and street surfaces across the available surveys.
- [ ] Review the 24 recovered roof samples and five new false positives for missing buildings, awnings, roof displacement and elevated passages.
- [ ] Collect independent heights by size class and timestamped shadow references. Keep Google heights opt-in until direct errors improve.
- [ ] Match local street photos to candidate entrances, curbs, painted lines and roof edges. Check under-deck clearance separately.

### Centro street photographs · [pipeline replay](experiments/field/README.md)
- [x] Repeat private intake, pair matching, rotation refinement, relative triangulation, two façade checks and the GAM, stair and court walks.
- [x] [Recheck GAM against SECTRA, recess the court, open the San Borja stairwell and repair the two crossing approaches](experiments/field/README.md).
- [ ] Measure the court rim and floor, tier count, stair runs, Eyzaguirre approach grade and Victoria Subercaseaux curb.
- [ ] Verify current GAM roof extent and northwestern exit against independent landmarks. Resolve the two remaining nearby placement conflicts.
- [ ] Anchor the barred stair landing, deck posts and court openings with oblique views. Check the diagonal near way 579064350 before proposing an opening.
- [ ] Track features over three or more frames and recover scale with surveyed baselines. Reserve independent check frames before promoting height corrections.
