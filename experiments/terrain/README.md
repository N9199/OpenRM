# Relieve · Mapocho terrain comparison

Use the [comparison page](./index.html) over HTTP. The default viewers keep the flat pilot. The terrain comparison opens near Suecia with the same camera in both engines. WebGL 2 is required for elevation. The link beside the terrain name returns to the comparison.

## Rebuild from an OpenRM checkout

Run from the repository root. The build checks six [input digests](evidence/SHA256SUMS). The Bevy build needs the [matching Rust and wasm-bindgen tools](../bevy/README.md).

```sh
uv run --with shapely==2.2.0 --with numpy==2.5.5 --with rasterio==1.5.2 --with pyproj==3.8.0 python experiments/terrain/build.py experiments/terrain/evidence
uv run --with numpy==2.5.5 python experiments/terrain/check.py
python3 tests/scene.py
bash experiments/bevy/build.sh
python3 -m http.server 8000 --bind 127.0.0.1
```

Open http://127.0.0.1:8000/experiments/terrain/. The optional compiler generates two meshes locally. Each triangle has 12 little-endian float32 values, three XYZ vertices in metres followed by one linear RGB triplet. The companion JSON records the release, triangle count and height texture dimension. The .heights file contains a row-major 301 × 301 little-endian float32 texture sampled every 5 m from the filtered land function, starting in the northwest. Each viewer interpolates the texture at footprint vertices and computes the median base and minimum wall depth in memory. Both viewers consume the same bytes. Heights are relative to a provisional local zero of 612 m. The default flat views do not request either surface.

## Evidence and interpretation

- Each 30 m grid is filtered by a 5 × 5 lower percentile (30th) and a 3 × 3 mean to reduce roof artifacts. The 15 m mesh cells are interpolation. The filters smooth real detail too. Building walls extend 0.6 m below the lowest sampled footprint vertex. Reported building heights remain relative to their base.
- The report station axis maps piecewise onto the scene river line through Los Leones, Suecia and Padre Letelier. Their centre stations in the scene are 721.11, 810.03 and 1024.55 m. Report stations are 124.70, 213.89 and 416.60 m. Figure 22 supplies the bed, Figures 29 and 35 the banks. Between each end anchor and the corresponding profile end the distance scale is 1:1. Outside each profile, the assumed fall is 12 m/km. This extension is approximate.
- Three roadway and girder profiles use the report's south, centre and north values. The two others use bank estimates. The river is cut into the ground with a 34 m top width and a 26 m bed. A 14 m wide water ribbon sits 0.35 m above the bed. Bridge widths, parapets, side slopes, road lifts, transitions to terrain within 60 m and deck approaches are schematic. Small gaps or intersections may remain at abutments and road edges. Water is illustrative. Do not use the model for engineering or flood analysis.
- The historical and raster heights are provisionally treated as comparable. Check the datum, way identities, bank locations and channel changes against original files. See the [backlog](../../BACKLOG.md) and [request drafts](requests-es.md).

## Credits and use

Decision, 27 December 2026. Publish the comparison for noncommercial viewing. Keep the [ODbL scene](../../data/costanera/scene.json), [raster crops](evidence/CC-BY/) and [historical profiles](evidence/Kimen-NC/) independent. The flat mode omits Kimen. Treat unindexed triangles and the height texture as display output under the [OSMF produced work guidance](https://osmfoundation.org/wiki/Licence/Community_Guidelines/Produced_Work_-_Guideline). This is a project interpretation. Reassess before exporting GIS features or a combined database. The Kimen conditions apply to its adaptations. They do not restrict reuse of the independent OSM and CC BY inputs. Retain credits and links when sharing.

* © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL. Scene 2026-12-25.
* MOP, DOH and Instituto Nacional de Hidráulica, Modelación Hidráulica Numérica en 2D y 3D para el Proyecto Mapocho Pedaleable, Región Metropolitana (2017), [Kimen 25855](https://repositoriodirplan.mop.gob.cl/biblioteca/handle/20.500.12140/25855). Table 3 and Figures 22, 29 and 35 adapted for [noncommercial use with attribution](https://repositoriodirplan.mop.gob.cl/condiciones-de-uso/).
* Ho and Hengl (2025), [GEDTM30 v1.2](https://doi.org/10.5069/G9BV7DT1) and Agência Nacional de Águas e Saneamento Básico (2025), [ANADEM](https://doi.org/10.5069/G9736P4G). Distributed by OpenTopography under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Cropped, filtered, resampled and blended with channel profiles.

## Layer selection

In either WebGL viewer, open **Capas**. Choose one elevation hypothesis (flat, GEDTM30 or ANADEM). Two coincident meshes would hide each other where the estimates disagree. The channel cut belongs to the ground. Hiding water reveals the bed. Hiding bridge structures leaves the approach grading in place.

The compiler records sequential [kind, triangle count] ranges in display order. Both viewers filter these before upload. Visibility reduces submitted geometry, with the full selected terrain buffer still transferred. Flat views filter the scene directly. Applying changes reloads the page so Bevy can rebuild its single batch. The URL retains the terrain and hidden groups. Same-tab session storage carries the camera across that reload when available. The original observations and the local height overrides remain unchanged.
