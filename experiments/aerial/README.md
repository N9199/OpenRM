# From raster evidence to review · 27 December 2026

[Revision 3 · Roof forms, connected surfaces and access requests](SURFACES.md)

[Revision 2 · Reviewed changes, three validation surveys and reproducibility](VALIDATION.md)

Run at repository root after generating Centro. Imagery stays outside the public build.
Use Python 3.12 with numpy 2.5.5, rasterio 1.5.2, scipy 1.18.1 and shapely 2.2.0.

```sh
curl -fL https://oin-hotosm-temp.s3.amazonaws.com/643e96582155f000054634fe/0/643e96582155f000054634ff.tif -o /tmp/fau.tif
python experiments/aerial/fau.py /tmp/fau.tif >/tmp/fau.json
diff data/centro/fau.json /tmp/fau.json
python experiments/aerial/check.py /tmp/fau.tif
python experiments/aerial/season.py /tmp/openrm-s2 >/tmp/december.geojson
diff experiments/aerial/december.geojson /tmp/december.geojson
```

## What enters the scene

Adapted from [FAU 2022](https://api.openaerialmap.org/meta/643e96a12155f00005463500), Open Imagery Network contributors via OpenAerialMap, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The pinned 3107 × 2916 raster has 13,620 m² of valid coverage at about 5 cm spacing. Preserve its mask. Transform EPSG:32719 into metres east and south of the Centro origin. Pixel size does not establish positional accuracy. The flight covers the campus and south park edge. It cannot validate Metro stairs or the Lira crossing.

Use the reviewed pavement outline and greenness peaks as a separate display layer. Exclude mapped surfaces and nearby footprints from new paving. Filter peaks near mapped trees, paths and buildings. The 15 remaining patches can merge or split crowns. Their heights, trunks and radii are symbolic. Roof displacement, parked vehicles and shadows preclude automatic footprint changes. Keep the OSM archive and collision model intact.

Within the hand-selected envelope, 1,212 of 1,843 roughly metre-sized cells are predominantly neutral, moderately bright pixels. Existing paved triangles cover 28 of these and 19 other cells. With the overlay they cover 1,158 and 623 respectively. This is an in-sample colour agreement check. Shadows, vehicles and non-paving materials confound it. The increase of 1,737.2 m² measures modelled surface only. No survey accuracy is implied.

## Regional sources

[OpenAerialMap query](https://api.openaerialmap.org/meta?bbox=-70.66,-33.46,-70.58,-33.40&limit=100) returned 12 SECTRA and four UAV records. Intersecting bounding boxes overstate valid coverage. The [SECTRA catalogue](https://www.sectra.gob.cl/info-territorial/region-metropolitana-de-santiago/) describes 2012 Gran Santiago at 16 cm in UTM 19S, available in ECW blocks. The [9 May tile](https://api.openaerialmap.org/meta/59e62b923d6412ef7220a1a7) was sampled at the FAU footprint. The approach and parallel roofs are visible but shadows and canopy obscure the forecourt. No SECTRA pixels or derivatives were added to the build. OpenAerialMap lists CC BY 4.0. Direct SECTRA redistribution conditions remain unverified. The [IDE Chile catalogue](https://www.ide.cl/productos-y-servicios/herramientas/) is a discovery route. No newer citywide survey with verified reuse conditions was confirmed in this pass.

## Temporal review only

[Review points](december.geojson) contain modified Copernicus Sentinel data 2022, 2025 via [Earth Search](https://earth-search.aws.element84.com/v1/collections/sentinel-2-l2a). Four dated L2A items in tile 19HCC have earthsearch:boa_offset_applied true. Do not subtract a second offset. Use 10 m red and NIR with nearest 20 m SCL classes 4–6, excluding nodata across all dates. The tile misses the northern 140 m of Centro. Of 37,200 cells tested, 36,696 passed. For 191 cells every December 2025 NDVI differs from every December 2022 value in one direction by over 0.20. Keep four-connected groups of at least four cells, recording a representative member as a point and per-scene median NDVI. Nine decreases and four increases survive. Irrigation, phenology, alignment and shadow can all affect the signal. No automated physical change or construction claim follows. Clear the local .npy cache to resample.
