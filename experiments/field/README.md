# First street survey replay · 27 December 2026

[Walk through GAM](https://n9199.github.io/OpenRM/?area=centro&walk=13) · [Court](https://n9199.github.io/OpenRM/?area=centro&walk=14) · [Stair](https://n9199.github.io/OpenRM/?area=centro&walk=15)

## Decision

Reuse the measured map coordinates of existing ways as anchors for manually reviewed observations. [Field interpretations](../../data/centro/field.json) store object classes separately from trial dimensions. The [compiler](../terrain/field.py) emits separate shell, surface and navigation products. The private inbox and relative point sets never write to the scene. No automated height or camera-pose solution passed a metric validation test.

At GAM, way 1364469727 and the observed sequence of ceiling, yellow markings and open sky support a covered entrance leading to a court. The 14 m width, 17 m cover, 5 m nominal clearance, 1.8 m roof allowance, four posts and gaps are hypotheses. The two wings remain solid. The raised cover is a local rendering fallback. Explicit heights and the optional Google comparison take precedence. No opening hours or public right of way are inferred.

San Borja has several plausible stair candidates. Apply solid side walls to two flights as a design trial. Leave the gate unassigned. Keep prior deck supports pending stronger alignment. For way 1180651120 the court, goals, backboards and red perimeter are visible. The lines, equipment positions and four wall openings are approximate. Wall and column collisions are provisional. Sports equipment is visual only.

## Repeatable controls

The Three.js runs at a9a062f and 3a42790 used the same local starts and destinations. The walk controller sampled the straight moves at up to 12 cm per collision step. A blocked controller stays behind even when it receives the same next waypoint. The comparison also contains separate matched free-camera views.

|Route|Earlier travel|Trial travel|Result|
|---|---:|---:|---|
|GAM|1.4 m|61.0 m|Crosses in either direction|
|South stairs|10.0 m|10.0 m|Landing retained|
|Court|31.0 m|31.0 m|Both openings clear|
|Diagonal by elevated deck|11.3 m|11.3 m|Stopped by building 579064350, keep for review|

These are horizontal displacements. The field test repeats 168 raw GPS placements at ground level, with 140 accepted before and 149 after. Two previously blocked positions near GAM remain blocked. The comparison removing the whole building would accept 151, including unsupported interior space. GPS uncertainty is typically 14 m. These fixes are correlated and helped inform review, so the result is a consistency check.

## Private replay

Use the original two archives outside Git. With the existing terrain environment add pillow-heif 1.9.0, Pillow 13.0.0, opencv-python-headless 5.1.0.95, SciPy 1.18.1, NumPy 2.5.5, pyproj 3.8.0 and Shapely 2.2.0. Use Node 24 and Python 3.12. These scripts are for this capture set only. They assume the same timestamp order, a 26 mm equivalent lens, EXIF true-north headings and GPS accuracy fields. Do not use the ordinal labels for unrelated archives.

```sh
python experiments/terrain/district.py
node tests/district.mjs
node tests/walk.mjs
python tests/field.py
python experiments/field/inbox.py "$first" "$second"
python experiments/field/replay.py "$first" "$second" | python experiments/field/summary.py
```

- The two archives contain 324 non-sidecar entries, 168 distinct by SHA-256. Each archive member is read by entry to avoid lookup ambiguity. The 19 manually annotated submissions carry 44 observations through the existing v2 schema. Two imports into one in-memory SQLite database give identical counts. Unresolved subjects keep a null map target.
- Among 93 selected pairs across 13 groups, 39 yielded poses after feature and cheirality checks. SIFT ratio 0.72, estimated intrinsics from the sensor diagonal, no distortion calibration. A robust rotation adjustment holds translation direction fixed. Median validation epipolar residual across pairs changed from 0.74 to 0.67 pixels. 24 pairs improved, three tied and 12 worsened at reported precision. The withheld fifth of matches is used for model selection. It is not an independent test set.
- Retain positive depth in both cameras, at least 2° parallax, and under 2 px reprojection error in each. A retrospective screen of at least 20 surviving points and validation median at most 1.5 px retains 17 pairs with 1,348 pair-local points. Counts can include repeated objects. Frames 30–31 have 1,057 matches and zero retained points. Frames 130–131 have 273 matches and 153 retained points. The reconstructions have independent unknown scales.
- The façade checks use rough image fractions, level ground, a 1.65 m eye height and an assumed vertical plane. Shift the camera over eight points on the EXIF uncertainty circle plus its origin, each with three headings. Frame 64 suggests 25.1 m against Google 46 m for way 157653211. The position lies inside another footprint. A distance-only perturbation spans 6.9–43.8 m. For frame 159, way 565884115 gives 9.8 m against 18 m with a 1.4–22.6 m sweep. Only 11 of 27 poses keep that candidate. These are sensitivity checks, not confidence intervals. No height changes.

Map data © OpenStreetMap contributors, ODbL. Experimental Google Open Buildings Temporal v1 estimates adapted under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). See [aerial trials](../urban/README.md).
