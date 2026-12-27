# Bevy for Relieve

26 December 2026 • [experiment](../experiments/bevy) • [production viewer](https://n9199.github.io/OpenRM/)

Keep the map and evidence inspector on the current static path. Evaluate Bevy as an optional street-scale experience that starts when someone chooses to walk or simulate. A user opening a shared building link should reach its evidence without downloading an engine.

## The boundary tested

The [browser adapter](../experiments/bevy/index.html) fetches scene v1, imports the same visibility and height policies as the existing viewer and passes resolved rings, heights, provenance classes and street geometry to Rust. Each renderer uses metres relative to the same origin and a 44° vertical field of view. The adapter keeps the ordered source rows for the loaded release. A tap casts a ray through the camera against a CPU copy of the roof and wall triangles. The nearest hit indexes those rows only for the current session. Shared links use the OSM way ID, as in the main viewer.

The [Rust module](../experiments/bevy/src/lib.rs) triangulates roofs, extrudes walls, lays down park and road shapes and batches vertex colours into a single unlit mesh. Orange means an assumed height, purple means levels and teal means a tagged height. Browser pointer events feed [camera math in Rust](../experiments/bevy/src/camera.rs). The four presets, orbit, pinch, ground pan and WASD match the main viewer. Scenario editing, local overrides and lighting changes remain specific to Three.js. Without WebGL 2 the Bevy page skips WASM and offers a rotating 2D map.

The byte measurements below predate touch controls and picking.

## Cold-start byte experiment

Both applications read exactly the same 289,080-byte scene v1 and the same 820-byte policy module. We compared one cold load with each requested file gzipped independently at level 9. Values include data and bindings. They exclude headers, TLS, caching and compilation. Reproduce with [build.sh](../experiments/bevy/build.sh) and [size.py](../experiments/bevy/size.py).

| Application | Raw bytes | Gzip bytes |
| --- | ---: | ---: |
| Production Three.js | 1,068,533 | 295,540 |
| Bevy release with names | 71,022,345 | 9,481,465 |
| Bevy release without names | 28,776,988 | 6,235,557 |

## Smaller WebAssembly builds

The historical baseline above is [14b2236](https://github.com/N9199/OpenRM/tree/14b2236e9745651e3478bb6180554b274c8d0d52/experiments/bevy). That release already had Cargo's size-oriented `s` setting, disabled Bevy defaults, stripped debug information and removed the WASM name section. The named `wasm-release` profile follows [Bevy 0.20.1's example](https://docs.rs/crate/bevy/0.20.1/source/Cargo.toml) with `z`, fat LTO and one codegen unit. These three settings were changed together. This experiment cannot attribute the effect to any one flag. [Cargo's profile reference](https://doc.rust-lang.org/cargo/reference/profiles.html#opt-level) explains the vectorization tradeoff. Rust 1.101.0 already reports panic abort on this target.

| Build | Module bytes | Module gzip | Module Brotli | Whole app gzip |
| --- | ---: | ---: | ---: | ---: |
| Original s | 28,381,305 | 6,118,800 | 4,336,973 | 6,235,557 |
| s + Binaryen Oz | 20,798,304 | 6,213,675 | 4,492,286 | 6,330,432 |
| s + function folding | 23,160,468 | 6,355,638 | 4,470,349 | 6,472,395 |
| wasm-release | 15,765,083 | 4,178,781 | 3,203,056 | 4,295,454 |
| wasm-release + Binaryen Oz | 13,545,216 | 4,143,060 | 3,183,999 | 4,259,733 |
| wasm-release, trimmed features | 14,840,359 | 3,878,377 | 2,962,349 | 3,994,876 |
| Trimmed + Binaryen Oz | 12,642,204 | 3,839,249 | 2,953,911 | 3,955,748 |

Gzip uses Python gzip level 9, Brotli uses Node zlib quality 9. These are local compression estimates. Brotli delivery would depend on the host. Whole app includes the generated JavaScript bindings, HTML, scene and policy module. Binaryen version 134.a ran after wasm-bindgen 0.2.131. The function folding run used `--duplicate-function-elimination --merge-similar-functions --reorder-functions`. Every variant in the table removed symbol names.

The smaller raw file sometimes compresses worse. On the original release, Binaryen saved 7.58 MB of uncompressed code but increased the gzip transfer by 94,875 bytes. With the new Rust profile and the original feature set it saved 35,721 gzip bytes. Retain the optional pass when profiling a particular deployment.

The new default is the trimmed wasm-release build. That cuts whole-app gzip by 35.9% without a Binaryen dependency. The final optional pass saves another 39,128 gzip bytes while reducing the raw module by 2,198,155 bytes. The original default_app group requested the logging and state plugins and automatic reflection registration, none of which this mesh viewer needs. The trimmed variant requests only the asynchronous executor and asset support from that group. The full-app feature restores it. Do not assume the same change is safe for a project that deserializes reflected scenes.

Both sampled 460 × 250 RGB crops matched the original pixel for pixel across all listed variants in Chromium with SwiftShader, before and after a 90° turn. This covers only those two views. No CPU or frame-time improvement is implied. Reproduce the builds using the [experiment instructions](../experiments/bevy/README.md).

The local software-rendered Chromium test checks 1,542 display records, samples the centre of the scene and verifies that a 90° turn changes the image. It does not validate each triangle, measure FPS or establish device compatibility. The manual CI workflow is separate from deployment.

## Which work would the engine save?

| Capability | Evidence | What OpenRM still owns |
| --- | --- | --- |
| Orbit, zoom and fly | Bevy ships [pan/orbit](https://bevy.org/examples/camera/pan-orbit-camera-minimal/) and [free camera](https://github.com/bevyengine/bevy/blob/v0.20.1/examples/camera/free_camera_controller.rs) examples. The former uses picking and an input adapter. | A comfortable eye height, an accessible alternative to pointer lock and collision boundaries for walking. |
| Selecting a surface | [Mesh picking](https://github.com/bevyengine/bevy/blob/v0.20.1/examples/picking/mesh_picking.rs) is opt-in. [RayMeshHit](https://docs.rs/bevy/0.20.1/bevy/picking/mesh_picking/ray_cast/struct.RayMeshHit.html) exposes a triangle index. | Measure memory and picking latency before extending the current linear scan to more tiles. |
| Distant city detail | [Visibility ranges](https://bevy.org/examples/3d-rendering/visibility-range/) select authored levels of detail. [AssetServer](https://docs.rs/bevy/0.20.1/bevy/asset/struct.AssetServer.html) handles asset loading. | Build coarse geometry, choose cell ownership, schedule requests, enforce a memory budget, invalidate stale revisions and prevent seams. Visibility alone saves no download bytes. |
| Materials, models and atmosphere | [glTF](https://bevy.org/examples/gltf/load-gltf/), lighting, [fog](https://github.com/bevyengine/bevy/blob/v0.20.1/examples/3d/atmospheric_fog.rs) and shaders can support repeated street furniture, animated doors or transit. | Asset provenance and reuse rights, measured geometry, deterministic placement and a switch that hides illustrative details. Keep analytical sunlight independent of art direction. |
| Movement and simulation | ECS and fixed-step systems fit pedestrians, signals and observations that change over time. [Avian](https://docs.rs/avian3d/latest/avian3d/) offers optional physics and move-and-slide utilities. | Validate plugin compatibility separately. Implement the desired controller, construct walkable surfaces, model bridge elevations, and distinguish blocked routes from unknown routes. |
| Scale and coordinates | Local transforms work for the pilot. [big_space](https://github.com/aevyrie/big_space) is a candidate if multi-origin scenes become necessary. | Keep source coordinates, reference frames and datums outside the renderer. First subtract cell origins in high precision. Avoid taking on a third-party plugin until a precision test fails. |

## Web constraints

[Bevy 0.20.1's browser instructions](https://docs.rs/crate/bevy/0.20.1/source/examples/README.md) describe two build modes. Enabling webgpu overrides webgl2. A WebGPU-only binary needs a compatible browser and adapter. The experiment targets WebGL 2. If future render features need WebGPU, select the binary before loading it and keep a graceful path for unsupported devices. Avoid adding a second binary to every visit.

The module is built with the Rust wasm32-unknown-unknown target and a matching wasm-bindgen CLI. The adapter uses relative URLs for project subpaths. It depends on neither a server-side application nor shared-memory browser threads. Loading, parsing, building geometry and compiling shaders can still block the first interactive frame. The current experiment allocates the entire scene and renders continuously. The production viewer redraws on demand. Compare idle power, resident memory, input latency and thermal throttling on real devices before changing the default.

## Next experiment worth funding

1. Choose a verified continuous route between an entrance and a crossing. Build collision surfaces from observed kerbs, ramps and bridge elevations. Leave unknown connections explicit. Use a free camera as a debugging aid.
2. Compare one batch per 250 m cell with one district-wide batch. Keep a table of triangle intervals for each cell. Test building selection across a tile boundary, then update one height while the camera moves. Assert that unrelated cells keep their digest and the selected source ID survives.
3. Compare the same path on both engines, using the same decorations and scripted motion. Record transfer bytes, time to first selectable building, p95 frame time, peak memory and idle GPU use. Test real iOS Safari, Android Chrome and a native build before claiming parity.
4. Promote Bevy when the walk or simulation solves a concrete problem for contributors or planners. Avoid maintaining two complete editors. Keep the evidence panel in HTML and send only selection, viewpoint and scenario changes across the boundary.

## Renderer packaging · 27 December 2026

[Separate releases and pinned promotion](pilot.md#build-and-release-decisions) now supersede the earlier integrated Pages build. The timings below refer to that earlier workflow.

The [shared action](../.github/actions/build-bevy/action.yml) uses two exact cache keys scoped to the runner OS and architecture. The renderer release and manual smoke workflows call it. Pages consumes a pinned prerelease. Keep the same locked build, size profile and browser tests. The cache is disposable.

| Change | Expected work with populated caches |
| --- | --- |
| Viewer JavaScript, HTML, CSS, scene, terrain, size report | Keep the existing renderer pin. A Pages run fetches the pair directly. |
| Rust source under experiments/bevy/src | Restore locked dependency outputs. Run Cargo and wasm-bindgen again. Fat LTO still runs. |
| Manifest, lockfile, Cargo configuration, build script, tool pins or action | Rebuild and populate both caches. |
| Missing or evicted entries | Rebuild the missing artifacts from the checkout. |

Keys use Git tree entries, including filenames and blob IDs. There is no fallback to an older module. If Rust begins embedding assets from outside src, add those inputs to the package digest. Include any new compiler flags in the action or its key. To force a refresh, delete the corresponding Actions cache entries. The job summary records SHA-256 for both files. Compare the fingerprints before comparing timings.

The size report reads current web files on both paths. It includes the shared layer controls for new measurements. Historical tables above retain their original inputs. Pages verifies the staged site and reuses unchanged terrain products.

### Initial measurements

GitHub-hosted ubuntu-24.04, one run per condition, rounded seconds. Elapsed time spans the first build job log entry through deploy job cleanup, including the gap between runners. It excludes time in the queue before the build starts. The Bevy column spans action setup through the start of Playwright installation. Cache uploads happen in post-job cleanup.

| Pages run | Bevy step | Elapsed |
| --- | ---: | ---: |
| [Before caching](https://github.com/N9199/OpenRM/actions/runs/52054623722) | 247 s | 299 s |
| [Populate empty caches](https://github.com/N9199/OpenRM/actions/runs/52055436935) | 259 s | 327 s |
| [Reuse web artifacts](https://github.com/N9199/OpenRM/actions/runs/52056001589) | 1.4 s | 55 s |

The second and third runs produced identical SHA-256 values for both web assets. The warm run changed the size report and workflow path filters. It restored 3,513,974 compressed bytes and skipped the 315,103,576-byte dependency cache. Mobile testing, including installation, took 24.5 s. These are observations of individual runs. The benefit for a Rust-only source change remains unmeasured.
