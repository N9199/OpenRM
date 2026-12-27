# Centro aerial trials · 27 December 2026

[Default](https://n9199.github.io/OpenRM/?area=centro) · [Google trial](https://n9199.github.io/OpenRM/?area=centro&heights=google) · [Survey scores](results.json)

## Decision

Keep the dated extract, estimates, rendered envelope and navigation independent. In Centro, Capas → Alturas Google 2023 changes only the display fallback. Ficha identifies the source. The switch defaults off because direct height error rose. No masks from the surveys authorize wall, stair, passage or collision edits. Retain overlapping interpretations even where pavement and roof candidates coincide. In San Borja an elevated walkway and the ground below it may both be real.

## 1 · Google Open Buildings 2.5D

Adapted Google Open Buildings Temporal v1, 2023, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [Dataset](https://developers.google.com/earth-engine/datasets/catalog/GOOGLE_Research_open-buildings-temporal_v1) · [manifest](https://storage.googleapis.com/open-buildings-temporal-data/v1/manifests/97_EPSG_32719_2023_06_30.json). © OpenStreetMap contributors, ODbL. Rendered terrain uses GEDTM30. Aerial imagery adapted from Open Imagery Network contributors via OpenAerialMap, CC BY 4.0. See [survey sources and dates](../aerial/sources.json).

The annual 0.5 m grid has about 4 m effective resolution. Fetch only intersecting blocks of bands 2 and 3 from two EPSG:32719 tiles. Keep the pixel digest and extract identity in [the estimate file](../../data/centro/temporal.json). Erode footprints by 2 m, require 64 m² inside, positive height and presence ≥0.65 over ≥60% of interior pixels. Accept medians of 3–90 m with interquartile range ≤max(3 m, 35% of median). Exclude parts, multi-owner cells, openings and extended records. Thresholds are exploratory. Recheck on a separate district before adopting them.

Of 4,299 records, 3,980 lack both tags. 1,116 receive a trial value, median 12 m. Hide known tags to simulate the fallback. Across 95 explicit heights, mean absolute error rises from 21.32 to 21.71 m. Only 17 change, with error rising from 14.40 to 16.59 m. Five improve and twelve worsen. Just two eligible references exceed 30 m. The floor-only comparison improves from 14.17 to 9.80 m across 224 records, 104 changed. Its target assumes 3.2 m per floor. Neither test uses surveyed heights.

## 2–4 · Four-survey replay

80 fixed visual samples per survey, ambiguous labels excluded. FAU uses the published mesh at 64fd87b. Elsewhere the baseline uses mapped footprints and buffered ways. The two Ñuñoa flights overlap on the same day. These labels have been used before and the sites have different dates from Google. Pooling counts gives descriptive sample overlap, with no citywide accuracy claim.

|Survey|Roof IoU baseline / Google / union %|Paving IoU before / after %|Contrast wins|Shadow IoU before / after %|
|---|---|---|---|---|
|FAU|84.2 / 88.2 / 89.5|55.6 / 55.6|34/39|12.94 / 12.94|
|Salvador 2|31.6 / 35.0 / 47.6|19.0 / 30.4|137/357|14.18 / 21.85|
|Santo Domingo / Teatinos|58.1 / 47.5 / 67.4|31.8 / 29.2|610/1044|15.62 / 23.82|
|Sucre / Salvador|34.1 / 50.0 / 59.5|36.4 / 50.0|140/187|10.47 / 21.49|

**Roof evidence.** Union with Google presence recovers 24 roof hits and adds five false positives. Pooled IoU goes from 67/141 to 91/146. Native 3.2–5 cm line detection inside mapped roofs yields 2,139 graph edges after quarter-metre snapping and splitting. For segments ≥3 m compare grayscale contrast across the line with both parallel offsets 1 m away. This checks visibility on the same image. Seams and shadows also pass, so ridge type and pitch remain unknown.

**Shadow fit.** Approximate solar path from acquisition day at latitude −33.44°. Select hour angle on alternating 20 m blocks at 7 m height, then fit one common height per survey at that angle. Score the other blocks against the darkest quartile of exposed, non-green ground at 1 m. Results store angle in degrees, metres, training and test IoU. Selected heights are 7, 30, 40 and 40 m. Two hit the upper bound and two angles hit the lower bound. Missing footprints, trees, asphalt and unknown time confound this proxy.

**Street details.** Grow neutral connected surfaces ≤4 m beyond mapped hard ground. Pooled IoU rises from 34/92 to 40/96. Intersect additions with a 3.5–6.5 m road-centreline band and filter for elongated patches. The 197 sidewalk candidates depend on assumed road widths. The 243 bright narrow rectangles include vehicles. No curb or stripe labels exist for precision scoring.

## Reproduction

Use the [aerial environment and private reference](../aerial/VALIDATION.md) plus opencv-python-headless 5.1.0.95 and tifffile 2026.12.12. Place the four verified GeoTIFFs and ref.json in a scratch directory. Use the baseline district products from 64fd87b or the current build with the same ground and footprints. Keep caches and source images outside Git.

```sh
d=experiments/terrain/generated/centro
u=experiments/urban
python experiments/terrain/district.py
python experiments/aerial/sites.py "$work" "$d"
python "$u/fetch.py" "$work"
python "$u/heights.py" "$work"
diff data/centro/temporal.json "$work/temporal.json"
python "$u/validation.py" "$work"
python "$u/check.py" "$work" > "$work/results.json"
diff "$u/results.json" "$work/results.json"
python "$u/coverage.py" "$work"
node tests/district.mjs
node tests/walk.mjs
python tests/aerial.py
```

Graph and paint coordinates use east and south metres from the stored UTM upper left. Sidewalk WKT uses EPSG:32719. In v6after, white outlines mark mapped roofs, blue shows ground, coral adds Google presence, gold shows roof lines, green shows new paving and magenta marks bright candidates.
