# FAU revision 3 · Roofs and ground

27 December 2026 · [Live campus](https://n9199.github.io/OpenRM/?area=centro&view=fau&terrain=GEDTM30) · [Automatic results](surface-results.json) · [Elevation requests in Spanish](access-es.md)

## What changed

Use the public revision at d35dc59 for comparison. It already includes the forecourt, west apron and vegetation patches. Two more display decisions reference the 4 November 2022 FAU image, the archived map and an exact [interpretation](../../data/centro/fau-surfaces.json). Review events bind the interpretation by digest. A changed ring or stale decision fails the build. The two decisions can be withdrawn separately. No private field data enters this process.

**Roofs.** The image supports light and reddish finishes on seven wings or buildings. The valid survey covers 35% to 100% of their inset plan areas. Colours are a palette based on visual review, with the source medians retained. The model extends the finish and longitudinal form across each selected building, including portions outside the flight. The hip, end treatment and rise of at most 1.6 m above the original flat top are illustrative. No measured elevation or floor count changed. Four edge proposals add 72.8 m² of horizontal eave projection. Limit them to 0.8 m, require contact with the owner and exclude existing footprints. Overhang, camera parallax and map displacement remain competing explanations. Keep walls and collisions fixed.

The [compiler](../terrain/roof_forms.py) intersects roof planes with the existing disjoint owner cells. A cap replaces the corresponding flat triangles only when its owner wins height selection and the aerial layer is visible. Disabling the layer restores the original roof plan. Selection and evidence colouring retain priority. Open courtyards remain open.

**Ground.** Trace reviewable connections around bright patches and the visible edges of planting strips. The compiler excludes mapped walls with a 20 cm margin, prior forecourt, streets, paths, water-related holes and previously assigned pieces. The result adds 283.3 m² of path and edge strips, 184.3 m² of paving, 202.1 m² of yard and 502.2 m² of planting interpretation. These 2D areas are model changes. A shaded strip may be hard ground under tree cover. A court may be private. No new route, entrance, legal access, stair direction or collision follows from a colour patch. Camera and movement logic are unchanged.

After rebuilding, only shell.json, GEDTM30.bin and GEDTM30.json changed among ten Centro products. With both reviews withdrawn, all ten matched the previous release byte for byte. A subsequent active build also reproduced all ten new files.

## Evidence and limits

The [sampling script](sites.py) selects 80 valid quarter-metre grid cells per mosaic using fixed seeds. I read the 8 m crops without prediction overlays before scoring. [Labels](surface-labels.json) use r for visible roof, p for visible hard ground, o for other and ? for unresolved. Of 320 locations, 274 were classified. This is a single-reader visual check. The Ñuñoa scenes overlap and include motion and stitching artifacts. Treat them as one area observed twice. There are no independent site elevations or surveyed wall positions.

| FAU projected geometry | Before | Reviewed revision |
|---|---:|---:|
| Roof hits / 17 visually labelled | 16 | 16 |
| Roof false hits | 2 | 2 |
| Roof IoU | 84.2% | 84.2% |
| Hard ground hits / 17 visually labelled | 13 | 15 |
| Hard ground false hits | 7 | 9 |
| Hard ground IoU | 54.2% | 57.7% |

The [published comparison](delta.py) scores projected surface and roof area at the sampled positions, including surfaces occluded by vegetation. The sample did not establish better roof alignment. It cannot test 3D shape or material. The mixed result supports keeping the intervention reversible.

## Automatic proposals before review

The [extractor](surfaces.py) compares colour near mapped edges with the nearest visible interior seed, allows up to 2 m of edge growth and suppresses apparent canopy. It proposes connected low-chroma hard ground within 10 m of a mapped hard surface. Other bright regions remain separate patio candidates. This is a visibility model. Removing a canopy-covered path in the public model would conflate the ground with what is visible from above. The reviewed geometry therefore retains existing ground and adds a manually traced subset with source candidate references. No validation-survey changes were published.

| Survey | Readable | Visible roof IoU | Visible hard ground IoU |
|---|---:|---:|---:|
| FAU development | 69 | 84.2 → 94.4% | 54.2 → 72.2% |
| Ñuñoa Salvador 2 | 70 | 31.6 → 36.8% | 19.0 → 28.0% |
| Santo Domingo / Teatinos | 64 | 58.1 → 62.8% | 31.8 → 33.3% |
| Sucre / Salvador | 71 | 34.1 → 35.7% | 36.4 → 39.3% |

For FAU the baseline uses the previous compiled ground mesh and building rings. For the other surveys use the same dated OSM reference as [revision 2](VALIDATION.md), with 2.3 m paths and 7 m streets. IoU is hits divided by hits plus false positives plus misses. Stored score arrays follow that order with percentage IoU last. The Sucre test gained three pavement hits and six false positives. Missing buildings can be mistaken for paving. Road widths, vertical occlusion and map age remain confounders.

## Reproduction

Use the pinned environment and private reference extract from [revision 2](VALIDATION.md). Build the baseline in a separate checkout at d35dc59 using the geography build action. Keep both source images and generated crops outside the repository. From the current repository root set **work** to the private survey directory with ref.json and the four TIFF files, and **previous** to the baseline generated Centro directory. The automatic candidate indices are tied to the pinned software versions.

```sh
a=experiments/aerial
python "$a/sites.py" "$work" "$previous"
python "$a/surfaces.py" "$work" > "$work/scores.json"
diff "$a/surface-results.json" "$work/scores.json"
python "$a/trace.py" "$work" "$previous" > "$work/traces.json"
diff data/centro/fau-surfaces.json "$work/traces.json"
python tests/aerial.py
python experiments/terrain/district.py
node tests/district.mjs
node tests/walk.mjs
python "$a/delta.py" "$work" experiments/terrain/generated/centro
python "$a/access.py" "$work"
```

For the rollback check use a disposable checkout. Append one event to data/centro/fau-surface-review.jsonl per active decision with a fresh id, action withdraw, target equal to that decision ID and the same digest. Recompile and compare the directory with the previous build. Preserve the original event history.

Imagery adapted from Open Imagery Network contributors via OpenAerialMap, CC BY 4.0. © OpenStreetMap contributors, ODbL. The archive inquiry pack contains two WGS84 KMZ polygons and four drafts. No messages were sent. The [SAF catalogue](https://www.saf.cl/preguntas/) lists a separate 2020 UltraCam survey. Confirm local tile coverage, calibration, costs and derivative rights before importing any product.
