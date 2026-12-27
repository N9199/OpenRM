# Relieve-Trama · OpenRM backlog

Snapshot of 27 December 2026. The [terrain comparison](experiments/terrain/README.md) uses existing evidence. No outreach has been sent. Resume here when a source arrives, when a task below needs better evidence, or before adding a new source.

## Data requests

[Spanish drafts and official routes](experiments/terrain/requests-es.md) · Update the state, date, reference, response location and reuse conditions in this table after each action.

| ID | State | Revisit when | What would resolve it |
|---|---|---|---|
| D01 · MOP Kimen | Draft 1, unsent | Before refining channel shape or ordinary water levels | Request TOPO V9 DU, LA-PER-TOPOBATIMETRICOS, survey checks and existing-condition Iber mesh. Confirm station origin, vertical benchmarks, rights to publish originals and derivatives separately. |
| D02 · Providencia / SAF | Draft 2, unsent | Before adding street-level grades and foundations | Request the 2019 flight products, bare-earth MDT, LAS classification, coverage, 0.5 m contours and accuracy report. Record permission for a downloadable mesh. |
| D03 · INH / DOH | Draft 3, unsent | Before replacing the upstream extrapolation | Request Lo Saldes study 01-2014, contemporary profiles, Tajamar bridge plans and reuse terms. Identify the concessionaire contact if rights are held elsewhere. |
| D04 · SPOT / CIREN | Deferred | If D02 is unavailable or coverage is incomplete | Check [SPOT 2014](https://doi.org/10.5069/G97M064K) point coverage and unknown vertical datum, then price and rights for [CIREN contours](https://www.ciren.cl/productos/curvas_de_nivel). |
| D05 · Water level | Missing | Before presenting real water depth | Obtain timestamped local stage tied to a surveyed benchmark. Do not substitute a flood simulation or upstream discharge. |

## Geometry and provenance

- [ ] **G01** Verify that the historical station axis and the current river alignment correspond. Reconcile the report's UTM 18S label with Santiago's 19S location. Check vertical offsets independently before treating either grid as a survey.
- [ ] **G02** Resolve Tajamar Oriente and Poniente against plans and way history. The two crossings are schematic until then. Check approaches and the 14 pedestrian bridge ways previously classified as walks across the pilot.
- [ ] **G03** Replace constant-width channel, synthetic banks outside the profile and flat bridge assumptions with measured sections. Inspect the Canal San Carlos confluence and retain separate dated observations.
- [ ] **G04** Check foundations, overpasses, residual road clipping and park boundaries at pedestrian eye height. Compare measured control points against both rasters before choosing a baseline.
- [ ] **G05** Add a Kimen-free terrain mode for wider reuse. Reassess ODbL before any combined database export.

## Viewer and performance

- [ ] **V01** Compare the same Suecia view on iPhone in both renderers. Record download, WASM initialization, mesh upload and first interactive frame separately.
- [ ] **V02** Measure indexed geometry, compressed transport and tile updates against the current unindexed stream. Keep terrain optional.
- [ ] **V03** Add an evidence overlay for profile coverage, assumptions and dates. Preserve way links, camera controls and the no-WebGL fallback.

## Completed

- [x] Keep the OSM scene independent and compute building placement at runtime in the noncommercial comparison.

- [x] Bevy touch controls, camera presets, picking and links on the flat pilot.
- [x] Extract the 2017 historical profile and compare GEDTM30 against ANADEM.
- [x] Compile and exercise a shared local terrain mesh in both renderers.

## Integrated pilot · 27 December 2026

- [x] Choose one ground surface and toggle six display groups in both WebGL viewers. Keep the measured profiles and schematic channel tied to the terrain.
- [ ] Expose source date, confidence and evidence links for individually picked surface features. Connect the historical selector and review results to the inspector.
- [ ] Test a complete correction cycle from field evidence through review, journal entry, rebuild and comparison with the prior release.
- [ ] Evaluate transit, curb observations and unmatched building candidates independently before adding them as dated overlays.
- [ ] Compare live layer updates with the current reload on iPhone, including peak memory and viewpoint drift.

## Deployment · 27 December 2026

- [x] [Measure finished Bevy artifact reuse](docs/bevy.md#initial-measurements) on Pages with both mobile renderers tested.
- [ ] On the next Rust source edit, record dependency restore time, crates recompiled and final link time. Compare with a clean build under the same locked profile.
