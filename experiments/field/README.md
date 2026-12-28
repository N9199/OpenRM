# First street survey replay · 27 December 2026

[Walk through GAM](https://n9199.github.io/OpenRM/?area=centro&walk=13) · [Court](https://n9199.github.io/OpenRM/?area=centro&walk=14) · [Stair](https://n9199.github.io/OpenRM/?area=centro&walk=15)

## Revision 2 · 27 December 2026

Compare d322dff with bd4c1a9. The observations and trial dimensions live in [field.json](../../data/centro/field.json). The original replay below records revision 1.

- **GAM.** The 9 May 2012 [SECTRA orthophoto](https://api.openaerialmap.org/meta/59e62b923d6412ef7220a1a7) shows roof continuity across the passage. Tower displacement and shadows limit interpretation. Daylight in the field views can come from the exit. Keep a continuous canopy above a walkable strip, with 18 m width and 8 m clearance as trial values. Check the current outline independently. Source [st8](../aerial/sources.json), Open Imagery Network contributors via OpenAerialMap, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- **San Borja.** Cut the overlapping slab back and split the southern approach into 11 and 9 risers with a 0.70 m landing. Way 1180651103 anchors the inferred continuation. The gate remains unassigned. A successful traversal tests connectivity only.
- **Court.** The photos establish a lower court with stepped banks. Remove overlying ground and use one level floor for rendering and walking. Four tiers over 3.2 m are provisional. Walking from (14,511) to (14,480) in local x,z now drops 2.45 m. At z = 502.94, 495.5 and 480 the former floor fell 0.65 m while the new floor holds at local y = 9.46 m. These are model differences, not surveyed elevations.
- **[Jaime Eyzaguirre](https://n9199.github.io/OpenRM/?area=centro&view=eyzaguirre).** Continue the bridge down way 1180651140 to the connecting path, clearing a wall fragment by the abutment. The old end stood about 3.3 m above the path.
- **[Victoria Subercaseaux](https://n9199.github.io/OpenRM/?area=centro&view=victoria).** Way 1181259104 connects to a road centerline. Trim the staircase at the estimated road edge while retaining the source graph. The modeled flight is 6.32 m shorter.

Rebuild with `python experiments/terrain/district.py`, then run `node tests/district.mjs`, `node tests/walk.mjs` and `python tests/aerial.py`. The private comparison uses matched horizontal camera positions. Walking height follows each build.

## Revision 1 · Original decision

Reuse the measured map coordinates of existing ways as anchors for manually reviewed observations. [Field interpretations](../../data/centro/field.json) store object classes separately from trial dimensions. The [compiler](../terrain/field.py) emits separate shell, surface and navigation products. The private inbox and relative point sets never write to the scene. No automated height or camera-pose solution passed a metric validation test.

At GAM, way 1364469727 and the observed sequence of ceiling, yellow markings and open sky support a covered entrance leading to a court. The 14 m width, 17 m cover, 5 m nominal clearance, 1.8 m roof allowance, four posts and gaps are hypotheses. The two wings remain solid. The raised cover is a local rendering fallback. Explicit heights and the optional Google comparison take precedence. No opening hours or public right of way are inferred.

San Borja has several plausible stair candidates. Apply solid side walls to two flights as a design trial. Leave the gate unassigned. Keep prior deck supports pending stronger alignment. For way 1180651120 the court, goals, backboards and red perimeter are visible. The lines, equipment positions and four wall openings are approximate. Wall and column collisions are provisional. Sports equipment is visual only.

## Repeatable controls

The Three.js runs at a9a062f and 3a42790 used the same local starts and destinations. The walk controller sampled the straight moves at up to 12 cm per collision step. A blocked controller stays behind even when it receives the same next waypoint. The comparison also contains separate matched free-camera views.

|Route|Earlier travel|Trial travel|Result|
|---|---:|---:|---|
|GAM|1.4 m|61.0 m|Crosses in either direction|
|South stairs|10.0 m|10.0 m|Landing retained|
|Court|31.0 m|31.0 m|Both openings clear|
|Diagonal by elevated deck|11.3 m|11.3 m|Stopped by building 579064350, keep for review|

These are horizontal displacements. The field test repeats 168 raw GPS placements at ground level, with 140 accepted before and 149 after. Two previously blocked positions near GAM remain blocked. The comparison removing the whole building would accept 151, including unsupported interior space. GPS uncertainty is typically 14 m. These fixes are correlated and helped inform review, so the result is a consistency check.

## Private replay

Use the original two archives outside Git. With the existing terrain environment add pillow-heif 1.9.0, Pillow 13.0.0, opencv-python-headless 5.1.0.95, SciPy 1.18.1, NumPy 2.5.5, pyproj 3.8.0 and Shapely 2.2.0. Use Node 24 and Python 3.12. These scripts are for this capture set only. They assume the same timestamp order, a 26 mm equivalent lens, EXIF true-north headings and GPS accuracy fields. Do not use the ordinal labels for unrelated archives.

```sh
python experiments/terrain/district.py
node tests/district.mjs
node tests/walk.mjs
python tests/field.py
python experiments/field/inbox.py "$first" "$second"
python experiments/field/replay.py "$first" "$second" | python experiments/field/summary.py
```

- The two archives contain 324 non-sidecar entries, 168 distinct by SHA-256. Each archive member is read by entry to avoid lookup ambiguity. The 19 manually annotated submissions carry 44 observations through the existing v2 schema. Two imports into one in-memory SQLite database give identical counts. Unresolved subjects keep a null map target.
- Among 93 selected pairs across 13 groups, 39 yielded poses after feature and cheirality checks. SIFT ratio 0.72, estimated intrinsics from the sensor diagonal, no distortion calibration. A robust rotation adjustment holds translation direction fixed. Median validation epipolar residual across pairs changed from 0.74 to 0.67 pixels. 24 pairs improved, three tied and 12 worsened at reported precision. The withheld fifth of matches is used for model selection. It is not an independent test set.
- Retain positive depth in both cameras, at least 2° parallax, and under 2 px reprojection error in each. A retrospective screen of at least 20 surviving points and validation median at most 1.5 px retains 17 pairs with 1,348 pair-local points. Counts can include repeated objects. Frames 30–31 have 1,057 matches and zero retained points. Frames 130–131 have 273 matches and 153 retained points. The reconstructions have independent unknown scales.
- The façade checks use rough image fractions, level ground, a 1.65 m eye height and an assumed vertical plane. Shift the camera over eight points on the EXIF uncertainty circle plus its origin, each with three headings. Frame 64 suggests 25.1 m against Google 46 m for way 157653211. The position lies inside another footprint. A distance-only perturbation spans 6.9–43.8 m. For frame 159, way 565884115 gives 9.8 m against 18 m with a 1.4–22.6 m sweep. Only 11 of 27 poses keep that candidate. These are sensitivity checks, not confidence intervals. No height changes.

Map data © OpenStreetMap contributors, ODbL. Experimental Google Open Buildings Temporal v1 estimates adapted under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). See [aerial trials](../urban/README.md).

## Offline camera graph · 28 December 2026

Decision: retain the phone capture unchanged. Optimize a separate horizontal camera layer in metres east and south and degrees clockwise from true north. No refined position writes to the public reconstruction. Keep image features, track order, graph edges, anchors and results private.

1. [pose_edges.py](pose_edges.py) accepts ordered local image paths, poses and elapsed seconds. It proposes relative yaw only for reciprocal SIFT matches with geometric support. Each output contains one-based frame IDs, signed yaw change, inliers, image coverage and median unit-bearing error. Parallax and rolling shutter can bias that yaw. Reject single repetitive patches. A failed match says little about physical separation.
2. [pose_graph.py](pose_graph.py) accepts raw N×3 poses, horizontal GPS errors and elapsed seconds. Use one-based frame numbers. Rotations are (i, j, change, sigma), directions are (i, j, baseline bearing relative to camera i, sigma), angles in degrees. Anchors are (i, pose, per-axis sigma). Landmarks are (initial XY, prior sigma in metres, observations) with observations (i, horizontal bearing offset, sigma). Configure meridian convergence and minimum landmark range for other sites. Returns poses and latent landmark XY. It does not solve height, roll or pitch.
3. Soft walking bounds, piecewise shared sensor offsets and robust residuals are trial priors. A gap of at least 45 seconds breaks the walking term. The default 3 m soft range discourages collapsing an uncertain landmark onto a camera in this outdoor survey. Time alone resolved all five apparent speeds over 3 m/s in this sample. Neither that count nor an in-sample reprojection score establishes absolute accuracy. The field trial used 168 frames and 46 relative yaw constraints. Some frames only have time and sensor support. Keep the local metric reconstruction separate until checked against independent scale.
4. Run `python tests/camera_graph.py` with NumPy and SciPy. Edge extraction additionally needs OpenCV. No images are needed for the synthetic tests.

## Local bundle review · 28 December 2026

Decision: keep relative 3D groups, manually associated features, map registration and walking geometry separate. A local transform with six free camera parameters does not establish metric scale. A candidate correction is never an automatic edit to a walking route.

- [Track candidates](track_candidates.py) uses one-based indices, ordered cameras, revisits within 42 m and 55 degrees, and optional reviewed groups. Provide an empty directory for private artifacts. Use pycolmap 4.2.1 with Pillow, a common camera per size and the 26 mm equivalent survey lens. Each omitted image must also be absent from any priors estimated from the images. Keep the database, sparse reconstructions, thumbnails and related files outside version control.
- [Local bundle](bundle.py) accepts world-to-camera matrices and groups of (zero-based camera A, camera B, matching pixels of shape N×2×2, two sets of focal length and principal point, pixel sigma). COLMAP supplies the initial multiview bundle. Local refinement eliminates pair points via closest rays and scores reprojections. The reference camera stays fixed and soft pose priors stabilize scale. Filter weak groups before interpreting measurements.
- [Architecture](architecture.py) projects repeated stair edges, façade points and withheld bearings. The façade transform uses local east, south, up, true heading, pitch and roll. The flight convention uses a centre line and a positive distance back from the first riser. Origins and scale differ by group. A landing or a gate in a nearby view does not establish a direct connection.
- Test with `python tests/local_bundle.py` and `python tests/camera_graph.py` using NumPy and SciPy. Real observations live in the private replay.

The trial examined 717 pairs from 168 frames. Independent local groups produced 2,226 tracks including 865 spanning nonconsecutive frames. Local registration and architectural fits retained 22 candidate poses. Excluding one hand-picked point at a time improved the rail and court checks but degraded the wider plaza check. Excluding an entire image exposed an unresolved large heading error in one of the three façade views. Camera separation and assumed phone height differed by about 21% in the shared stair fit. Keep the two scale scenarios and the previous geometry pending independent control.

### Automatic architectural evidence · 28 December 2026

[Feature extraction](features.py) operates locally on undistorted grayscale images or a pinhole approximation. Run `uv run --with numpy --with scipy --with opencv-python-headless tests/architectural_features.py`. Keep pixels, segments and private poses local. Store proposed matches separately from source picks and scene geometry.

1. Detect line segments with OpenCV LSD. Evaluate directions at the segment midpoint with a supplied intrinsic matrix, orthogonal world axes and a camera-to-world YXZ rotation in degrees. Convert true heading to grid yaw first.
2. Withhold every third 140 px vertical strip by midpoint. Freeze test labels at the nearest initial direction within 5°. Alternate training assignments and soft-L1 rotation fits. A mapped façade, prior pose and approximate crop are required. Jointly refit using existing controls in the private replay.
3. Intersect long horizontal candidates with a bounded vertical plane. Smooth heights with a 23 cm Gaussian and compare peaks across views within 30 cm. These modes can include trim, duplicate edges, clutter and errors from wall setbacks. Avoid assigning floor numbers from them.
4. For stairs and court banks sample nearby edges at supplied horizontal coordinates. Record unsupported samples as missing. Stair search uses a prior repeated-step projection. Stereo uses hand-selected neighborhoods with fixed camera matrices.

In three façade frames the final median mismatch fell from 1.50°, 0.47°, 1.44° to 0.48°, 0.41°, 0.34° across 152, 97 and 93 reserved segments respectively. Spatial splits can share physical features. Cross-view modes rose from two to eight, while median manual control error rose from 18.5 to 22.7 px. The close and distant stair views supported 10 and 6 rows at six or more of 21 samples. Worst bank reprojection increased from 0.64 to 2.32 px. Retain the earlier geometry and treat the new poses as proposals. The private replay contains image-specific masks, assumptions and cached evidence.

### Cross-view architecture and context · 28 December 2026

[Multiview](multiview.py) uses mutual SIFT ratio matches within caller-supplied masks. Project rays in east, south, up coordinates using grid yaw. Optimize both camera poses and signed offsets of parallel faces with a Cauchy loss, fixing a reference plane and regularizing against the input poses. Run `uv run --with numpy --with scipy --with opencv-python-headless tests/field_multiview.py`.

The private experiment screened 289 of 367 matches into the fit using approximate wall coordinates and mapped intervals. A second mapped projection had insufficient overlap. Withhold each third 115 px strip in turn. Median symmetric transfer fell from 16.32 px to 1.79 px for one plane and 1.74 px for two. The two-plane 90th percentile was worse at 4.99 versus 4.49 px. Offsets spanned 0.21–0.89 m across folds. The earlier absolute control residual increased from 22.7 to 36.0 px. Retain the previous registration. Correspondences have no automatic semantic labels.

For the partly occluded stairs, manual parapet and wall seam samples supplement stair rows. Solve the distant camera and separate cap and wall distances while preserving step dimensions, near pose and baseline. Four held-out cable and mesh samples give 2.56 → 0.81 px median vertical error against a comparison plane assumed at the last visible tread. The tiny sample and uncertain scale limit interpretation.

The stereo guard retains the original observations when a proposed replacement increases worst-view error, exceeds 1 px or fails positive depth. Two of five court changes survived. Keep rejected alternatives for review. This is a consistency check and cannot detect every wrong correspondence.

### Contextual plaza experiment · 28 December 2026

[Context geometry](context_geometry.py) checks planar correspondence proposals in both directions, extracts dark posts within supplied windows and masks projected samples behind finite foreground segments. Depth ordering is supplied per segment. It does not infer every occluder. [Joint flight fit](flight_context.py) estimates a regular stair profile, two post banks and a camera with soft orientation evidence. The two horizontal coordinates used to construct each projected line are a mathematical span, not measured ends. Use `uv run --with numpy --with scipy --with opencv-python-headless tests/field_context.py`.

Keep original picks, semantic associations, metric hypotheses, visibility decisions and renderer adoption separate. Record units, scale source and competing hypotheses. No automatic scene update. The private replay stores cached detections and the derived trial separately. Geographic checks use OpenRM Centro OSM features and compare a proposed registration against an alternate landmark.

- The lift produced 169 of 179 mutual candidates within 3 px on a shared plane. Transfer from lower to upper regions alone had median error 6.34 px. A cross-view identity is plausible while physical dimensions remain uncertain.
- Searching around twelve marked rows and six post regions excluded 41 samples by depth order. Right-side median vertical error changed from 1.16 to 0.80 px across 580 guided samples, with a remaining post disagreement near 30 px. Rows share image evidence. Treat these as internal consistency checks.
- The outdoor drop is about 1.9 m at 1.6 m eye height, spanning 1.46–2.39 m across a pitch and height sweep. Treating the mapped stair segment as the run implies 2.28 m. The GAM corner check retains roughly six degrees of error. Keep both scale hypotheses experimental and separate from any underground station depth.

### Local sparse survey · 28 December 2026

Open [the opt-in scanner](https://n9199.github.io/OpenRM/?survey=1) in a secure browser. Select one site per clean store. Process one photo or up to four, pause between files, reselect after reload. IndexedDB retains only the observations and a local SHA-256 deduplication key. Browser eviction can lose this cache. Clearing deletes all scanner records. Export is manual, includes all cached observations in digest order and omits keys, names, poses, time and images. Sparse outlines can identify a site. Keep the file private. No upload service.

Native orientation and decode can still consume full image memory. Input is capped at 48 MiB encoded. Downsample once to 640 px long side, release decoder, transfer RGBA to a worker and checkpoint one record per transaction. This trial needs only signed lines, dark spans, blue regions and optional equivalent focal length. No dense matching or model on the phone. On unsupported HEIC decoders use a local conversion. Failures can be retried by reselecting.

From the repository root run locally or in an authorized private environment:

```sh
uv run --with numpy experiments/field/automatic.py observations.json > hypotheses.json
python3 experiments/field/score.py hypotheses.json labels.json
uv run --with numpy tests/automatic.py
node tests/primitives.mjs
```

Each hypothesis references a zero-based export index. For example `{"rowY":{"0":[80,91,103]},"tolerance":2,"panelPairs":[[1,2]]}` scores vertical pixel midpoints and known view pairs after inference. The labels never enter reconstruction. Import surfaces and drawGroup from [surfaces.mjs](surfaces.mjs) and call drawGroup(THREE, group) per returned group. Keep separate coordinate systems. No scene patch or collision update.

The detector fits reciprocal square-root spacing of at least six sign-consistent edges. It infers two connected levels under a regular-flight assumption. A nearby screen is image adjacency only. The optional rise uses a floor vanishing point, a bottom seam, 1.6 m camera height and fallback 26 mm equivalent. Omit-one fits expose sensitivity. Tread width, wall extrusion, thickness and panel depth are display conventions. Reciprocal strip and vertical-edge matches propose a shared panel, without reading signage or proving function. Uprights are image-plane evidence only. No automatic occlusion order, load-bearing claim, ramp reconstruction, station depth or geographic placement.

Development replay, with hand-tuned detector rules and zero per-image annotations at inference: 18 full-resolution locally converted JPEGs. One plaza flight returned 11 of 12 previously guided rows within 2 px, median absolute error 0.28 px for matches. One known panel pair recovered. A separate flight was missed. Outdoor rise 1.83 m changed to 1.09 m through a different resize path. A wider 168-thumbnail check proposed four stair views and one panel pair. The same photos informed tuning, and the wider set lacks complete labels. These are regression observations, not survey accuracy. No private records in this repository.

### Constrained plaza replay · 28 December 2026

The scanner remains unchanged. [Assessment](constrained.py) uses line records alone for structural tests. Optional camera priors are a separate, private JSON list in export order. Each entry is null or [east metres, south metres, yaw degrees clockwise from north] in a common local plane. Use headings corrected to the local grid. The browser export has no pose keys. Skip poses unless record alignment is known. No automatic upload or geographic update.

Retain the frozen detector and its raw hypotheses. Require overlapping signed edges around dark spans and test paired short edges near treads separately. Neither test establishes function. For stairs fit vertical convergence and roll from long lines. Withhold metric display for missing cues, inconsistent orientations or sensitive floor estimates. A conditional result still assumes regular steps and camera height. [Review surfaces](review-surfaces.mjs) wraps the old generator for the new schema, decouples unit geometry from withheld dimensions and propagates status to parts. Isolated shapes are for review only.

Associate sign panels by reciprocal pair matches across views, requiring complete cycles without duplicate views. Intersect side and centre bearings independently. Reject parallax below 5°, negative depths, large bearing residuals, unstable leave-one-out fits and off-centre intersections. With three or more compatible views, jointly fit yaw corrections and landmarks with fixed camera positions and soft priors. Horizontal pinhole approximation only. The local pose graph can have shared errors. Status is a heuristic decision, never a calibrated probability. Review original pair proposals alongside the track decisions.

Run from the repository root with NumPy and SciPy installed. Replace paths with private paths outside the repository. Record the printed digest separately before obtaining labels. Hashes detect changes, without establishing independent custody.

```sh
sha256sum -c experiments/field/{baseline,candidate}.sha256
python tests/field_constrained.py
python tests/field_challenge.py
node tests/review-surfaces.mjs
python experiments/field/holdout.py freeze /private/prediction.json /private/observations.json
python experiments/field/holdout.py score /private/prediction.json SAVED_DIGEST /private/labels.json
```

Optionally append the aligned pose file to freeze. Outputs are exclusive-create. For display pass the prediction field to reviewSurfaces. Use the earlier labels format with optional riseM indexed by record and uprights mapping labelled views to lists of [left, top, right, bottom] boxes at scanner resolution. Empty lists mean surveyed negatives for the target class. Greedy matching uses intersection over union ≥0.30. Label panel pairs exhaustively for the selected packet. Pair scoring concerns the baseline proposals, not 3D track accuracy. Use a new visit, independent metric references and separately labelled negatives. Keep all frames of a capture together, including resized variants. Do not tune on the new visit before scoring.

Development observations on two resize paths from the same photos:

- Both retained 11/12 marked stair edges. Both outdoor heights were withheld. One was sensitive to omitting floor lines (0.53 m shift), the other had a 35 px horizon conflict. Two possible posts on one path disappeared on the other.
- On the main pass 11 canopy-area spans became nine paired candidates. Four unrelated spans in the negative view became zero, with one survivor on the second pass. The lift panel centre had 0.25° parallax with existing pose priors. No position was adopted.
- Frozen synthetic challenge with four cameras, ideal panel projections, exact centres and noisy headings: 100/100 wide sets accepted, median centre error 0.150 → 0.138 m on the same sets. Zero of 100 narrow sets accepted. This tests geometry in isolation. Independent street validation is pending.

### Whole-route sparse replay · 28 December 2026

At bbbc6cf, the full survey yielded 168 unique frames from 324 archive entries. Two Chromium passes over full-size JPEG conversions gave the same sparse records. Each batch processed four images sequentially. Reconcile the export against frame order locally before using aligned poses. Record order in the browser export follows local keys. No raw captures, poses, per-frame records or rendered comparisons are included here.

Compare surfaces(reconstruct(packet)) with reviewSurfaces(assess(packet, priors)) on the same evidence. Count the union of view IDs in groups per pass. Across 168 frames the count was 44 → 11. Excluding the twelve plaza and approach views left 156 frames and the following results.

| Outside views | Original | Checked |
|---|---:|---:|
| Views with a group | 37 | 5 |
| Flights / rows | 2 / 19 | 2 / 19 |
| Upright proposals | 243 | 51 |
| Upright groups / displayed spans | 36 / 165 | 4 / 19 |
| Matched panels | 0 | 0 |

One view contributed both types. Surviving groups frequently depict fences. Group counts depend on a minimum of three spans. They do not measure accuracy or count unique objects. Both flights lack scale. The gated stairs, court depression, elevated connections and canopy remain unresolved. No city update. Keep this set for regression only.

### Shared views and relative patches · 28 December 2026

The original survey still runs by default. The opt-in [280-point](https://n9199.github.io/OpenRM/?survey=1&sparse=1) and [600-point](https://n9199.github.io/OpenRM/?survey=1&sparse=3) scanners keep separate IndexedDB stores. Clear each mode separately. The existing file cap, one-image queue, visibility pause, deduplication and local-only save apply. Each packet contains signed lines plus base64 records of two little-endian uint16 coordinates and 192 bits of upright comparisons. Do not upload them. Repeated textures, text, faces and identifiers may generate linkable descriptors. No semantic redaction. No GPS or timestamps required. The local digest order is not chronological.

Run from the repository root on private data. Keep outputs outside the repository. Never merge duplicate camera frames from two modes.

```sh
uv run --with numpy --with scipy --with opencv-python-headless experiments/field/route.py /private/scan.json > /private/result.json
uv run --with numpy --with scipy --with opencv-python-headless tests/route_review.py
node tests/sparse.mjs
```

The output separates baseline decisions, interrupted patterns, supported transforms, rejected alternatives and relative patches. Use compareRoute from [route.mjs](route.mjs) to get the two arrays of review groups. For kind plane use drawPatch(THREE, group), otherwise drawGroup in surfaces.mjs. Plane coordinates refer to the first camera in each ordered pair at unit perpendicular distance. No stitching or city writes. Retain the export order for exact replays as the descriptor ratio test and holdout are directional.

- [Pair matcher](sparse_pairs.py) tests every pair, reciprocal binary matches and a held-out symmetric transfer check. Offline quadratic cost is acceptable for a private route trial. It is unsuitable for city-wide search. The training fit excludes the test points, but the acceptance filter uses their results.
- [Relative planes](patches.py) decompose the calibrated homography, rejecting nonpositive depth, ambiguous normals, translation/distance below 0.05, grazing angles and normal swings over 20° under subset deletion. Require at least three signed lines with overlapping projections. The match hull may cross sky or adjacent surfaces. Scale, uniformity and object identity remain unresolved.
- [Visible strips](interruptions.py) detect repeated edges locally. Narrow strips require dark spans on both sides. Tread width is a display convention. A crossing also passed. Treat all of these as hypotheses.
- Coarse 8×8 and 16×16 relative depth grids come from accepted plane fits, downstream of matching. One byte per cell, zero for unknown. Encoding is 128 plus 64 times the depth deviation from mean vertex depth divided by the longer XY extent, clamped to 1–255. Cell bytes exclude reference dimensions and transport overhead. These are private, with neither person masking nor an anonymity guarantee.

Development replay using the same 168 unique local JPEG conversions as the prior experiment. Three scales returned 14 candidate pairs among 14,028 comparisons. The 19 participating views included 119 passing test correspondences of 181 in accepted pairs. Two GAM patches, 14 and 19 shared lines, survived. One scale retained eight pairs and the same two patch locations. The two 8×8 grids reproduced fitted normal directions to within 0.15° given the patch extents. This checks quantization only. A local linkage probe used the first 32 fine-scale descriptors to vote by nearest Hamming neighbor against all non-fine scales. 37 of 168 captures were unique correct winners.

The extra worker medians for one and three scales were 60 and 68 ms, p95 86 and 158 ms in desktop Chromium. Added base64 payloads were 10,456 and 22,400 bytes per frame. iPhone performance is unknown. The unconstrained three-scale review changed drawable views from 11 to 16 including a known crossing error. Outside the plaza, 5 became 10 including that error. One new stair observation probably repeats a previously detected flight. These are development results without independent scene labels.

### Joint surface review · 28 December 2026

The [opt-in adaptive scan](https://n9199.github.io/OpenRM/?survey=1&sparse=2) uses a separate local store. Short batches can stop between files. The worker uses three scales where 10–24 long lines suggest moderate architectural detail, one scale otherwise. This is an empirical budget heuristic. The adaptive export adds two-bit appearance hints per 32 px cell. Like binary point descriptions, these can reveal the scene. Keep files private. Neither the default scanner nor earlier mode stores change. Use one export order throughout.

Run from the repository root with private paths outside it:

```sh
uv run --with numpy --with scipy --with opencv-python-headless experiments/field/joint_route.py /private/adaptive.json > /private/joint.json
uv run --with numpy --with scipy --with opencv-python-headless tests/joint_route.py
node tests/adaptive.mjs
```

Use jointGroups and drawMesh in joint_route.mjs. Preserve candidate, withheld and observation layers separately. No map adoption. The baseline in the CLI result is the pair analysis of this same packet. For a historical comparison, replay the previous three-scale packet separately. Indices in the private benchmark were restored to capture order locally, independently of the descriptor matching.

- Enumerate closed triples. Require six consistent feature tracks and median cycle disagreement within three pixels. Optimize one common plane normal and two relative camera transforms with calibrated projection, robust residuals and a soft orientation prior. Hold out each fourth track across all three edges. Four splits test stability after initial pair selection. Original inlier sets, initialization branch and prior uncertainty depend on the original fit, so this is internal sensitivity analysis. Require at least three passing splits. Keep the free solution and diagnostics. Trial visualization uses one passing split.
- Delaunay triangles over corresponding points and line endpoints restrict rendered support. Remove elongated or wide gaps, and triangles where multiple views indicate mostly sky-like blue, vegetation-like green or neutral material below the estimated horizon. Group by shared edges. The classes are appearance hints only. Roof versus pavement and physical object boundaries remain unresolved.
- Intersect the repeated edges with a common image column and check spacing in inverse height below the estimated horizon. Withhold a flight compatible with uniform flat markings. Slopes, camera roll and erroneous horizon estimates remain confounders.
- The 168-photo replay expanded 68 views and retained 11 of 14 candidate pairs. Encoded descriptors and hints averaged 15,390 bytes compared with 22,400 descriptor bytes. Added median worker cost was 72 ms versus 68 ms on separate desktop Chromium runs. No speedup established. The stronger GAM triple closed 11 tracks but passed two splits. The weaker closed two. Pair support retained 64% and 88% of the source hull areas. Five stair observations remained and one known crossing was withheld. Development data only.

Research context and differences from the prototype:

- [LIMAP](https://openaccess.thecvf.com/content/CVPR2023/papers/Liu_3D_Line_Mapping_Revisited_CVPR_2023_paper.pdf) motivates checking line observations in a third view. Here the lines are transferred with fitted plane homographies.
- [Stabilizing stereo correspondence using Delaunay triangulation](https://sites.cs.ucsb.edu/~yfwang/papers/iscv08.pdf) motivates local support tests. This prototype clips a common surface and does not establish independent coplanarity for every triangle.
- [Pedestrian crossing detection](https://doi.org/10.1088/0957-0233/15/12/008) and [stairway vanishing-point limitations](https://doi.org/10.1016/j.jksuci.2019.01.004) motivate evaluating a flat alternative with an uncertain horizon.
- [LightGlue](https://openaccess.thecvf.com/content/ICCV2023/papers/Lindenberger_LightGlue_Local_Feature_Matching_at_Light_Speed_ICCV_2023_paper.pdf) motivates adaptive effort. Our browser uses a cheap pre-extraction rule, without learned weights or image transfer.

### Guided points, lines and competing planes · 28 December 2026

Run the following on private sparse packets in a trusted environment. The scanner is unchanged. The analysis reuses local descriptors, signed lines, image dimensions and focal length. Keep outputs private because positions and spatial relationships may identify a scene.

```sh
OPENBLAS_NUM_THREADS=1 uv run --with numpy --with scipy --with opencv-python-headless experiments/field/multi_surface.py /private/adaptive.json > /private/planes.json
OPENBLAS_NUM_THREADS=1 uv run --with numpy --with scipy --with opencv-python-headless tests/multi_surface.py
```

1. [Guided search](guided.py) uses symmetric 26 px windows around projected points, reciprocal binary matches, and mutual signed line matches with finite overlap. Lock the original pairs. A two-hop prediction can propose a missing edge with at least six closed points and three closed lines. The three-way check depends on its seed transforms. Count proposals separately from independent matches.
2. [Bundle adjustment](plane_bundle.py) uses the first camera as reference and fixes the distance to the first plane to one. Optimize two camera poses and plane parameters with point landmarks and normal offsets at both ends of line landmarks. Target residuals use distances to observed lines because segment endpoints can vary across photos. A soft robust loss and pose priors limit drift. Compare point-only, joint and two-plane variants on the same four track folds. Candidate partitions are axis-aligned spatial splits at three quantiles per axis, with independently fitted plane normals and shared cameras. This search cannot represent arbitrary interleaving or force a watertight corner.
3. [Surface study](multi_surface.py) checks separate pairwise consensuses and fits triples with at least 20 distinct point and 20 distinct line tracks. The renderer drawBundle in plane_bundle.mjs takes THREE and one entry from a trial's models. The model uses adjusted landmarks, suppresses poorly fitting evidence and excludes long unsupported triangles. Model coordinates are local. No automatic map writes.

On the 168-view adaptive replay, 11 seed pairs became 13 proposals. Only one of five triples had sufficient support. The GAM triple grew from 11 to 34 point tracks, or 10 to 31 after near-duplicate filtering, plus 38 line tracks. Fixed comparisons on the 10 original distinct tracks gave 1.45 → 0.95 px median point transfer error for independent pair homographies before and after guidance. All errors are internal checks after matching and prior selection. The four-fold tests hold out whole tracks during fitting. Each point score averages two target view distances, and each line score averages absolute perpendicular errors for both transferred endpoints across the two views.

| Calibrated fit | Median point px | Median line px |
|---|---:|---:|
| One plane, points | 1.672 | 0.721 |
| One plane, points and lines | 1.527 | 0.663 |
| Two planes, points and lines | 1.535 | 0.739 |

Pairwise residual clustering found no independently supported second planes. The joint two-plane fit changed split direction between the full fit and the folds. Keep it as a competing explanation. In the noiseless two-plane fixture the solver recovers the split near 240 px. Synthetic success does not establish a physical split at GAM. Repeated scans, changed image order and correlated descriptors remain sources of uncertainty.

## Architectural boundaries and shared views · 28 December 2026

Run `OPENBLAS_NUM_THREADS=1 python experiments/field/architecture_fit.py private-packet.json private-result.json` with NumPy, SciPy and OpenCV. The existing sparse packet suffices. Keep both files private. Run `python tests/architecture_fit.py` and `python tests/multi_surface.py` for synthetic checks. No additional phone pass or map writes.

The frozen 168-frame replay ran two searches across 14,028 possible pairs. The standard 11 seeds survived unchanged. A second search relaxed the ratio, distance and inlier fraction to 0.86, 60 and 0.16, adding one pair. Guided expansion produced 14 links. The shared chart jointly fits eight homography coefficients per non-reference image using robust point transfer. The best connected image by match count fixes the gauge. Remove links with 90th percentile internal error of at least 6 px, fewer than ten supported points or extreme projections, then refit connected components. Two successive failures separated a six-view chain into four and two. The four-view median changed from 1.55 to 1.53 px while p90 rose from 3.16 to 3.37. Seven charts cover 16 frames. Line segments are locally supported pair observations, potentially repeated. These charts provide image alignment only.

Only one triple passed the 20 distinct points and 20 distinct lines gate. It had 31 point and 38 line tracks. For each fold, propose a cut along an observed training line using length, balance, collinearity and crossing penalties. Soft constraints favor vertical walls, common gravity, parallel normals and similar depth at the seam. A separate spacing check seeks four roughly equally spaced uprights. A candidate run alone cannot establish repeated windows, so it never synthesizes additional edges.

| Four-fold internal errors (px) | Median point | Point p90 | Median line | Line p90 |
| --- | ---: | ---: | ---: | ---: |
| Prior joint plane | 1.527 | 3.618 | 0.663 | 1.149 |
| Gravity prior | 1.498 | 3.590 | 0.674 | 1.195 |
| Boundary and priors | 1.448 | 3.550 | 0.661 | 1.216 |

Decision: retain the previous surface. One fold changed boundary direction, the fitted normals nearly coincide and the upper line error worsened. Model selection, matching, consensus and vertical detection reuse the survey. These are conditional diagnostics, with no external validation or metric scale. The two non-GAM pairs support 11 and 40 line fragments respectively. Neither establishes depth. Keep projective traces, local surface hypotheses and geographical data separate.

## Beyond GAM · 28 December 2026

Run locally with `OPENBLAS_NUM_THREADS=1 python experiments/field/preview_replay.py packet.json preview-folder output.json [prior-stairs.json]`. Previews are 1.jpg through N.jpg in the same capture order as the sparse packet. The optional JSON array contains zero-based frame indices with prior stair hypotheses. Keep all inputs, descriptors and outputs private. Run `python tests/preview_replay.py` for generated checks.

The desktop experiment applies RootSIFT to grayscale previews with a 520 px long side and up to 500 requested keypoints. Mutual matching, a distance ratio and a fixed split precede robust homography fitting. Require two withheld hits, seven training hits, ten final matches and a support area of 1200 preview pixels squared in each image. Of 14,028 possible pairs, 45 reached registration and 42 passed. The second check requires a shared signed line within support and four-fold symmetric transfer p90 below 6 px at packet resolution. This check conditions on match selection. The new and previous observations are from the same survey.

| Coverage | Prior | Preview experiment |
| --- | ---: | ---: |
| Frames with checked overlaps | 16/168 | 49/168 |
| Frames paired entirely outside GAM | 4/144 | 26/144 |
| Distinct triples reaching relative fit | 1 | 2 |

The manual evaluation mask excludes capture windows 26–33 and 139–154 (one-based) and mixed pairs. Applying the pair check to earlier consensus coordinates also yields 16 and four. New outside coverage spans 15 pairs. Coverage counts frames with matched detail, never reconstructed land area. Individual transfers do not imply a consistent map.

The metro plaza triple supports 30 distinct points and 40 lines on a wall candidate. Its single-plane internal median residuals are 0.720 and 0.633 px. At GAM the new plane has 56 points and 37 lines. On the original joint-plane tracks the median point residual rose from 1.402 to 1.478 px and line residual from 0.632 to 0.651 px. Keep the old fit. This common-track diagnostic includes training observations.

Contour fragments must agree across a transfer. Repeated upright and horizontal patterns need four spaced members. A horizontal series inside a supported upright plane can be interpreted as wall bands. Preserve alternatives outside the footprint. Never derive a step height, roof ordering or court recession from image order. The church has 60 straight fragments and overlapping arch contours. The park stair pair primarily supports a wall. No map updates.

The optional extraction cost on this host was about 77 ms median for keypoints and 25 ms median for contour proposals per preview, measured separately without decoding. The all-pairs step is offline. No mobile deployment or device timing. The streaming video helper uses forward/backward optical flow and a displacement threshold, capped at five keyframes. A stationary synthetic sequence retained one and a translated sequence retained five. Displacement may reflect camera rotation. Require independent parallax checks before depth estimation.

## Church v1 and disclosure · 28 December 2026

The [frozen benchmark](church_v1.json) covers a single two-view façade. Keep the two observations and the private fixture off Git. For the correspondence replay run `python church.py church-private.json`. Supplying two 520 px JPEG paths after the fixture reruns feature extraction. Both modes reproduced 80 point correspondences, 22 held-out seed matches, 144 axial matches, 60 clipped line fragments, 10 overlapping curve fragments and median/p90 symmetric errors of 1.379/2.364 px. The exact check uses rounded metrics. The extraction thresholds are engineering alarms only. More fragments can mean worse fragmentation. CI checks the guards on synthetic data. Re-run the real pair privately on extractor changes.

Keep new church photos and video outside version 1. Measure additional overlap and residuals on held-out visits separately, group video frames by clip and include a stationary rotation control. Require independent support before assigning façade depth. No original, local photo ID, feature coordinates, per-frame metrics or timestamps belong in the public benchmark.

### What a receiver can recover

The local scanner writes a download. No server receives these records automatically. This test deliberately gives a receiver the private export. From this directory run `OPENBLAS_NUM_THREADS=1 python disclosure.py packet.json preview-results.json preview-folder private-scores.json`. The packet must be in preview order. The [receiver](disclosure_receiver.py) runs with isolated Python imports in a temporary directory, reading records on stdin. It uses no learned weights, reference images, camera poses or filenames. This is a data separation test, not an OS sandbox. The [scorer](disclosure.py) separately uses the 168 previews and the previous architectural results for a trace-only comparison. Keep all scores and rasters private.

The receiver integrates signed line gradients with a regularized Poisson solve. It uses the scanner's public patch offsets and smooth covariance to approximate contrast from up to 280 binary observations. A fixed brightness table for two-bit regions and dark and blue boxes gives a coarse tonal prior. Output is grayscale. At 160 × 120, the median brightness correlation for the combined reconstruction was 0.680 (wrong pair median 0.028). Mean absolute error was 34.4 intensity levels out of 255. Neither statistic represents a fraction of pixels recovered.

| Same-photo retrieval | First | First five |
| --- | ---: | ---: |
| Combined, intensity | 166/168 | 168/168 |
| Combined, fine detail | 168/168 | 168/168 |
| Signed lines alone, fine detail | 168/168 | 168/168 |
| Binary points alone, fine detail | 168/168 | 168/168 |
| Region tags, intensity | 44/168 | 80/168 |
| Unsigned line positions, edges | 138/168 | 157/168 |
| Shared outlines, edges at 160 × 120 | 4/49 | 11/49 |
| Shared outlines, edges at 320 × 240 | 15/49 | 25/49 |

All queries competed against the same 168-image gallery including their source. The rank uses normalized correlation without metadata or orientation filters. Ties count against the query. The last two rows use paired lines and curved outlines projected into the frame, with no point descriptors. Results depend on the scoring resolution. This is a closed gallery test, not cross-visit recognition. Faces, licence plates, OCR, generative inversion and bystander recognition are untested. The audit covers the adaptive scanner's binary points. RootSIFT is a separate local experiment and has no clearance for release.

Decision. Keep all camera-space information and descriptors local, including unsigned lines, cropped patterns and camera transforms. Prefer a reviewed scalar with uncertainty between existing public anchors, when observable. No valid signed metric elevation follows from the church pair. An anchor can disclose location. Multiple observations, contributor linkage, absence and timing remain channels even when a photo cannot be rendered. Keep the [synthetic receiver suite](../depth/TRANSFER.md) and a separate release review before any transport.
