# Relieve-Trama · Foundation review

27 December 2026 · Decision record · [Integration diagnostics](../pipelines/audit_integration.py) · [Next work](../BACKLOG.md)

Keep the journal, offline notebook, district compilers and independent renderers. The main gap is the middle of the pipeline. A reviewer can accept a field observation, but the general field path stops at a private projection. Only a narrow Costanera height workflow can already replay decisions into a public scene. We should prove one reversible, privacy-reviewed change end to end before building a general ingestion service.

## What runs today

Solid lines are implemented paths. The dashed connection is proposed. The receiver is an offline test process. There is no photo service.

```mermaid
flowchart TD
  A[Manual notes and photos] --> B[Local drafts and camera aids]
  B --> C[Explicit field export]
  C --> D[Private SQLite and review log]
  D --> E[Resolved field observations]
  E -. rights and disclosure review .-> F[Public assertions]
  G[Costanera dated observations] --> H[Journal and height replay]
  I[Costanera review decisions] --> H
  F -. proposed adapter .-> H
  H --> J[Costanera scenes]
  K[Centro extract and local rules] --> L[Centro products]
  M[Elevation and water sources] --> N[Surface and navigation builds]
  N --> O[Versioned data package]
  L --> O
  J --> O
  O --> P[Three.js viewer and walker]
  O --> Q[Experimental Bevy pilot]
  R[Synthetic observations] --> S[Offline packet receiver]
  S --> T[Aggregate benchmark]
```

| Boundary | Current contract | Remaining risk |
|---|---|---|
| [Identity and time](../core/MODEL.md) | A source feature can support several claims. Named links, groups, events and withdrawals preserve competing interpretations at effective and recording times. [Selectors](../core/SELECTORS.md) revisit anchors. | A matching OSM number across releases is a candidate. A split building, entrance and façade can each have a different history. |
| [Capture](ingress.md) | One private photo can support multiple marks and subjects. Manual claims need no photo. Local EXIF, HEIC handling, camera aids and triangulation help the observer. Original drafts live in the browser. | Exported dates, text, coordinates and hashes can link observations. A private export is unsuitable for a public journal. Registration and depth experiments have no automatic write path. |
| [Field review](../pipelines/field_review.py) | SQLite keeps submissions and decisions. Unambiguous accepted subject and observation links are required. Binary relations also require a distinct resolved destination. Rights and observation date survive projection. | Identity, truth, permission and disclosure require separate decisions. Conflicts disappear from the projection but stay in review history. A consumer needs an explicit unresolved state. |
| [Costanera](../pipelines/review.py) | Height decisions replay to a journal delta and current scene. The older scene remains independently inspectable. | This adapter handles one property in one district. A selector failure or withdrawal must invalidate dependent inferences as well as the display value. |
| [Centro](../experiments/terrain/district.py) | A separate dated extract feeds geometry, streets, transit and [vertical rules](../experiments/terrain/levels.py). FAU interpretation stays distinguishable in the viewer. | Source-specific IDs and local elevation assumptions need explicit evidence references and validity ranges. A crossing in plan need not imply a walkable junction. |
| [Products](../pipelines/package_data.py) | Scene, shell, navigation and surface products are disposable. The manifest hashes bytes. This review restricts Centro staging to ten named files and checks available release, area and source fields. | Hashes cannot validate meaning. Tags lack an envelope. An allowed file can still contain sensitive fields. A name allowlist cannot replace schema and rights checks. |
| [Runtime](pilot.md) | Three.js consumes compiled display and movement products. [Bevy](bevy.md) has a separately versioned renderer. Static deployment can reuse geography. | Rendering offsets, LOD, collision clearance and visual stairs must stay out of survey evidence. Multi-level navigation needs tests independent of a screenshot. Engine parity remains unproven. |

## Measured integration checks

On the 2026-12-25 Costanera release, 176 of 1,555 buildings use a height, 575 use levels and 804 fall back. Among 1,360 shared way IDs with 2024, 73 changed height or level fields. These are changes in records, with no proof of construction. Ten tree points, three bicycle parking points and two kerbs fall inside footprints. Preserve these as review candidates. Overhangs and temporal mismatch can be legitimate explanations.

GEDTM30 and ANADEM differ by 0.85 m at the median, 2.59 m at p95 and 7.5 m at maximum in the pilot diagnostic. Neither grid is ground truth. Each build links eight stairs and models four descents. The difference between surfaces can exceed a stair rise many times over. Fit local landing differences separately from the choice of absolute elevation.

The code under review produced 31 identical public files before and after restricting staging. The manifest digest was `b1323983fb6a0d11e89f4942bcd65d228451cc084736b928310e56dc25e4f678`. This covers the existing build only. The [canary](../tests/staging.py) adds an unrelated image and a private subdirectory and rejects linked files and mixed provenance.

## Proposed relationship contract

1. Keep capture, calibration, masks, camera pose, mark coordinates and shared error sources private. A second crop of the same photo does not count as independent support. Maintain a private many-to-many derivation log for manual and machine observations.
2. Resolve each subject against a dated feature, anchor and role. Record alternatives, including no match. A station, its entrance, its lift and a landing are separate subjects. Give relations typed endpoints, direction and units.
3. Create a candidate claim carrying method, uncertainty, valid interval, recording time, transform and versioned inputs. Store an interpretation such as “stairs descend” separately from two observed landing elevations. Keep the local-to-map transform and its error explicit. Relative monocular depth alone provides no metre scale.
4. Require independent rights and disclosure review of the proposed public fields and their combination with earlier releases. Use a fresh assertion ID. Keep the back-reference private. A known building anchor reveals location even with object-relative coordinates. Suppressed values, packet timing and changing fits can expose bystanders.
5. Compile accepted assertions to domain geometry, then separately to display and collision surfaces. Record which assertions and policies each product depends on. Rebuild affected products on withdrawal, retaining the dated history. Flag divergent fits for review instead of choosing the newest by default.

**First vertical slice.** Use two existing public landing anchors and one reviewed signed height difference. Test an ambiguous match, conflicting independent measurements, a repeated photo, withdrawal, and a changed source ID. Require deterministic replay at both dates, one unchanged unrelated district, a bidirectional walking test and a deny-by-default export fixture. Until this works, keep the [depth packets](../experiments/depth/TRANSFER.md) inside the benchmark.

## Reproduce

After building geography as in the [build action](../.github/actions/build-data/action.yml), run from the repository root with the geography dependencies installed.

```sh
(cd core && python prepare.py && python -m unittest discover)
python tests/field.py && python tests/review.py && python tests/scene.py
python tests/staging.py && python pipelines/audit_integration.py
node tests/capture.mjs && node tests/district.mjs && node tests/walk.mjs
python pipelines/package_data.py "$(mktemp -d)/products"
```
