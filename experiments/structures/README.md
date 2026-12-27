# San Borja · missing buildings and overhead structures

27 December 2026. [Hospital links](https://n9199.github.io/OpenRM/?area=centro&terrain=GEDTM30&view=borjasur) · [Central walks](https://n9199.github.io/OpenRM/?area=centro&terrain=GEDTM30&view=sanborja). Compare 241cc7c with edc6e3e. Study window 630 × 680 m, local x −390 to 240 and southward z 315 to 995, including adjacent blocks. Use EPSG:32719 (347720+x,6299180−z).

## Model decision

Keep roof observations, enclosure, overhead support and permission to travel independent. Retain the 25 December OSM snapshot. The [reviewed forms](../terrain/structures.py) pin source versions and generate display meshes only. Two U-shaped footway bridge traces south of the main complex formerly drew ribbons on the ground. Way 972319897 wraps a narrow span, 972319895 wraps one arm and traces the other. Fill the return edges and use a 2.8 m wide stem for the latter. Relative layers 1 and 2 are mapped. The 3.6 m and 6.1 m rises are placeholders. No surveyed floor ties, doors or public access are known. The main San Borja ramps, walks and Jaime Eyzaguirre underpass retain their existing interpretation.

Seven building=roof outlines now have thin slabs at an illustrative 3.5 m rise. No walls, posts or implied passage. The canopy beside Universidad Católica is not evidence of an elevator. Clip display surfaces against modeled bodies. The number of solid building records stays at 4,299. Terrain heights and routes are identical. The two obsolete ribbon widths disappeared and river span vertex order changed with zero symmetric difference. Ground traversal tests under both links pass. Use these camera pairs (eye and target, metres) for matching views.

| View | Eye | Target |
|---|---|---|
| Hospital | 45,39,932 | 69,11,913 |
| Both links | 24,155,904 | 24,4,902 |
| Metro canopy | −217,34,434 | −239,13,406 |
| Main walks control | −181,85,550 | −123,14,481 |

## Gap review

[Screen](screen.py) considers Google Open Buildings v3 polygons of at least 12 m², confidence ≥0.799, centroid in window and at most 20% area inside existing bodies. Thresholds are exploratory. Of 53 proposals, 40 lack corroboration, 10 need route or aspect review, two overlap mapped canopies and one passes all checks. None proves a missing enclosed building. Detection confidence cannot resolve date, base position or clearance.

* The 64.5 m² and 185.9 m² detections at ways 736414392 and 447744084 overlap known canopies. The latter also intersects two streets.
* Two 459 and 277 m² candidates near the central walkways intersect streets. A 92 m² patch near x −148, z 489 could fill a courtyard. Keep these gaps open pending oblique views.
* A 799 m² elongated detection at x 95.5, z 826.2 agrees with Microsoft at IoU 0.457. It overlaps existing buildings by 19.8% and appears offset from a long wing in the older SECTRA 2012 view.
* First field check near −33.444594, −70.636604. Google 47RFH947+5968, 466.2 m², score 0.8409, Microsoft IoU 0.466, zero modeled overlap. The older SECTRA sheet 8 is inconclusive here. Check street frontage, visible supports and any through route before accepting walls. Footprint products may share imagery or displacement errors.

## Can geometry distinguish a passage?

[Withhold the class tag](geometry.py) on complete Centro ways inside the 2 km square. On known bridge or building-passage candidates, classify by length inside mapped solid footprints. At least 65% suggests passage, at most 15% bridge. This restricted choice excludes ordinary streets. A bridge above a building or an offset polygon can defeat it.

| OSM reference | Bridge | Passage | Abstain |
|---|---:|---:|---:|
| bridge=yes | 30 | 1 | 1 |
| tunnel=building_passage | 3 | 7 | 0 |

11 of 12 local bridge centroids resolve correctly and one abstains. No building-passage positives in this local subset. A separate polygon screen flags widths below 3 m, aspect above 4 or a route extending ≥2 m through the inset interior. It flags 35/58 roof-only ways and 210/4,116 other building ways. The 23 missed canopies rule out automatic enclosure. OSM tags are proxy labels and the polygon test cannot establish whether a person can walk underneath.

## Drone transfer

[Fixed point labels](../aerial/surface-labels.json), 274 readable of 320. Visible roof IoU in percent. [Checks](checks.txt) give counts in TP, FP, FN, IoU order and proposed area in m² beyond baseline inside valid imagery. FAU uses the existing projected bodies and other sites use the reference OSM roof mask. This measures the effect of adding gap proposals separately from earlier roof-edge experiments. No uncontrolled footprint import enters the viewer.

| Mosaic | Baseline | All gaps | Screened | Strict |
|---|---:|---:|---:|---:|
| FAU | 84.2 | 84.2 | 84.2 | 84.2 |
| Ñuñoa Salvador 2 | 31.6 | 48.7 | 48.7 | 38.5 |
| Santo Domingo / Teatinos | 58.1 | 62.8 | 58.1 | 58.1 |
| Sucre / Salvador | 34.1 | 56.1 | 53.7 | 34.1 |

Screened excludes narrow or elongated shapes and route intersections over 1 m. Strict also requires ≥25 m², <5% modeled overlap and Microsoft IoU ≥0.45. The 97 screened proposals across validation images add 15 true roof hits and one false hit. Strict retains 20 proposals and adds three hits and one false hit. Repeated Ñuñoa coverage means these are observations across two external places. The reference extract lacks detailed route tags. FAU contributes no new gap and stops short of the central links. No drone check establishes wall continuity, deck height or passage class.

## Reproduce

Use the [aerial environment, four private mosaics and ref.json](../aerial/VALIDATION.md) with Shapely 2.1 and the [site preparation](../aerial/SURFACES.md). Keep work outside the repository. From the root with work set to that directory run

~~~sh
set -eo pipefail
a=experiments/structures
python experiments/terrain/district.py
node tests/district.mjs
node tests/walk.mjs
python experiments/aerial/sites.py "$work" experiments/terrain/generated/centro
curl -fsSL https://storage.googleapis.com/open-buildings-data/v3/polygons_s2_level_4_gzip/967_buildings.csv.gz |
  gzip -dc | LC_ALL=C awk -F, 'NR==1|| ($1>=-33.456 && $1<=-33.430 && $2>=-70.661 && $2<=-70.614)' > "$work/google.csv"
url=$(grep 'Microsoft Global ML' docs/datasets.md | grep -o 'https://minedbuildings[^)]*' | head -1)
curl -fsSL "$url" -o "$work/ms.gz"
python "$a/extract.py" "$work/google.csv" "$work/ms.gz" > "$work/struct.json"
sha256sum "$work/struct.json"
python "$a/screen.py" "$work"
python "$a/validate.py" "$work" > "$work/checks.txt"
python "$a/geometry.py" >> "$work/checks.txt"
diff "$a/checks.txt" "$work/checks.txt"
~~~

Private subset SHA256 5941b5cec4fda7a185dd3c76eb3d34b6a5d75649b16983bda08134a270e6adc7. Source credits [Google Open Buildings v3](https://sites.research.google/gr/open-buildings/) CC BY 4.0, [Microsoft Global ML Building Footprints](https://github.com/microsoft/GlobalMLBuildingFootprints), © OpenStreetMap contributors ODbL, Open Imagery Network contributors via OpenAerialMap CC BY 4.0, GEDTM30 CC BY 4.0. Historical SECTRA used for local inspection only.
