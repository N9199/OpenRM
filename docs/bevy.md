# Bevy for Relieve

26 December 2026 • [experiment](../experiments/bevy) • [production viewer](https://n9199.github.io/OpenRM/)

Keep the map and evidence inspector on the current static path. Evaluate Bevy as an optional street-scale experience that starts when someone chooses to walk or simulate. A user opening a shared building link should reach its evidence without downloading an engine.

## The boundary tested

The [browser adapter](../experiments/bevy/index.html) fetches scene v1, imports the same visibility and height policies as the existing viewer and passes resolved rings, heights, provenance classes and street geometry to Rust. Each renderer uses metres relative to the same origin and a 44° vertical field of view. The experimental adapter makes one extra JSON round trip and drops IDs after applying the rules. This is fine for a rendering test. Restore the ID and release alongside each triangle interval before adding picking. Do not use a Bevy Entity, buffer offset or tile address as persistent geographic identity.

The [Rust module](../experiments/bevy/src/lib.rs) triangulates roofs, extrudes walls, lays down park and road shapes, batches vertex colours into a single unlit mesh and orbits a perspective camera. Orange means an assumed height, purple means levels and teal means a tagged height. This uses the baseline scene without personal overrides. The production viewer additionally supports picking, scenario editing, lighting changes and a fallback map. Those features were deliberately excluded from this test.

## Cold-start byte experiment

Both applications read exactly the same 289,080-byte scene v1 and the same 820-byte policy module. We compared one cold load with each requested file gzipped independently at level 9. Values include data and bindings. They exclude headers, TLS, caching and compilation. Reproduce with [build.sh](../experiments/bevy/build.sh) and [size.py](../experiments/bevy/size.py).

| Application | Raw bytes | Gzip bytes |
| --- | ---: | ---: |
| Production Three.js | 1,068,533 | 295,540 |
| Bevy release with names | 71,022,345 | 9,481,465 |
| Bevy release without names | 28,776,988 | 6,235,557 |

The smaller Bevy build still costs **21.1 times** the compressed startup bytes here. The WASM module alone accounts for 6,118,800 compressed bytes. One useful build change was removing the name section in wasm-bindgen. That saved 42,245,357 raw bytes and 3,245,908 gzip bytes with no change to the scene. Retain names in a separate debugging build if stack traces are needed.

Test conditions were Rust 1.101.0, Bevy 0.20.1, WebGL 2, wasm-bindgen 0.2.131, release opt-level s, no additional wasm-opt pass or fat link-time optimization. The library uses a subset of Bevy features. This figure is a measured configuration, not a lower bound. The next optimization test would compare fat LTO, one codegen unit, opt-level z, and a size pass in Binaryen separately. Track compile time, output, time to first frame and runtime speed. On slow connections the fixed engine cost matters more than further scene compression. Repeat visitors and a native install have different tradeoffs.

The local software-rendered Chromium test checks 1,542 display records, samples the centre of the scene and verifies that a 90° turn changes the image. It does not validate each triangle, measure FPS or establish device compatibility. The manual CI workflow is separate from deployment.

## Which work would the engine save?

| Capability | Evidence | What OpenRM still owns |
| --- | --- | --- |
| Orbit, zoom and fly | Bevy ships [pan/orbit](https://bevy.org/examples/camera/pan-orbit-camera-minimal/) and [free camera](https://github.com/bevyengine/bevy/blob/v0.20.1/examples/camera/free_camera_controller.rs) examples. The former uses picking and an input adapter. | Touch gestures, a comfortable eye height, an accessible alternative to pointer lock and collision boundaries. The experiment uses a simple angle input. |
| Selecting a surface | [Mesh picking](https://github.com/bevyengine/bevy/blob/v0.20.1/examples/picking/mesh_picking.rs) is opt-in. [RayMeshHit](https://docs.rs/bevy/0.20.1/bevy/picking/mesh_picking/ray_cast/struct.RayMeshHit.html) exposes a triangle index. | Map triangle intervals back to dated records. Keep CPU geometry for mesh raycasts or supply separate pick proxies. The test releases CPU mesh data after extraction. |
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
