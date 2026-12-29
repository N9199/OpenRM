# Local scan experiment · 28 December 2026

Open [the scanner](https://n9199.github.io/OpenRM/?scan=1) directly in Safari. The route bypasses the district viewers. Start with a static exterior without bystanders. Choose 720p and Cámara. Stop before sharing diagnostics. Abrir video replays a local file at normal speed. A cloud-backed picker may first download a file through the operating system.

## Decision

Keep the main thread responsible for playback, sampling and UI. Send one downsampled RGBA frame at a time to a dedicated worker. Drop samples while busy to bound latency. The maximum side is 256 pixels. A previous grayscale image, up to 24 tracked patches and up to five groups of 80 line candidates are sufficient for this experiment. Never build a video archive.

* Observations are transient video pixels and optional counts of sensor events containing readings. The scanner does not request audio or geolocation. A browser stream supplies processed images. Sensor timing and camera calibration remain unknown.
* Interpretation uses a structure tensor to find corners, a 5 × 5 patch with ±7 pixel search and reverse matching, then a median motion consistency check. Green means a pairwise match, amber means a seed. Repeated texture, moving objects, low contrast and rapid motion can fool or starve the tracker.
* Select an initial view with eight occupied cells. Subsequent selections require at least six tracked cells, eight occupied cells, half a second and cumulative median displacement of 4% of the short side. Extract long lines only on selections. Expire the oldest group after five. A new view can be a rotation. Cells measure spatial distribution in the current image. Neither statistic establishes parallax, scene completeness or accuracy.
* No poses, world geometry or evidence records are committed. Overlay and suggestions consume transient results. The viewer and public datasets stay independent.

## Evidence informing the design

[3DCapture](https://openaccess.thecvf.com/content_cvpr_2016_workshops/w14/papers/Muratov_3DCapture_3D_Reconstruction_CVPR_2016_paper.pdf) separates smartphone tracking from reconstruction. Here the incremental work ends with a bounded set of candidate lines. A later geometric stage should validate associations against withheld views before updating a model.

[VINS-Mono](https://arxiv.org/abs/1708.03852) jointly optimizes visual and inertial measurements. Availability of browser motion events alone gives no evidence of synchronized sensor clocks, usable biases or metric scale. Test timing and calibration before attempting fusion.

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
