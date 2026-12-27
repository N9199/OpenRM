# San Borja · partial walls, supports and connected passages

27 December 2026. Compare bd113f6 to 57b1bbd. [Walkway](https://n9199.github.io/OpenRM/?area=centro&terrain=GEDTM30&view=pasarela) · [UC walls](https://n9199.github.io/OpenRM/?area=centro&terrain=GEDTM30&view=muros) · [Service passage](https://n9199.github.io/OpenRM/?area=centro&terrain=GEDTM30&walk=12). All coordinates here use local metres, x east and z south.

## Evidence and decisions

[Additional extraction](walls.py) from the same checked 25 December OSM Chile PBF recovers 43 barrier=wall ways wholly inside the San Borja review window. The [snapshot](../../data/centro/walls.json) retains their IDs, versions, tags, centimetre-rounded lines and archive digest. Fences, retaining walls and ways crossing the boundary remain outside this experiment. Heights and thicknesses are unknown.

[Geometry](../terrain/details.py) subtracts buffers around gates, mapped transport surfaces and stair cuts before buffering the retained lines to a nominal 20 cm thickness. The 1.75 m walls follow terrain. Of 1,633.1 m of original centreline, 1,323.1 m remain across 41 ways. Two ways were entirely suppressed. The gaps are conservative interpretations, not evidence that a gate is open. The review product preserves the retained and original lengths by way. Ground collision uses independent triangular footprints, preserving the open inside of a closed wall loop. An elevated route ignores these ground obstacles. A test near −235.42,407 now stops at the wall and the adjacent mapped gate at −231.75,397.38 remains unobstructed.

No mapped column locations were identified for these elevated links. The rendering trial proposes 15 round posts, radius 24 cm, starting 3 m along each selected deck and sampled every 8 m. Exclude candidates near lower routes, mapped walls, flights, holes or another candidate. Require the whole post to fit under the modeled deck. The upper contact follows its trial plane. These are display hypotheses in shell.trialColumns. They are switchable in Capas and never enter collision or navigation. The test checks ground placement at every proposed post. This is not a structural assessment.

## Service route control

San Borja still lacks a confirmed local multi-building example. The [section compiler](../terrain/sections.py) handles a connected chain near Huérfanos and Miraflores. Service way 112315474 turns inside building 892134653 and continues through 892134649. A 3.73 m open link leads to way 1211965179 beneath 892134650. The shared boundary carries no lower party wall across the opening. Each upper building retains independent height and selection. The corridor uses trial width 3.2 m and 2.9 m above maximum sampled terrain in each covered section. Actual headroom varies along the sloped DEM. No access rights are inferred.

The 86.28 m test includes 69.30 m tagged building passage and two approach legs. The original browser collision model stopped about 7 m into the route. The new model reached every waypoint to within 1 cm and returned in reverse. This is a scripted traversal using the viewer's movement solver. The marked route can be tried manually using walk start 12. The method supports adjoining simple footprints with one owner per cell. Overlapping host cells, courtyards with interior rings and disconnected floors still need separate work.

## Drone check

The [test](wall_check.py) samples 1 m intervals along mapped walls in the four private orthomosaics. Each location requires six valid observations. Compare mean absolute RGB differences across offsets ±0.5 m at the wall and at parallel controls 3 m to either side. A win means the centre contrast strictly exceeds both controls.

| Mosaic | Ways sampled | Samples | Wins | Mean contrast, left / centre / right |
|---|---:|---:|---:|---|
| FAU | 0 | 0 | — | — |
| Ñuñoa Salvador 2 | 1 | 6 | 2 | 26.7 / 17.7 / 8.6 |
| Santo Domingo | 2 | 63 | 25 | 20.9 / 31.8 / 47.8 |
| Sucre / Salvador | 2 | 85 | 26 | 20.9 / 22.7 / 22.9 |

53 of 154 samples favour the mapped alignment. Adjacent points are correlated, two flights overlap and a visible edge may be a shadow or roof. This is a weak proxy, not wall detection accuracy. It does not justify moving walls or validate objects hidden below roofs. The previous [roof transfer](LEVELS.md) reproduced unchanged. No private mosaic is distributed.

## Repeat

Use the [same private workspace](README.md) and pyosmium. From the repository root run

~~~sh
a=experiments/structures
python "$a/walls.py" "$pbf" > "$work/walls.json"
cmp "$work/walls.json" data/centro/walls.json
python "$a/walls.py" "$pbf" --surveys > "$work/survey-walls.json"
python "$a/wall_check.py" "$work" > "$work/wall-results.txt"
diff "$a/wall-results.txt" "$work/wall-results.txt"
python experiments/terrain/district.py
node tests/district.mjs
node tests/walk.mjs
python tests/aerial.py
python "$a/transfer.py" "$work" > "$work/transfer.txt"
diff "$a/transfer.txt" "$work/transfer.txt"
~~~

Use the Three.js pose at 1100 × 690, near plane 0.20, HUD hidden, for both builds.

| View | Eye | Target |
|---|---|---|
| North | −125,16,448 | −113,15,456 |
| South | −114,15,517 | −112,14,496 |
| UC wall | −233,19,412 | −236,18,407 |
| UC overhead | −245,31,404 | −234,16,423 |
| Entrance | −726.95,14,360 | −731,15,332 |
| Inside turn | −731,18,326 | −705,19,322 |
| Exit | −682,22,319 | −703,18,322 |
| Manterola | 894,39,−425 | 874,39,−405 |

© OpenStreetMap contributors, ODbL. GEDTM30 and Open Imagery Network contributors via OpenAerialMap, CC BY 4.0. See [source notes](README.md).
