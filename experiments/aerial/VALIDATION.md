# FAU revision 2 · 27 December 2026

[Open the campus](https://n9199.github.io/OpenRM/?area=centro&view=fau&terrain=GEDTM30) · [Source manifest](sources.json) · [Automatic results](validation.json) · [Public review events](../../data/centro/fau-review.jsonl)

## Decision and scope

Use the previous deployed build at 3eccabb as the baseline, including its 15 symbolic canopy markers and forecourt. Keep the original FAU interpretation intact. Review a second interpretation against the same 4 November 2022 mosaic. Publish two reversible display changes. No sensor evidence supports new camera heights, obstacles, stair descents or public access rights. Preserve the previous terrain, OSM sources and navigation. This is one narrow aerial adapter. It does not promote private field exports.

The west apron was traced manually. Clipping it against existing geometry increases inferred paving from 1,737.2 to 2,054.6 m². This measures added model area only. Of 155 candidate patches I withheld 37 after inspecting their placement, including centres over modelled forecourt paving. Display the remaining 118 as symbolic vegetation volumes. They add 3,038 m² of projected cover on the 25 cm analysis grid. Several disks may describe a single crown. No tree count, height, trunk or species is inferred.

The build verifies source, origin, archive and a digest of the complete interpretation before replay. Each accepted kind requires explicit display scope and credit. Review conflicts, stale IDs and unknown withdrawals fail. A withdrawal targets an accepted decision by ID, leaving the dated interpretation intact. Replaying withdrawals of both decisions in a separate build restored all ten baseline Centro products byte for byte. The accepted build changed only street.json, GEDTM30.json and GEDTM30.bin. Navigation, height grid and source scene stayed identical.

## How much improved?

Model the existing OSM tree markers as disks using the renderer radius formula. Add the old aerial markers only for FAU. Compare their projected footprints against a colour mask using valid pixels at 25 cm. Raster area differs slightly from native imagery due to resampling and edge exclusion. This measures agreement with a signal used by the extractor. It cannot establish absolute survey accuracy.

| FAU | Precision | Recall | Intersection / union |
|---|---:|---:|---:|
| Previous model | 87.72% | 16.91% | 16.52% |
| All proposals | 82.63% | 80.77% | 69.05% |
| Reviewed model | 84.14% | 67.92% | 60.21% |

The review sacrifices green coverage near uncertain boundaries. Precision still drops by 3.58 percentage points relative to the baseline. Disks include shadows and paving. The 3D renderer uses faceted meshes, so projected circle coverage is an approximation.

### Separate visual check

I read 48 uniformly sampled valid locations per mosaic using 6 m image crops with no prediction overlay. A positive indicates visible vegetation at the centre. Ambiguous, smeared and heavily shadowed points are excluded. These are single-reader experimental labels from the same photos, collected after fitting. They are separate from the small convenience probes in controls.json. The latter were selected by eye before scoring, with no randomisation.

| Site | Clear vegetation hit before → after | False hits after / clear negatives | Uncertain | Automatic green IoU before → after |
|---|---:|---:|---:|---:|
| FAU | 3 → 11 of 17 | 2 / 27 | 4 | 16.52 → 69.05% |
| Ñuñoa Salvador 2 | 0 → 3 of 10 | 0 / 26 | 12 | 0 → 39.22% |
| Santo Domingo / Teatinos | 0 → 1 of 3 | 0 / 42 | 3 | 0 → 39.99% |
| Sucre / Salvador | 0 → 7 of 8 | 2 / 33 | 7 | 0.12 → 51.23% |

Visual scores use reviewed FAU and unreviewed validation proposals. Baseline false hits were zero in these samples. All three validation surveys use the same fixed extractor and a local OSM comparison, outside the deployed scene. The 171, 47 and 237 candidate patches stay offline. Both Ñuñoa surveys overlap and share a capture date. Treat this as two additional places. Santo Domingo provides little evidence about sensitivity with just three positive samples.

## Extraction, registration and time

[Survey code](survey.py) proposes circular vegetation patches from local colour density, a 65% support floor and a 47% incremental support floor. The private comparison extract uses nearby OSM ways and simple widths. Separate local rasters capture bright pavement, neutral patches on road and path corridors, roof colour inside mapped buildings, and dense contrast inside mapped stairs. These are overlapping review cues. They cannot independently discover missing roads or establish stair direction. At FAU those channels supported approximately 2,997, 662, 132, 2,103 and 9.5 m² respectively. None writes collision or building geometry.

All imagery uses UTM 19S. Fit a translation over ±6 m on alternating 20 m squares, scoring correlations separately on the other squares. Reject boundary fits, scores ≤0.45 or gains ≤0.025. Correlation is a dimensionless consistency diagnostic. A shift describes where to sample the reference relative to the candidate. No public coordinates were moved. Comparing OSM roof outlines with image contrast failed the gate at all four sites. Roof displacement, occlusion, age and incomplete maps remain plausible causes.

| Reference | Target | Correlation before → after | Result |
|---|---|---:|---|
| 2012 SECTRA | FAU | .376 → .382 | Reject |
| 2012 SECTRA | Ñuñoa Salvador 2 | .396 → .468 | Review only |
| 2012 SECTRA | Santo Domingo | .205 → .290 | Reject |
| 2012 SECTRA | Sucre / Salvador | .377 → .459 | Review only |
| Ñuñoa Salvador 2 | Sucre / Salvador | .612 → .666 | Sample 1.25 m east and 0.50 m north |

The 2012 frames are from April and May. Comparing their green fraction to spring or summer imagery conflates season, colour processing and actual change. The two aligned Ñuñoa comparisons flagged 52 / 2,797.7 and 123.9 / 5,216.8 m² respectively of lower / higher green fraction under a 35 percentage point threshold in 10 m windows. Adjacent windows overlap. Ignore unregistered differences. No temporal changes were promoted. None of 133 valid Sentinel pixel centres inside FAU passed the existing December 2022 vs 2025 NDVI test. This does not rule out smaller changes.

## Storage and disclosure

Compare the same automatic FAU patch projection in a survey-local frame, with an agreed grid and anchor. A 25 cm packed bitmap takes 45,256 bytes or 5,777 with zlib. The 155 disk parameters take 780 bytes or 604 compressed and recover that projection exactly. Rounding parameters to metres gives 91.06% overlap and 520 compressed bytes. A metre bitmap retains 91.68% for 968 compressed bytes. The reviewed 118 disks take 595 raw bytes. The separate polygon codec uses a five-byte header. At 25 cm the original forecourt takes 41 bytes at 99.964% IoU and the apron takes 45 bytes at 100%. These coordinates were traced on a regular grid. Agreement with the trace says nothing about its location accuracy.

Only the experimental geometry payload is counted. Production uses JSON with provenance. Local offsets omit absolute coordinates, but a known anchor or a distinctive pattern can reveal location. No personal data or raw photographs were sent to a reconstruction service. The receiver here is a local codec round trip. The [separate privacy experiment](../depth/TRANSFER.md) tests linked submissions.

## Reproduce

Use the original 25 December Chile extract matching [the SHA-256 manifest](../../core/walk.sha256) and a private work directory. From the repository root with Python 3.12, use the [aerial dependencies](README.md) plus osmium 4.4.0, pyproj 3.8.0 and Pillow 13.0.0 for optional spot inspection. The source manifest pins four OpenAerialMap surveys and two historical SECTRA tiles. A missing upstream file requires the matching private copy.

```sh
work=$(mktemp -d)
a=experiments/aerial
python - "$work" <<'PY'
import json,pathlib,sys,urllib.request
for key,row in json.load(open("experiments/aerial/sources.json")).items():
    urllib.request.urlretrieve(row["url"],pathlib.Path(sys.argv[1])/(key+".tif"))
PY
python "$a/reference.py" /path/to/261225.osm.pbf > "$work/ref.json"
python "$a/survey.py" "$work" > "$work/validation.json"
diff "$a/validation.json" "$work/validation.json"
python "$a/interpret.py" "$work/patches.json" > "$work/fau-v2.json"
diff data/centro/fau-v2.json "$work/fau-v2.json"
python "$a/season.py" "$work/s2" > "$work/december.geojson"
python "$a/review_metrics.py" "$work" "$work/s2"
python "$a/spotcheck.py" "$work" --inspect
python "$a/vector.py"
python tests/aerial.py
```

Review floating point and compression differences before accepting any baseline update. Keep derived masks, source mosaics and inspection crops private. Run the [geography build](../../.github/actions/build-data/action.yml) for the rendering and walking checks.

## Elevation acquisition

The strongest lead remains the [Providencia–SAF agreement, product list](https://firma.providencia.cl/dsign/temp/0001526046.PDF). It specifies 7 cm imagery, 28 cm multispectral data, a calibrated LAS cloud, both terrain and surface GeoTIFFs and a flight index. Obtain the coverage polygon, datum, point classification and permission for derivatives. The footprint cannot be assumed to cover FAU in Santiago. [SAF](https://www.saf.cl/productos/lidar/) describes LiDAR products. [MINVU](https://ide.minvu.cl/pages/visores) and [IDE Chile](https://www.ide.cl/productos-y-servicios/herramientas/geoportal/) are catalogue routes. [SECTRA](https://www.sectra.gob.cl/info-territorial/region-metropolitana-de-santiago/) lists the historical mosaic. [FAU](https://fau.uchile.cl/extension/formacion-permanente/cursos/curso-de-vuelo-fotogrametria-y-modelos-3d-con-dron) has a photogrammetry programme. I could not verify downloadable original overlapping photographs, an open point cloud or a paired elevation product for this campus. No external request was sent.

FAU adaptations credit Open Imagery Network contributors via OpenAerialMap, CC BY 4.0. OSM data © OpenStreetMap contributors, ODbL. Contains modified Copernicus Sentinel data 2022, 2025. No SECTRA pixels are in the viewer.
