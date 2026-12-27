# Coarse depth, masking and reconstruction

[Permanent regression suite, object-relative release and storage](TRANSFER.md)

27 December 2026 · Offline research. No photos, model weights, individual masks or per-frame depth maps are in the repository. The viewer, notebook and server paths are unchanged. Treat every raster as private.

## Decision

Fit small features locally before coarsening. Prefer reviewed object-relative dimensions and uncertainty for sharing. A useful constraint might be the vertical difference between two known landings, without the camera transform or timestamp. Never infer a metric difference from a relative map alone. For any future grid trial, discard every cell touching a sensitive mask before releasing any values, then permit only reviewed static surfaces. Treat missing cells as unknown. No hole filling, release of a separate silhouette or automatic upload.

### Real image test

[Penn-Fudan](https://www.cis.upenn.edu/~jshi/ped_html/) (Wang, Shi and colleagues) has 170 photos. The distributed masks contain 423 nonzero instances across images including 78 additions listed in added-object-list.txt beyond the original count of 345. This is a pedestrian test. Other bystanders may not be labelled. The dataset does not establish performance on Santiago, children, seated people, interiors, text, faces or vehicles.

[SegFormer B0 ADE](https://huggingface.co/Xenova/segformer-b0-finetuned-ade-512-512) provides class predictions and [Depth Anything V2 Small](https://huggingface.co/onnx-community/depth-anything-v2-small) estimates relative depth. Median CPU inference times were 199 and 659 ms with two ONNX Runtime threads on the experiment host, excluding preprocessing. No iPhone speed claim. The models are experimental dependencies, not bundled for redistribution. Review upstream rights before deploying.

We group pixels into grids preserving aspect ratio. Every cell touched by a forbidden pixel is omitted. The outline variant uses the predicted person class. Padding expands it by 3% of the shorter image side in each direction. Boxes enclose connected padded regions. Static-only further excludes cells containing any class outside a built-environment allowlist. It still cannot verify that a surface is public.

| 32 columns | Labelled person pixels in eligible cells | Instances with any overlap | Instances with ≥1% overlap | Background kept |
|---|---:|---:|---:|---:|
| No filtering | 100% | 423 | 423 | 100% |
| Person outline | 1.6249% | 361 | 138 | 85.19% |
| Padded outline | 0.3370% | 53 | 29 | 70.75% |
| Padded boxes | 0.0980% | 12 | 8 | 53.46% |
| Boxes plus noise | 0.0980% | 12 | 8 | 53.46% |
| Static-only plus boxes | 0.0102% | 6 | 2 | 30.75% |

See [aggregate results](penn.json) for all sizes. Exposure is a pixel-weighted support metric. It does not measure recognition, information leakage or the probability of identifying a person. A single source pixel in a cell counts even if it contributes little to the mean. Conversely the full input influenced the neural prediction, and boundaries, context, masks and camera perspective can reveal sensitive information even with zero direct overlap. Private identifiers, location, stable photo hashes and repeated releases introduce separate risks.

For a within-study distortion proxy, clip negative model outputs and map x to x/(10+x), then average by cell, quantize to 255 values and reserve one code for missing data. Gaussian noise before quantization uses standard deviation 0.05 next to a removed cell and 0.01 elsewhere. The mean absolute deviation on remaining background pixels increased from 0.00608 to 0.01713 with the exact same support. This is not physical accuracy. The publicly specified seed is for reproducibility. This is not differential privacy. Noise can average out across releases and the pattern of missing cells remains visible.

### Synthetic metric test

[Results](geometry.json) use a separate 384 × 288 pinhole scene. Known surfaces include six stair fronts spaced 38 cm apart, each rising 16 cm. Two synthetic bystanders and a plate stand in for known sensitive regions. Use padded rectangles and a hard veto per cell. Reserve 255 for unknown values. Each other byte encodes 10 cm steps in camera-axis depth. This toy encoding saturates beyond 25.4 m. Noise uses 5 cm standard deviation away from holes and 25 cm next to them. Repeat across 24 vertical alignments and four noise draws per alignment. The report shows one interactive example and the corresponding averages separately.

| Grid | Bytes | Background MAE | MAE with noise | Stair probes within 12 cm, clean |
|---|---:|---:|---:|---:|
| 128 × 96 | 12,288 | 3.3 cm | 6.2 cm | 6 / 6 |
| 64 × 48 | 3,072 | 5.6 cm | 8.8 cm | 3.17 / 6 |
| 32 × 24 | 768 | 12.5 cm | 16.1 cm | 1.58 / 6 |
| 16 × 12 | 192 | 29.4 cm | 33.7 cm | 0.75 / 6 |

Errors exclude masked and sensitive samples. The known centre pixels of stair fronts are probes, not a detector. The camera, scale, masks and clean depth are ideal here. This does not model iPhone sensor accuracy. Noise can sometimes move a probe across the acceptance threshold by chance.

## Reproduce

Use Python 3.12 with uv from this directory. Only the synthetic demo and aggregate statistics enter the HTML. Rebuilding the report does not require network access after dependency setup.

```sh
work=$(mktemp -d)
uv venv --python 3.12 "$work/env"
py="$work/env/bin/python"
uv pip install --python "$py" numpy==2.5.5 scipy==1.18.1 pillow==13.0.0 onnxruntime==1.32.0
"$py" geometry.py > "$work/geometry.json"
diff geometry.json "$work/geometry.json"
"$py" check.py
"$py" report.py "$work/OpenRM-depth.html"
```

Optional real-image run with the original public research files. The runner checks hashes and caches sensitive per-image results under the temporary directory. Use a new empty directory for each full run and remove that cache after the study. Timing varies.

```sh
curl -fLsS https://www.cis.upenn.edu/~jshi/ped_html/PennFudanPed.zip -o "$work/penn.zip"
curl -fLsS https://huggingface.co/Xenova/segformer-b0-finetuned-ade-512-512/resolve/d3e5499fa8701ff0453ca940a8dfeae39b2f1504/onnx/model_quantized.onnx -o "$work/seg.onnx"
curl -fLsS https://huggingface.co/onnx-community/depth-anything-v2-small/resolve/4472b7362082ad9968fee890ca0f1e5aca36b93d/onnx/model_quantized.onnx -o "$work/depth.onnx"
"$py" infer.py "$work"
"$py" audit.py "$work" > "$work/penn.json"
```
