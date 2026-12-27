# Pilot dataset review · 27 December 2026

[Metro Tobalaba C](https://n9199.github.io/OpenRM/?terrain=GEDTM30&walk=985856806) · [Street detail](https://n9199.github.io/OpenRM/?terrain=GEDTM30&poi=bus,metro,street) · [Published file digests](https://n9199.github.io/OpenRM/data/manifest.json)

The strongest joins use stable source IDs and shared nodes. Keep the dates and geometries of other observations separate. The biggest remaining risks are heights matched to the wrong roof and pedestrians entering solid geometry at changes of level.

## What reaches the viewer

| Source | Processing and use | Remaining uncertainty |
|---|---|---|
| [OSM via Geofabrik](https://download.geofabrik.de/south-america/chile.html), 2024-01-01 and 2026-12-25 | Project to UTM 19S, origin 350670 E, 6301153 N. Local +x east, +z south. The compact scene uses decimetres. Transit, street and navigation use metres. The 2024 scene stays flat. | 1,360 building way IDs occur in both releases. 73 changed height or level fields. A shared ID does not establish unchanged geometry. |
| OSM buildings and parts | 1,555 records. 176 explicit heights, 575 additional floor counts × 3.2 m, 804 defaults at 7 m. Reviewed corrections and local trials have separate precedence. Three.js builds a roof and wall envelope. Navigation uses source footprints. | A visible doorway cannot be inferred from a solid footprint. A height field is not a survey certification. |
| OSM streets, parks, water and paths | Dated way geometry becomes strips and polygons. The terrain builder cuts openings for reviewed stairways. Ground colors and lift offsets are presentation choices. | Strips can overlap. Widths and kerb heights need field evidence. |
| [GEDTM30 and ANADEM](../experiments/terrain/README.md) | Alternative filtered 30 m sources, interpolated onto a 5 m grid, used separately for foundations and walking. Local vertical zero is provisionally 612 m. | Across the two processed grids, absolute differences are 0.85 m median, 2.59 m at p95 and 7.50 m maximum. Differences are not accuracy estimates. Both share river adjustments. |
| [Kimen 2017](https://repositoriodirplan.mop.gob.cl/biblioteca/handle/20.500.12140/25855) | Digitized channel profiles and three matched bridge grades, blended into both terrain products. Two other road decks use inferred grades. | Historical alignment, datum and crossing identity need review. Keep attribution and noncommercial conditions with these products. |
| OSM transit nodes | Three.js loads 41 bus and 17 Metro symbols by default in 2026. Tap to inspect. Capas toggles each type. Overhead symbols use source coordinates and draw above roofs. Walking limits symbols to 115 m and respects depth. | Icons may overlap. A symbol can indicate an indoor entrance. It is not a guarantee of access. |
| [DTPM GTFS, 2026-12-26](https://www.dtpm.cl/descargas/gtfs/GTFS_20261226.zip) | Comparison only. 38 of 41 stop references match a positioned ID. Median separation 9.3 m, maximum 67 m. 14 feed entrances versus 17 OSM nodes. | Nearest points can represent different entrances. Two Los Leones records pick the same candidate. No GTFS coordinates replace mapped points. |
| OSM street observations | Optional Three.js instances show 903 trees, 60 benches and 28 lamps. Their shapes, orientation and dimensions are illustrative. No collision solids. | Ten more tree points fall inside footprints and are retained only in source data. 313 crossings, 161 traffic signals and 135 kerbs remain observations pending geometry and direction checks. Two kerbs lie inside buildings. |
| Corrections and history | Reviewed events replay during packaging. Per-browser edits stay local. Dated pedestrian matches are suggestions. | Do not transfer an earlier tag automatically or interpret a proposal as confirmation. |

The build fingerprints each product, and the terrain cache includes the transit input because stair openings now depend on it. Street details load only when enabled. The experimental Bevy build shares terrain and navigation but does not display the Three.js point layers. See [source credits and conditions](../experiments/terrain/README.md#credits-and-use). OSM extracts are © OpenStreetMap contributors, ODbL 1.0.

## Metro connections

Eight stairways have a subway entrance node at an endpoint. Four outdoor flights connect to below-grade OSM ways. The others intersect solid building footprints. The interpretation is explicitly limited to this reviewed set.

| Start | Stair way | Direction evidence |
|---|---:|---|
| [Tobalaba A](https://n9199.github.io/OpenRM/?terrain=GEDTM30&walk=1569689111) | 1569689111 | Surface footway 1569689112 to tunnel 1569553015 |
| [Tobalaba C](https://n9199.github.io/OpenRM/?terrain=GEDTM30&walk=985856806) | 985856806 | Surface footway 1569689110 to tunnel 1569553013 |
| [Tobalaba D](https://n9199.github.io/OpenRM/?terrain=GEDTM30&walk=1569689113) | 1569689113 | Crossing 583952075 to tunnel 1569553015 |
| [Los Leones A](https://n9199.github.io/OpenRM/?terrain=GEDTM30&walk=1167248715) | 1167248715 | Paseo Las Palmas to corridor 1167248714. Follow the bend. |

The cut follows the mapped line. Width is 2.3 m and drop is 45% of length capped at 3.2 m. Treads are illustrative. Navigation uses a continuous slope, side clearance and a closed end. The walking symbol is offset from the node onto the end wall or the approach wall before the bend at Los Leones. No station interiors were inferred. The four wall endpoints deliberately fail exact-node placement. Five other Metro nodes and three bus points remain unsupported, as in the [earlier test](pilot.md#evaluation--27-december-2026). Avoid automatically moving any of these markers.

## Building height experiments

* [Microsoft Global ML Building Footprints](https://github.com/microsoft/GlobalMLBuildingFootprints), Chile [tile 210231031](https://minedbuildings.z5.web.core.windows.net/global-buildings/2026-02-03/global-buildings.geojsonl/RegionName=Chile/quadkey=210231031/part-00158-4feead82-d499-422b-94cb-c036c212127a.c000.csv.gz). Of 1,189 polygons whose first vertex falls in the pilot, none has a positive height. No import.
* [GlobalBuildingAtlas LoD1](https://huggingface.co/datasets/zhu-xlab/GBA.LoD1), [southamerica/w075_s30_w070_s35](https://huggingface.co/datasets/zhu-xlab/GBA.LoD1/resolve/main/LoD1/southamerica/w075_s30_w070_s35.json). Offline comparison only. Retain the [authors’ noncommercial restrictions and attribution](https://github.com/zhu-xlab/GlobalBuildingAtlas#license-notice). No Atlas rows ship.

The Atlas screen decodes the location code in Google-derived keys, then requires one code per footprint, one containing footprint per code, at least 1 m interior clearance and a positive estimate. Of 2,452 code centres in the square, 1,049 OSM records contain at least one. The filter leaves 677 candidates, including 399 defaults, 270 floor-based estimates and eight explicit heights. Median absolute difference for the eight is 4.0 m. The six under 20 m differ by 2.34 m at the median. The other two differ by 78.3 m at the median. This small sample cannot validate transfer to other roofs. Test footprint overlap, acquisition date, roof versus part and independent high-rise controls before applying values.

## Reproduction

Use the pinned Chile PBF from the [README](../README.md) and the generated terrain products. The two external tile checks take the downloaded files above and verify their SHA-256 values. Street rows store node ID, version, tag pair, x and z. Re-run from the repository root.

```sh
uv run --with osmium==4.4.0 --with pyproj==3.8.0 python pipelines/transit.py "$PBF" /tmp/street.json > /tmp/transit.json
cmp /tmp/street.json data/costanera/street.json
cmp /tmp/transit.json data/costanera/transit.json
uv run --with numpy==2.5.5 --with shapely==2.2.0 python pipelines/audit_integration.py
uv run --with pyproj==3.8.0 python pipelines/check_heights.py "$MS_TILE"
uv run --with pyproj==3.8.0 --with shapely==2.2.0 --with openlocationcode==1.0.1 python pipelines/atlas.py "$GBA_TILE"
node tests/walk.mjs
node tests/access.mjs
```
