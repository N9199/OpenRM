# Local photo matching and camera refinement

27 December 2026 · Standalone browser worker trial. No change to the live notebook or Pages payload. Inputs are [OpenCV samples](https://github.com/opencv/opencv/tree/4.x/samples/data) and synthetic correspondences. No private captures, EXIF, descriptors, OCR strings or derived addresses are in this experiment.

## Reproduce

From this directory, with Node, npm, Python 3.12, uv and Chromium available, set CHROMIUM to the browser executable if it is outside the Playwright cache. Fetch the public inputs once. The runner validates their SHA-256 digests before serving the allowlist on loopback. If upstream samples change, recover the pinned copies before comparing results.

```sh
cache=$(mktemp -d)
npm install --prefix "$cache" --ignore-scripts --no-fund --no-audit @techstark/opencv-js@5.0.0-release.1
cp "$cache/node_modules/@techstark/opencv-js/dist/opencv.js" "$cache/"
while read -r digest name; do
  if [ "$name" != opencv.js ]; then
    curl -fLsS "https://raw.githubusercontent.com/opencv/opencv/4.x/samples/data/$name" -o "$cache/$name"
  fi
done < SHA256SUMS
uv run --with playwright==1.62.0 python run.py "$cache"
```

The library is 13,298,869 bytes, approximately 3.6 MiB gzipped. Its generated bindings require dynamic JavaScript evaluation. The exception is confined to this test worker. Do not weaken the site's policy to ship it. Consider a smaller static build or native module. Large HEIC decode time, peak memory, Safari runtime and battery remain unmeasured.

## Matching

[Captured run](chromium.json) on desktop Linux headless Chromium. Startup was 627 ms, including localhost library load and delivery of the decoded samples to the worker. Timings below exclude decoding. The runner discards one warm-up and pools seven repetitions over seven images and all 21 unordered pairs. Samples range from 324 × 223 to 868 × 600. Each image is described once per pass.

| ORB cap | Median per image | Median per pair | Mural | Box | Checkerboard |
|---|---:|---:|---:|---:|---:|
| 500 | 26.2 ms | 6.3 ms | 35/45 | 18/20 | 11/66 |
| 1200 | 39.7 ms | 47.5 ms | 90/118 | 33/36 | 23/166 |

Counts are homography inliers over candidate correspondences in the first measured pass. Use Hamming nearest neighbours, a 0.76 ratio cutoff, unique destinations and a 3 px RANSAC tolerance. Require 12 inliers and 40% support. Both configurations proposed the mural and box and rejected the repeating checkerboard and 18 cross-scene pairs. These are smoke tests. They do not estimate street-level accuracy. A homography checks a plane. It cannot establish the identity of a particular doorway, depth or a general camera translation.

## Pose

A separate controlled trial assumes calibrated cameras and existing 3D correspondences. The coordinates have 12–24 m depth and span 12 m horizontally and 6 m vertically. Each of 200 seeds supplies 48 projected points with 1.5 px independent Gaussian image noise and 10 deliberately mismatched points. Repeat the same scenes with independent Gaussian map noise per coordinate. Estimate pose by EPNP with RANSAC (150 iterations, 5 px threshold), require six inliers, then refine just those with Levenberg–Marquardt. Timing includes fixture generation. Error medians cover returned poses only.

| Map noise per axis | Returned | Median run | Position error | Rotation error | Median inliers |
|---|---:|---:|---:|---:|---:|
| 0 | 200/200 | 2.6 ms | 0.052 m | 0.17° | 38 |
| 0.10 m | 200/200 | 13.2 ms | 0.276 m | 0.81° | 22 |
| 0.50 m | 45/200 | 12.7 ms | 2.096 m | 5.16° | 6 |

The solver can return a poor estimate. Real map errors can be correlated and cameras may have uncertain intrinsics. This experiment does not obtain 3D correspondences from the example images, refine actual iPhone poses, or test bundle adjustment.

## Proposed integration

1. Retain the manual link as baseline. Rank neighbours using camera position and uncertainty, field of view, feature category and time. Use address text locally as a weak cue. Reject repeated signs or housenumbers as sole proof.
2. Cache compact descriptors locally, starting at 500 keypoints. Increase the cap for ambiguous pairs. Verify local support around the marked region and check a third view. For general scenes use calibrated epipolar geometry and parallax checks. Abstain on weak geometry.
3. Estimate relative poses and tracks. Fit a small sliding window of camera poses and 3D points with robust reprojection errors. Weight GPS and compass as approximate constraints. Fix the coordinate frame and scale using reliable controls. Validate on withheld points. Keep original observations immutable.
4. Store proposals locally with evidence references, uncertainty and conflicts. Require review before linking. Keep private evidence exports distinct from public changes. A separate release review must check map anchors, stable photo hashes, free text, identifiable people and home addresses. Do not infer occupancy.

See [Chile Law 21.719](https://www.bcn.cl/leychile/navegar?idNorma=1209272) for the personal-data definition, purpose and proportionality rules, lawful processing and geolocation provisions. The proposed publication boundary is an engineering recommendation, not a legal clearance for a dataset.
