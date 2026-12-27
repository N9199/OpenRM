# San Borja · vertical structure trial

27 December 2026. Baseline e1360e0. Model 41d1326, walk links 5eb6b43. [Deck](https://n9199.github.io/OpenRM/?area=centro&terrain=GEDTM30&view=pasarela) · [UC](https://n9199.github.io/OpenRM/?area=centro&terrain=GEDTM30&view=uc) · [Manterola](https://n9199.github.io/OpenRM/?area=centro&terrain=GEDTM30&walk=11) · [Arrieta](https://n9199.github.io/OpenRM/?area=centro&terrain=GEDTM30&walk=10).

## Decision and scope

[Interpretation](../terrain/sections.py) reads the dated ways without editing them. The initial 298 records in shell.sections cover building centroids in the San Borja review box, selected routes and two outside controls. A way ID and version refer back to the Centro snapshot. The products retain the original coordinates, heights and tags. Null means unresolved or inapplicable, never permission. The model is a pilot overlay. Other areas keep their existing extrusion behavior.

| Field | Evidence and assumption | Consumer |
|---|---|---|
| roof | Plan extent defaults to the footprint. Mapped shape and rise override the flat fallback. External proposals have independent rings. | Shell profiles or review only |
| enclosure | Existing buildings assume walls. Reviewed passages make two hosts partial. Roof-only records add no solid. | Shell and ground solids |
| deck | Layer and route eligibility kept separate. Selected decks have trial support plane y = ax + bz + c. | Triangle generation and walking routes |
| below | Preserve grade, tunnel or through passage. Physical clearance and access status differ. | Ground index or explicit lower route |

The seven previous canopy slabs and two hospital links retain their display geometry. The hospital control image matched pixel for pixel. No new hospital connections or public access are inferred. The previous [FAU cap workflow](../aerial/SURFACES.md) remains a separate review path. No new body records were added to the 4,299 in Centro.

## Changes

The eight UC parts have four pyramidal roofs with 1.5 m rise and four hipped roofs with 0.5 m rise. Clip the inferred roof planes to the existing ownership cells, compare projected area against each cell and lower the eave by the rise. The apex remains at the resolved overall height. Ridge position is inferred. The inspector reports the mapped shape and rise.

The connected northern deck fits one plane to terrain vertices with slope magnitude capped at 6%. The other three groups stay level. Lift to maintain 2.10 m under the entire slab, allowing 0.15 m for the underside and 0.23 m for ground overlays. Evaluate every clipped terrain triangle vertex. The plane difference is affine within each triangle. These are trial margins, not measured headroom or a compliance check. Movement uses the same plane at route nodes, evaluated along the centreline. The south group retains a 0.65 m stair transition. Steep or short approach runs, lateral slopes and actual support locations still require field evidence.

| Group | Minimum before (m) | Minimum after (m) |
|---|---:|---:|
| Main, 4 ways | −0.648 | 2.101 |
| South | 3.034 | 3.501 |
| East | 0.685 | 2.100 |
| Carabineros | 0.858 | 2.101 |

No tagged building passages were in the local sample. Two complete streets elsewhere in Centro share both ends with a host outline and continuing streets. Open only the ground interval, preserving the upper body and rendering its underside. Fernando Manterola uses 5.6 m trial width and 4.2 m clearance. José Arrieta uses 3.0 and 3.6 m. The model assumes passability for simulation. The source gives no surveyed dimensions or guarantee of access. Restricted drives and ambiguous entrances stay closed. Independent collision rings leave both flanks solid. Previously blocked approaches now pass in both directions.

## Drone transfer

[Results](transfer.txt) use the identical [private surveys and point labels](README.md). The detector is unchanged. Retain a roof proposal even if it conflicts with a path. Never add a collider for it. The 53 local proposals project onto 11,891.8 m² outside existing bodies inside the review box. They overlap 38.7 m of mapped paths and 236.7 m of streets, measured separately. No overlap with tagged decks or tunnels was detected. These numbers quantify the risk of blindly extruding detections. They do not establish missing floor area.

| Mosaic | Starting roof IoU | Previous screen | All roof hypotheses | Newly overlapped route metres |
|---|---:|---:|---:|---:|
| FAU | 84.2% | 84.2% | 84.2% | 0 |
| Ñuñoa Salvador 2 | 31.6% | 48.7% | 48.7% | 30.1 |
| Santo Domingo | 58.1% | 58.1% | 62.8% | 50.5 |
| Sucre / Salvador | 34.1% | 53.7% | 56.1% | 39.2 |

The wider hypothesis set recovers three additional labeled roof hits over the screen with no additional sampled false hits. The earlier loose detector already attained these values. Only the treatment of uncertain geometry changed. Route lengths use unioned reference lines clipped to newly covered valid 25 cm pixels. The two Ñuñoa flights overlap. No drone imagery validates local San Borja elevations, wall closure or legal access. These proposals remain private.

## Repeat

Use the [previous setup](README.md) including the private Blist.json from screen.py. Run from the repository root.

~~~sh
python experiments/terrain/district.py
node tests/district.mjs
node tests/walk.mjs
python tests/aerial.py
python experiments/structures/transfer.py "$work" > "$work/transfer.txt"
diff experiments/structures/transfer.txt "$work/transfer.txt"
~~~

Two local builds matched byte for byte across all ten Centro products. For visual comparisons use Three.js pose, 1100 × 690, near plane 0.20, HUD hidden. Coordinates are local metres.

| View | Eye | Target |
|---|---|---|
| Below | −125,16,448 | −113,15,456 |
| Above | −124,22,442 | −113,14,454 |
| UC detail | −185,55,520 | −203,40,504 |
| Campus | −157,78,574 | −218,38,522 |
| Manterola | 894,39,−425 | 874,39,−405 |
| Arrieta | 484,21,517 | 479,21,496 |
| Hospital control | 45,39,932 | 69,11,913 |

Credits and source conditions remain as documented in the [gap review](README.md).
