# Object-relative depth · release benchmark

27 December 2026 · [Architecture review](../../docs/foundation.md) · [All metrics](transfer.json) · [Photo and stair methods](README.md)

**Decision.** Keep rasters private. Test local fusion of multiple views into a small set of constraints. Even a fixed-length packet can leak a change in visibility. No automatic public contribution or anonymity claim follows from this test.

## Receiver experiment

[Generate](transfer.py) 32 synthetic 8 × 4 m walls with a door and window recess, a raised sign and a pedestrian who is present or absent. Cross each scene with two sides for 128 paired trials. These are correlated trials, not 128 independent places. The reference raster has 16 samples/m. We assume a known wall frame, axis alignment and metric scale. A foreground shape at 6 m projects onto an 8 m plane with a camera displaced ±1 m. This analytic fixture omits lens distortion, surface noise and registration error. Recess values are assigned directly on the plane.

The [receiver](receiver.py) runs in a fresh working directory with isolated Python imports. It gets two hex-framed binary packets per line. The single-packet reconstruction uses only the first. A separate comparison uses an earlier person-free observation from the opposite side. No generator inputs, image, camera transform, label masks or ground truth are passed. This process separation tests a data contract. It provides no security sandbox. The receiver knows the fixture family, scale, approximate positions and that both packets concern the same wall. The benchmark has no network service.

| Current release | Bytes | Opening IoU | Person IoU | Sign IoU | Presence | Camera side | Presence from opening changes |
|---|---:|---:|---:|---:|---:|---:|---:|
| Camera crop, 32 | 516 | 82.0% | 63.0% | 60.2% | 100% | 100% | 71.9% |
| Object frame, 32 | 516 | 82.0% | 63.0% | 60.2% | 100% | 78.1% | 71.9% |
| Outline removed, 32 | 516 | 81.9% | 62.7% | 47.4% | 100% | 78.1% | 71.9% |
| Padded boxes, 32 | 516 | 79.8% | 39.5% | 24.6% | 100% | 78.1% | 79.7% |
| One fitted view | 14 | 90.9% | 0% | 0% | 50% | 50% | 79.7% |
| Two views fitted locally | 14 | 94.6% | 0% | 0% | 50% | 50% | 59.4% |

IoU divides intersection area by union area. Unknown cells cannot score as recovered openings. Opening IoU compares against the complete unobstructed wall, including occluded areas. Person IoU and camera side use the 64 person-present trials. Presence accuracy uses equal numbers of positives and negatives. Unknown side guesses count half. A constant negative presence guess scores 50%. The comparison column uses only changed opening pixels, independently of the single-view attack. A receiver can use either. For one vs two fitted views, 38 vs 12 of 64 positive trials changed and no negative trials changed. Real physical changes or error could produce false alarms.

The receiver treats negative relief or missing cells as candidates, partitions by height and infers side from clipping or the projected person's horizontal position. This exploits a centered pedestrian prior. A sign is a rectangle whose position can leak. No reading of text, face recovery, identification, GPS recovery or proof against stronger attacks was attempted. A missed pedestrian and an unfiltered frame are positive controls. Perfect exclusions prevent direct sampling yet preserve an informative hole.

## Wire format and storage

Four bytes identify R1, packet kind and column or record count. Each grid cell uses one byte at 2 cm per unit, zero at 127, missing at 255. The camera control has a shifted 8 m crop with one clipped edge. Object grids assume the full anchored view. Outline and box filters omit every intersected cell before transmission. Boxes expand by three reference pixels. Fits use only surviving full-resolution samples, one visible bounding rectangle per half-wall with median relief. Two-view fitting uses the opposite view where the first is blocked. Each rectangle carries four decimetre bounds and one relief byte. The decoder fills the remainder with a plane, an inference. Whole-wall mean absolute error can conceal a bad opening. A failed fit trips the benchmark. Rejection patterns need separate testing.

At 128, 64, 32 and 16 columns, padded synthetic grids take 8,196 / 2,052 / 516 / 132 bytes. Mean compressed sizes are 75 / 55 / 54 / 51 bytes. Fits take 14 raw or 22 compressed. All compression uses zlib level 9 per packet. Counts exclude hex test framing, the earlier reference, object ID, uncertainty, provenance and transport. An actual contribution needs more fields.

| Penn-Fudan padded boxes | Dense mean bytes | Compressed mean bytes |
|---|---:|---:|
| 64 columns | 3,444 | 724 |
| 32 columns | 860 | 275 |
| 16 columns | 215 | 102 |

These are variable-aspect, single-byte relative depth arrays with missing cells encoded as 255, excluding headers. Compression was measured across 170 images. At 32 columns 12 of 423 labelled instances still overlap retained cells. These photos validate neither metric fitting nor the synthetic privacy scores.

## Regression policy

The [workflow](../../.github/workflows/depth.yml) runs deterministic controls and checks stored aggregate bounds without downloading any photos. From this folder with the [pinned environment](README.md), run

```sh
python check.py
python geometry.py > /tmp/openrm-geometry.json
diff -u geometry.json /tmp/openrm-geometry.json
python transfer.py --check
```

After the optional private inference run in the README, run `python check.py "$work/penn.json"`. This compares all aggregates except timings, allowing five bytes of zlib variation. The synthetic suite allows three bytes of compression variation. Investigate changes before regenerating baselines. Never commit per-image results. Add nonrectangular openings, pose drift, empty frames, repeat captures and real calibrated evaluation before deciding on a release format.
