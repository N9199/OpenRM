# Local scan experiment · 28 December 2026

Open [the scanner](https://n9199.github.io/OpenRM/?scan=1) directly in Safari. The route bypasses the district viewers. Start with a static exterior without bystanders. Choose 720p, Auto and Cámara. Stop before sharing diagnostics. Abrir video replays a local file at normal speed. A cloud-backed picker may first download a file through the operating system.

## Decision

Keep the main thread responsible for playback, sampling and UI. Send one downsampled RGBA frame at a time to a dedicated worker. Drop samples while busy to bound latency. The maximum side is 256 pixels. A previous grayscale pyramid, up to 144 tracked patches and up to five groups of 80 line candidates are sufficient for this experiment. Never build a video archive.

* Observations are transient video pixels and optional short-lived gyro integrals and event counts. The scanner does not request audio or geolocation. A browser stream supplies processed images. Sensor timing and camera calibration remain unknown.
* Interpretation uses a structure tensor to find corners, three-level pyramidal Lucas–Kanade tracking with 5 × 5 patches, median velocity initialization and subpixel reverse matching. Green means a pairwise match, amber means a seed. Repeated texture, moving objects, low contrast and rapid motion can fool or starve the tracker.
* Select an initial view with eight occupied cells. Subsequent selections require at least six tracked cells, eight occupied cells, half a second and cumulative median displacement of 4% of the short side. Extract long lines only on selections. Expire the oldest group after five. A new view can be a rotation. Cells measure spatial distribution in the current image. Neither statistic establishes parallax, scene completeness or accuracy.
* No poses, world geometry or evidence records are committed. Overlay and suggestions consume transient results. The viewer and public datasets stay independent.

## Evidence informing the design

[3DCapture](https://openaccess.thecvf.com/content_cvpr_2016_workshops/w14/papers/Muratov_3DCapture_3D_Reconstruction_CVPR_2016_paper.pdf) separates smartphone tracking from reconstruction. Here the incremental work includes a small local cloud and bounded candidate lines. A later geometric stage should validate associations against withheld views before updating a model.

[VINS-Mono](https://arxiv.org/abs/1708.03852) jointly optimizes visual and inertial measurements. Availability of browser motion events alone gives no evidence of synchronized sensor clocks, usable biases or metric scale. The optional gyro prior is experimental. Test timing, sign and calibration before trusting it.

[SCONE](https://arxiv.org/abs/2208.10449) plans views using expected surface coverage gain. We lack the required spatial visibility estimates. Use conservative framing prompts and compare sideways movement with pure rotation before recommending a next viewpoint.

[Feature inversion](https://arxiv.org/abs/1904.03303) motivates treating intermediate features as sensitive. After local modules load, a page policy denies network connections and limits workers and media to blobs. No app storage, upload, telemetry or automatic sharing. Stop, end of video and page exit release tracks and buffers, revoke object URLs and terminate the worker. This is lifecycle cleanup, with no guarantee of physical erasure. Aggregate statistics stay visible until cleared. The static host receives ordinary page requests and can replace the client. For a hostile code distributor use an independently verified offline copy on a trusted origin. Disconnecting after loading reduces exposure but cannot authenticate code.

## Repeatable checks

Run from the repository root. Keep media and output outside the repository. Use local, network-isolated tools with private inputs.

```sh
node tests/live.mjs
ffmpeg -loglevel error -i "$CLIP" -vf scale=256:192 -pix_fmt rgba -f rawvideo - | node tests/live-replay.mjs 256 192 30
python tests/live_browser.py
python tests/live_browser.py "$BROWSER_COMPATIBLE_CLIP"
```

The second command assumes a 4:3 landscape 30 fps source. Adjust dimensions and rate for other clips. It paces the original frames through the tracking function and excludes reader and UI costs from per-frame timings. The Playwright test uses Chromium, a fake camera and intercepted local assets. Set CHROMIUM to override the browser executable. The test puts the context offline before capture, checks track release, scrolling and clearing, then optionally plays local clips. For Chromium without HEVC, use a local VP9 copy with audio and metadata stripped. Compare callback counts with the source frame count as first and last frames may be missed.

The UI reports actual video dimensions, negotiated camera rate when available, callback gaps and busy skips separately. The fallback uses animation callbacks and cannot observe presentation gaps. Sampling latency spans canvas read through worker response, excluding decode and overlay. Startup latency is separate. Percentiles use up to 300 subsequent samples. Live camera callbacks advance even with frozen media timestamps. A one-second callback gap triggers animation sampling with a rate cap. Samples in that mode can repeat images and cannot establish camera FPS. Initial and recent medians cover 30 samples each. WebGPU and WASM probes check availability. The tracker runs on JavaScript.

## Handset validation backlog

1. On iPhone Safari, test 480p, 720p and 1080p separately. Record negotiated dimensions, analyzed rate, initial and final medians, p95 and skips after 60 seconds each. Test dim light, a fixed view, rotation and lateral translation from safe positions.
2. Check separate motion permission acceptance and denial, camera denial, manual stop, lock, app switch, orientation changes and resumption with a fresh tap. Confirm the OS camera indicator turns off. Replay a local HEVC video. Share only aggregate text if desired.
3. Repeat on Android Chrome with a midrange and a high-end device. Compare thermal slowdown over several minutes, dropped callbacks, camera selection, sensor availability, WebGPU and fallback behavior. Keep private media local.
4. Validate correspondence persistence, rotation rejection and baseline quality against held-out views before treating any coverage as reconstructed surface area.

## Experimental short-baseline pose and depth · 29 December 2026

Select 15 Hz for a battery-conscious trial or 30 Hz for comparison with the previous scanner. This limits worker submissions independently of camera rate. A sample skipped by the limiter counts separately from a busy worker. Power savings have not been measured. The separate startup number includes first-frame work. P50, P95 and P99 use nearest ranks over at most 300 subsequent samples. P99 is unstable on short captures.

Each tracked patch keeps a local identity across consecutive forward and reverse matches. A reference window lasts up to 1.3 seconds and resets below eight shared tracks. A small-angle pinhole fit with a provisional focal length (default 0.9 times the larger dimension) compares rotation with a lateral-motion hypothesis. Optional integrated rotation rates constrain the fit on the rear camera. Sample gaps or screen rotation invalidate the prior. Sensor timestamps and camera frames have no hardware synchronization here. Accelerometer readings are never integrated for distance.

After compensating rotation, horizontal disparity supplies inverse depth in arbitrary baseline units. Reject insufficient spread, vertical reprojection error, low parallax and inconsistent signs. Visual-only estimates require depth variation. Align depth scales by median ratio between two candidate fits sharing an anchor and require six consistent points. Blue ring radius encodes relative proximity in that group. The count of groups indicates local progress. It does not measure surface completeness or unique landmarks across windows. No metric dimensions, global localization, persistent point cloud or general six-degree-of-freedom mapping. Moving foreground, incorrect calibration, repeating patterns and fast motion can still create false matches. Repeated estimates share observations and provide no independent ground truth.

### Reproduction

- Run `node tests/relative.mjs` for noise-free two-plane correspondences with left and right motion and a rotation control. This isolates the pose solver from feature extraction. Check estimated relative depth ratio against the known 2:1 target.
- Run the raw replay above for pose state counts and processing latency. Compare against revision 526e762 using the same input and percentile convention. For browser tests choose SCAN_RATE=15 or SCAN_RATE=30. Keep file paths private and use a trusted local copy.
- Pipe the same raw bytes to `python tests/kernels.py` for a software WebGPU comparison using Chromium and Playwright. The phone button uses synthetic data. The benchmark compares RGBA conversion to one 32-bit luminance per pixel, with transfers and readback. It checks every output against JS. Five warmups precede timing. Very short samples may fall below browser clock resolution. Rebuild the embedded WASM using wat2wasm on tests/gray.wat and base64 encode the output.
- Timing the kernel alone cannot establish total scanner throughput or energy consumption. JS remains the tracking implementation. Gyro trajectories and local geometry are discarded when the session ends. The camera-free kernel test never uses a preceding capture.

## Failure diagnosis and adaptive acquisition

Auto requests up to 60 Hz. The negotiated camera rate, callback delivery and actual throughput can all differ. Every 15 results the worker round-trip latency at the 12th of 15 sorted samples informs a new submission limit, reserving about 18% of a frame interval. The controller targets 6 or 9 geometry evaluations per second after adaptation, initially 8. Fixed-rate modes request a 30 Hz camera. Worker tasks remain sequential with no backlog. Busy frames are skipped even if they would otherwise qualify. Geometry and keyframe line extraction still occupy the same worker. Test high-refresh capture in good light and compare against Low Power Mode. No energy saving or sustained handset rate is established.

Diagnóstico 3D groups counters by unit. Each geometric evaluation ends at one gate. Early exits include waiting, lost correspondences, an expired anchor, degenerate fit, low motion and rotation. Later exits include angular limits, baseline, gyro disagreement, insufficient inliers, spread, depth variation, repeat support and failed scale alignment. The separate point counts record attempted correspondences at the triangulation stage. Eligible points can still fail group checks. Repeated observations across windows can refer to the same physical object. Tracking losses count forward flow failure, reverse inconsistency and competition for the same cell. Only aggregates appear in the diagnostics.

For tentative calibration, each keyframe supplies up to 36 long lines. Two disjoint vanishing direction groups with at least four lines each yield one focal candidate under an orthogonal-world assumption. Require three similar votes within seven candidates. Votes are correlated and may reflect spurious architectural directions. Gyro readings constrain rotation separately. Neither the fitted focal length nor depth is ground truth. Keep this independent from source records.

Run node tests/sequence.mjs for deterministic textured planes at 30 and 60 samples per second, with static, pure yaw and lateral controls. These are generated frames with synthetic time, not a hardware speed test. The 24 reporting zones are coarser than the 144 feature cells. Multiple opportunities per zone raise occupancy even when per-feature accuracy does not improve.

The benchmark button uses synthetic frames. It times the entire tracker with JS, SIMD or WebGPU luminance input and reports average flow and feature time per frame plus pose time per evaluation. Features include keyframe line extraction when scheduled. All three use shared JS flow and geometry. The offline kernel harness accepts the same frame sizes as before. Backend order, shader compilation, timer precision, warmup and CPU contention can affect comparisons. Avoid attributing changes in shared JS stages to acceleration without further controls.
