# OpenRM · Relieve

[Foundation review](docs/foundation.md) · [Depth and disclosure benchmark](experiments/depth/TRANSFER.md)

[Compare Mapocho terrain on mobile](https://n9199.github.io/OpenRM/experiments/terrain/) · [Sources and noncommercial conditions](experiments/terrain/README.md) · [Backlog](BACKLOG.md)

An open, 1:1 model of the Región Metropolitana de Santiago, Chile. **Relieve** is the working name. Our first 1.5 km square spans Los Leones, Costanera and Tobalaba.

The goal is to let someone explore a street, inspect the source of a building height, contribute a correction and revisit the earlier model. Keep evidence, interpretation and rendering separate so each can evolve independently.

[Explore Santiago Centro](https://n9199.github.io/OpenRM/?area=centro) · [Foundational review, sources and limitations](docs/centro.md). Switch between the two Three.js areas with **Capas → Sector**. Centro covers Santa Lucía, Lastarria, Bellas Artes, Baquedano and part of Bellavista.

## First area

The simulation uses metres in EPSG:32719. The local origin is 350670 E, 6301153 N. The core extends 500 m in each direction, with a 250 m context band. This is a research model. OpenStreetMap records describe the map at a particular date and procedural details are illustrative.

## Data attribution

© [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) via [Geofabrik](https://download.geofabrik.de/south-america/chile.html), under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). The code license is pending a maintainer decision.

![Relieve seen from the southwest, with the Mapocho and Gran Torre Costanera](docs/panorama.jpg)

## Explore

[Walk from Suecia · Three.js](https://n9199.github.io/OpenRM/?terrain=GEDTM30&walk=1) · [Walk from Suecia · Bevy](https://n9199.github.io/OpenRM/experiments/bevy/?terrain=GEDTM30&walk=1) · [2024 archive](https://n9199.github.io/OpenRM/?snapshot=2024) · [Pilot guide and release decisions](docs/pilot.md)

[Open Relieve](https://n9199.github.io/OpenRM/) · [Gran Torre Costanera](https://n9199.github.io/OpenRM/#way=1179710949) · [Deployment history](https://github.com/N9199/OpenRM/actions/workflows/pages.yml)

GitHub Actions checks the source scene and deploys the static viewer after relevant changes on main. The [Bevy experiment](https://n9199.github.io/OpenRM/experiments/bevy/) loads separately, so visiting the main map incurs no WebAssembly download. See the [build instructions](experiments/bevy/). See [the comparison](docs/bevy.md).

Serve the repository at its root for the flat 2026 viewer. [Prepare the optional terrain, archived scene and source lookups](docs/pilot.md#reproduce-locally) for the full experiment.

```sh
python3 -m http.server 8000 --bind 127.0.0.1
```

Open [the panorama](http://127.0.0.1:8000/) or [Gran Torre Costanera](http://127.0.0.1:8000/#way=1179710949). The deployment workflow stages the site under a project subpath. By default the viewer loads index.html, viewer/, vendor/ and data/costanera/scene.json. Keep relative paths intact.

* Inspect [Tobalaba A from above](https://n9199.github.io/OpenRM/?terrain=GEDTM30&view=tobalaba&poi=none), [walk the entrance](https://n9199.github.io/OpenRM/?terrain=GEDTM30&walk=1569689111&poi=bus,metro,street) or [see Canal San Carlos meet the Mapocho](https://n9199.github.io/OpenRM/?terrain=GEDTM30&view=canal&poi=none). The lane alignment and channel profile are experimental.
* [Climb the Costanera stairs](https://n9199.github.io/OpenRM/?terrain=GEDTM30&walk=159710317) or [inspect bus stops and Metro entrances](https://n9199.github.io/OpenRM/?terrain=GEDTM30&poi=bus,metro). Transit layers start enabled in the 2026 Three.js viewer. [Try Metro Tobalaba C](https://n9199.github.io/OpenRM/?terrain=GEDTM30&walk=985856806) or [review the datasets](docs/datasets.md). See [the evaluation](docs/pilot.md#evaluation--27-december-2026) for source comparisons and limitations.
* Use **Capas** in either WebGL viewer to pick a terrain and toggle buildings, streets, pedestrian ways, parks, water and bridges. Apply reloads the scene. The URL includes the layer choices.
* In Three.js, drag with the left mouse button or one finger to look around from the current position. Alt + left-drag orbits the target. Right-drag or hold WASD to pan, and scroll or pinch to zoom. Hold Q to rise or E to descend in normal mode. Three.js adjusts pan speed with zoom and keeps diagonal travel at the same speed. The four Spanish presets work in the WebGL 2 view and its simpler 2D fallback.
* Select **Fuente de alturas** to see the difference between OSM heights, estimated storey heights, defaults and personal scenarios. Click a building to inspect its way. Copy the page URL to share the selection. The OSM link opens the current way, which can differ from this snapshot.
* **Aplicar** saves a local test height for this release. **Restaurar** removes it for the selected way. **Exportar** downloads all current overrides as JSON in metres keyed by OSM way ID. A shared URL does not carry these values.
* **Proponer una corrección** opens a draft issue on GitHub. Please include the place, date, method and evidence. Submission is manual. Issues are public. The project has no automatic ingest or field verification.

Read the [design review, alternatives, experiments and limitations](docs/design.md), then the [executable identity model and selector examples](core/README.md). Use **Caminar** to explore modeled surfaces and **Ficha** to select evidence. The walking simulation tests geometry only. It cannot establish safe or legal pedestrian access.

## Reproduce the pilot

Python 3.11+ with SQLite is sufficient for the core checks. Run from the repository root.

```sh
(cd core && python3 prepare.py && python3 -m unittest && python3 bounded.py)
python3 tests/scene.py
python3 pipelines/measure.py
```

For the optional ASP cross-checks see [core/README.md](core/README.md). For a browser check use a Playwright Chromium installation or set CHROMIUM to your own compatible executable.

```sh
uv run --with playwright python -m playwright install chromium
uv run --with playwright python tests/browser.py
```

The release includes source geometries, a journal, an archived subset of street and park ways, and a disposable scene. To rebuild only the scene, use the following commands.

```sh
uv run --with shapely==2.2.0 python pipelines/scene.py
python3 tests/scene.py
git diff --exit-code -- data/costanera/scene.json
```

For full extraction, supply the Geofabrik Chile PBF corresponding to 261225.osm.pbf in [the checksum list](core/walk.sha256). A newer file requires changing release labels in the scripts and checking the schema, tower exception and test expectations. These scripts are pinned to one release.

```sh
PBF=/absolute/path/to/261225.osm.pbf
grep 261225 core/walk.sha256 | cut -d' ' -f1 | awk -v f="$PBF" '{print $1 "  " f}' | sha256sum -c - || exit 1
(
  set -e
  cd pipelines
  uv run --with osmium==4.4.0 --with pyproj==3.8.0 python extract.py "$PBF"
  uv run --with shapely==2.2.0 --with pyproj==3.8.0 python seed.py
  mv buildings.geojson costanera.geojson costanera.jsonl ../data/costanera/
  uv run --with shapely==2.2.0 python scene.py ways.ndjson
)
python3 tests/scene.py
```

The extractor retains a regional candidate set for the earlier site comparison. The seed selects valid closed ways with a centroid in the pilot. The seed also writes sites.geojson as a scratch file. Surface geometry is clipped to the context square. The compiler joins height observations from the journal to names and parts from GeoJSON. Source evidence is preserved when rendering assumptions change.

## Data contract

* [Boundary](data/costanera/costanera.geojson) and [source ways](data/costanera/buildings.geojson) use longitude and latitude. The [journal](data/costanera/costanera.jsonl) uses projected metres and observations in integer millimetres or counts. Load it with `cd core && python3 rm.py pilot.db load ../data/costanera/costanera.jsonl` using a new database.
* Scene v1 stores buildings as [way ID, name, height in mm or null, levels or null, open exterior ring, part flag]. Ground entries are [class, coordinates, way ID]. Coordinates are integer decimetres east and south of the origin. Height is up in metres in Three.js. The compact file is a rendering cache. Never use it to reconstruct the evidence.
* OSM and derived databases are offered under ODbL 1.0. Earlier [building fixtures](core/footprints.json) also include [Google Open Buildings](https://sites.research.google/open-buildings/) under its ODbL option. Three.js r180 and OrbitControls are under [MIT](vendor/THREE-LICENSE). The controls import uses the local module. No rights in third-party material are conveyed by a future code license.
