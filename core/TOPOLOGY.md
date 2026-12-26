---
title: "Which crossing did they mean?"
subtitle: "Topological and semantic selectors for a changing map of Santiago"
date: "Open RM · Research and implementation 0.3 · 26 December 2026"
lang: en
---

# A selector can outlive its geometry

A mapper marked the crossing between two landmarks. In the old map the crossing was the middle of five nodes. Someone later added a vertex. The center index is no longer a useful description. The most successful description we tested in this setting was **the unique crossing on the unique sidewalk path between the two landmarks**, within an explicit search horizon.

In Santiago this recovered 735 of 916 surviving, preselected OSM nodes. A middle-position baseline recovered 651. The answer is conditional on having identifiable landmarks and an applicable role. On 44 additional cases where the selected ID was absent from the later sidewalk sample, the role rule suggested two different nodes. A different ID could refer to the same physical feature or to a replacement. That distinction needs evidence beyond the graph.

We should store the original selection, a description of the role it occupied, evidence of the surrounding network and any later decision as separately inspectable facts. Reconstruct the capture from its original release. Search the new release under the appropriate continuity policy. If the subject was an OSM node and that ID is known, a direct lookup comes first. Hiding the ID here tests fallback methods.

## Two cases to run before reading further

The examples below refer to real mapped crossing tags. The endpoints are OSM node IDs. The number of vertices counts both ends. Path order diagrams in the HTML edition are schematic. Raw metric coordinates are in the bundle.

| Original crossing | Landmarks | Later result |
|---|---|---|
| [2726241652](https://www.openstreetmap.org/node/2726241652/history) | 5635157818 and 4428237522 | The chain grew from five to six vertices. The role method located the same node in fourth position. |
| [2910186907](https://www.openstreetmap.org/node/2910186907/history) | 2910186905 and 2910186909 | Five vertices remained. Both heuristics picked 1547264936. The journal command detects the ID change and requests review. |



This is the counterexample I would keep in every regression suite. Even perfect agreement between position and role can conceal a change of subject. Conversely, a changed source identifier alone does not prove demolition.

# What the literature and implementations offer

## Why a sidewalk needs its own network

[Rhoads and colleagues’ review](https://researcher.itu.dk/ws/files/101625087/rhoads2023snr.pdf) discusses how the definition of a sidewalk network depends on what people need to do with it. Opposite sides of a street may have very different accessibility. [OSM mapping practice](https://wiki.openstreetmap.org/wiki/Sidewalk) supports sidewalk properties attached to a road and separately drawn paths. A road-level assertion of sidewalk presence on the left does not locate a particular tactile strip. Even [a tag naming the associated street](https://wiki.openstreetmap.org/wiki/Key%3Ais_sidepath%3Aof%3Aname) does not give a unique section or side. In Santiago, an intersecting street name can be useful evidence while being the wrong name for the street being followed.

[OpenSidewalks](https://github.com/OpenSidewalks/OpenSidewalks-Schema) provides a strong precedent for treating pedestrian paths as explicit edges and giving features typed roles. Its [mapping task generator](https://github.com/OpenSidewalks/opensidewalks_cli) groups work around intersections and sidewalk blocks. A useful contributor workflow would let a mapper see both ends of a crossing and its approaches together. [Project Sidewalk](https://kotarohara.com/publications/project-sidewalk-a-web-based-crowdsourcing-tool-for-collecting-sidewalk-accessibility-data-at-scale-1) studies label quality, including human disagreement. Contributor agreement about an obstacle and agreement about which curb it belongs to are separately testable.

Chile’s [MINVU accessibility guide, section 2.2.3](https://csustentable.minvu.gob.cl/wp-content/uploads/2018/08/GUIA-ACCESIBILIDAD.pdf) illustrates why the distinction matters locally. A vereda, rebaje de solera, crossing, detectable surface and inclined ramp participate in a common crossing movement. A measured ramp slope describes a particular surface. It cannot be applied to every part of that movement. The guide informs our vocabulary. This study does not assess compliance or certify a route.

## Adjacency, connectivity and movement

| System | Design to reuse | Mistake to avoid |
|---|---|---|
| [Overture segments and connectors](https://docs.overturemaps.org/guides/transportation/segments-and-connectors/) | Connect records through explicit references at specified positions. | Treating a line intersection on screen as a shared vertex. |
| [Lanelet2 routing graph](https://github.com/fzi-forschungszentrum-informatik/Lanelet2/blob/master/lanelet2_routing/include/lanelet2_routing/RoutingGraph.h) | Keep adjacency, possible movements and conflicts distinct. | Assuming geometrically adjacent lanes or areas are traversable. |
| [OSMnx](https://osmnx.readthedocs.io/en/latest/getting-started.html) | Simplify interstitial geometry while retaining complete shapes. | Deleting an interstitial vertex carrying a meaningful observation. |
| [osm2streets](https://github.com/a-b-street/osm2streets/blob/main/docs/how_it_works.md) | Distinguish road sections and intersection types in an intermediate model. | Giving every data segmentation point the identity of a physical junction. |
| [IndoorGML 2](https://docs.ogc.org/is/22-045r5/22-045r5.pdf) | Keep a graph of spaces and transitions alongside their geometric cells. | Inferring a passage through a wall because two rooms share it. |
| [GeoSPARQL 1.1](https://docs.ogc.org/is/22-047r1/22-047r1.html) | Express geometric predicates such as touching with explicit semantics. | Substituting a topological geometry predicate for a mobility rule. |

For Open RM, a point may be an essential *selection landmark* even if a routing engine would collapse it. Keep a mapping from derived edges back to original ordered segments. In 0.3 independent records sharing a node connect explicitly. Parallel records remain distinct. Edge direction records traversal relative to digitization. The graph is undirected for incident sidewalk analysis. Walking permissions, barriers, signal timing and wheelchair reachability are outside its semantics.

## Matching at unequal levels of detail

[IGN multi-scale matching experiments](https://www.isprs.org/proceedings/xxxvi/2-W40/92_XXXVI-2-W40.pdf) address the practical case where the other network has no equivalent object. The [road conflation literature](https://mediatum.ub.tum.de/doc/1310567/1310567.pdf) describes one-to-many and many-to-many correspondences. [Identification of counterpart paths](https://www.sciencedirect.com/science/article/pii/S0198971520303215) treats movement through a chain as a unit of comparison. [Ahmed et al.](https://arxiv.org/abs/1309.6131) compare street maps through sets of paths, bringing geometry and connectivity together. Together they motivate allowing a chain of new edges to stand in for an old segment and explicitly retaining an unmatched state.

A shortest path is convenient for travel planning. It can erase an equally plausible alternative for identification. We enumerate simple paths and preserve parallel edge keys. [NetworkX’s documentation](https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.simple_paths.all_simple_edge_paths.html) explains the combinatorial growth and how parallel edges yield separate paths. Search limits therefore belong in the result contract. In this implementation a unique result is always relative to the edge horizon. Exhausting the separate work budget produces incomplete, even if a plausible path was already found.

Neighborhood refinement is a complementary idea. [Weisfeiler–Lehman implementations](https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.graph_hashing.weisfeiler_lehman_graph_hash.html) iteratively summarize neighbor labels. We tested a small, interpretable variant consisting of degree, a multiset of neighbors’ degrees and counts of typed incident edges. We did not implement full WL refinement. Repeating a local pattern on every block makes very similar signatures. A unique digest of the input would still be a poor persistent identifier because changing nearby data changes the input.

## Matching meanings across models

[Geographic similarity research](https://josis.org/index.php/josis/article/view/11) asks how similarity rankings should be interpreted for a particular task. That question is central to migration. A sidewalk line and a sidewalk area may both be appropriate for a clear-width observation and neither may be appropriate for the height of a particular curb.

The [SOSA/SSN model](https://www.w3.org/TR/2026/WD-vocab-ssn-2023-20260929/) distinguishes an observed property and its feature of interest. The linked edition is a draft. [SKOS](https://www.w3.org/TR/skos-reference/) distinguishes transitive exact concept mappings from weaker ones. Its mapping relations concern concepts, and assigning two features the same class is insufficient evidence of object identity. [SHACL](https://www.w3.org/TR/shacl/) gives a useful pattern for distinguishing validation failures from inferred facts. Here Python validates journal entries and ASP adjudicates supplied comparisons. These are local rules. No RDF or SHACL implementation is required.

[CityGML 3](https://docs.ogc.org/is/20-010/20-010.pdf) distinguishes transportation spaces from surfaces such as TrafficArea. [CityJSON](https://www.cityjson.org/specs/) maps geometry elements to semantic surface records. A surface number provides a useful locator inside a fixed geometry. A new tessellation can renumber everything. A later selector should use the immutable mesh reference for replay, and the measured role, supporting landmarks and vertical frame for reattachment. This prototype exercises the latter decision with an external face label and a projected proxy. It does not open a mesh.

# Implementation contracts

## Two new selectors

**rm:between:1** is bound to a versioned line record. The selector stores the ordered node IDs, first and last landmark indices, selected index and role. These allow replay of the original point even if no target is found. The revisit command verifies the captured coordinates and IDs against the supplied source snapshot. It checks that the original role was unique in the open bracket. It then hides the middle ID during search and compares IDs afterward. Different IDs trigger review.

**rm:role:1** references a versioned facet assertion. A facet states which part of a record describes a particular role, corridor, pair of landmarks, side, level and support such as the through-zone. It carries an evidence reference and applicability dates. It can be withdrawn for a subinterval independently of the observation. This release supports observations applying to a whole bracket. Partial spatial overlap gives no automatic inheritance.

Both selectors enter the existing v3 JSON Lines journal and SQLite projection. Old selector types still load. Resolve evaluates a release at an effective date and a knowledge revision. Revisit is a separate historical comparison between two frozen OSM releases. Neither command creates entity links. Withdrawing a source facet prevents its use by resolve but does not retract an independently asserted identity link. The caller must review those dependencies.

## Conditions and knowledge states

For each possible later facet compute six tests. They ask whether the property is appropriate for its role and carrier, whether the corridor is the same, whether the ordered landmarks agree up to reversal, whether the side agrees after orientation correction, whether levels agree and whether the measured scope agrees. Reversing the anchors swaps left and right. The source and target each express side relative to their own corridor orientation. A polygon’s winding order has no bearing on which side of a street it occupies.

Each test can agree, disagree or be unknown. One disagreement blocks the candidate. All six agreements qualify it. With no disagreement but incomplete information it remains possible. The policy is deliberately conservative.

| Fully supported | Possible with missing evidence | Result |
|---|---|---|
| 0 | 0 | Unresolved |
| 0 or 1 | At least 1 | Review |
| 1 | 0 | Proposal |
| 2 or more | Any | Ambiguous |

The decision in roles.lp was compared with Python on all 729 single-candidate truth vectors and 121 lists of zero to four candidates drawn from three representative states. The two implementations initially disagreed about unknown evidence. The corrected Python implementation passes all 850 comparisons. This tests the decision from supplied facts. It cannot establish whether a contributor correctly assigned a corridor or whether every possible alternative was enumerated.

## Which attributes can travel?

| Attribute in the example vocabulary | Permitted carriers with the right role |
|---|---|
| Clear width | Road-side reference, walk line, walk area, walk face |
| Walking surface material | Walk line, area or face |
| Curb height | Curb line, explicit curb boundary or curb face |
| Ramp slope | Ramp line, area or face |
| Wall material | Wall line or face |

These choices are deliberately narrow project policies. A calibrated width originally reported against the side of a road may transfer if the same through-zone is identified. A plain sidewalk-presence tag cannot generate a width. A surface-material assertion can refer to an entire walkway and still fail to identify a curb. Meanings of measurements, units and sampling procedures must remain consistent. The role matrix does not convert units or reconcile different survey protocols.

The synthetic width example follows a road-side reference to a reversed line, an area and an external face locator. A ramp, opposite sidewalk, elevated walkway, partial span and different support zone are rejected for independent reasons. A competing area produces ambiguity. A dated withdrawal resolves it only in the first half of 2024. An otherwise plausible area with a missing level sends the decision to review. The face is a symbolic test reference. This is an executable contract for declared correspondences, not an algorithm for discovering a 3D mesh association.

# Evidence from Santiago

## How the comparison was built

I verified the two [Geofabrik Chile extracts](https://download.geofabrik.de/south-america/chile.html) against the checksums saved with 0.2. For January 1, 2024 and December 25, 2026 the sidewalk sample contains open highway=footway ways with footway=sidewalk, excluding areas. The first node must be inside 70.85–70.45° W and 33.65–33.30° S. Coordinates are projected to EPSG:32719 and rounded to millimetres. This is a Santiago window, not a complete RM inventory.

The incident-edge extraction uses a 0.02° buffer on first-node selection, a defined list of road types and selected pedestrian, step and cycle paths. Node tags are clipped to the original box. A crossing name is any named road sharing a node with an incident crossing way. Several may apply. This can capture unrelated roads on long ways, and missing context can arise at the window edge. The scripts retain the data needed for the comparisons. No raw contributor identities, GPS traces or PBF files are bundled.

| Mapped quantity | 2024 | 2026 |
|---|---:|---:|
| Sidewalk ways | 6,906 | 11,467 |
| Distinct sidewalk vertices | 36,794 | 63,501 |
| At least one of four roles | 6,596 | 13,946 |
| Incident crossing edge | 3,529 | 7,827 |
| Explicit crossing point | 2,829 | 5,772 |
| Curb indication | 764 | 2,080 |
| Incident steps edge | 222 | 310 |
| At least one crossed-road name | 3,461 | 7,446 |

Roles overlap. A crossing contact is an incident crossing edge. A crossing point is a highway=crossing tag. A curb uses barrier=kerb or a positive kerb tag. [OSM’s curb vocabulary](https://wiki.openstreetmap.org/wiki/Key%3Akerb) is relevant to interpreting those tags. No categorical curb value is treated as a measured height. An increase in mapped features combines mapping effort, edits, coverage changes and possible physical changes. It cannot measure construction.

## Semantic drift at stable identities

There were 34,506 shared IDs. The following changes occurred on that same set. A lost signal means absent in the extracted context. An actual removal in the world would need independent evidence.

| Signal | Present and unchanged | Added | Lost | Present but changed |
|---|---:|---:|---:|---:|
| Crossing contact | 3,367 | 384 | 122 | — |
| Crossing point | 2,520 | 746 | 4 | — |
| Curb indication | 749 | 21 | 7 | — |
| Steps contact | 211 | 5 | 6 | — |
| Crossed-road name set | 2,968 | 379 | 138 | 316 |
| Raw kerb:height value | 167 | 2 | 3 | 1 |
| Raw tactile_paving value | 220 | 6 | 3 | 0 |
| Raw level value | 17 | 0 | 0 | 0 |

The first four rows are Boolean. A change between two curb subtypes is invisible in that representation. Only 17 shared vertices carried a level value in both extracts. An unknown level must not silently become zero. At the same time, requiring a known level everywhere would withhold nearly everything. Require it where the consequence of a mistake warrants it, or supply a separately documented inference from a better source.

## Experiment 1 · Find the old vertex among nearby candidates

The source ID is hidden from candidate ranking. We compare all later sidewalk vertices within 8 m, using actual distances and a grid index. We report whether the proposed ID equals the source ID. No method sees the true displacement category in advance. The candidate pool contains the correct ID for the stable and moved groups. It cannot contain it for the far and absent groups. These are tests of **identifier continuity** in a chosen sample. A different ID can still represent the correct physical feature.



For the 2,801 surviving vertices displaced more than 0.5 m and at most 8 m, results were as follows. Withheld includes ties, missing candidates and explicit review.

| Method | Recovered | Different ID | Withheld |
|---|---:|---:|---:|
| Nearest | 2,597 | 204 | 0 |
| Nearest with margin | 2,532 | 160 | 109 |
| Local graph structure | 2,602 | 114 | 85 |
| Incident roles and street evidence | 2,603 | 131 | 67 |
| Combined score | 2,634 | 108 | 59 |
| Filter first | 2,607 | 113 | 81 |
| Filter with neighbor anchors | 2,637 | 106 | 58 |
| Require two shared neighbors | 1,418 | 0 | 1,383 |
| Cautious | 2,550 | 76 | 175 |

**What the overall ranking hides.** For the 761 moved vertices with at least one old role, the combined score found 741 and proposed 12 different IDs. Nearest found 717 and proposed 44 different IDs. But for 31,530 stable vertices nearest recovered every ID, while the combined score changed 17 to another ID. Filtering out candidates with missing or conflicting attributes before ranking caused 69 different-ID proposals in that stable group. It let a weaker neighboring candidate replace the obvious geographical match.

The cautious variant was designed after seeing that failure. It returns review if the best combined match or a closest point fails the role, name or level checks. A combined winner farther away than the closest also requires two shared immediate neighbors. It made no different-ID proposals in the stable group, at a cost of 242 withheld cases. It is exploratory and evaluated on the same examples, with no independent validation.

**Out-of-set test.** Among the 2,288 absent source IDs, nearest still proposed 872 alternatives. The combined score proposed 822, cautious proposed 623 and two shared neighbors proposed 44. For 175 surviving IDs displaced beyond 8 m, nearest proposed 62 other nodes. This is why zero mismatches within a favorable subset cannot justify automatic reattachment.

### Reproducing the scores

All nine methods use the same positions. Nearest withholds exact ties. The other methods withhold if the top two costs differ by at most 0.5. The margin-only baseline isolates that effect. These costs are engineering choices, with terms in distance-equivalent score units.

- Structure adds the absolute incident-degree difference and half the L1 distance between histograms of sidewalk neighbors’ incident degrees.
- Role adds twice the cardinality of the symmetric difference in the four roles, half the L1 difference of incident edge-type counts, and four for disjoint nonempty crossed-road name sets.
- Combined adds both terms to distance. Filter first removes candidates losing a source role, having conflicting known levels or disjoint nonempty road names. Anchors further adds four per surviving immediate source neighbor missing from candidate adjacency. Two requires at least two shared neighbors after filtering.
- The cautious rule first checks the unfiltered combined ranking as described above. The name test compares raw extracted strings. No name translation, historical name resolver or learned probability model is involved.

These results are paired observations. Nearby vertices often move together, so treating 36,794 vertices as independent trials would exaggerate precision. The overall nearest baseline is unusually strong because most vertices are stationary. A new benchmark should withhold entire geographic areas and subsequent releases, then score physical correspondence using blinded reviewers.

## Experiment 2 · Resolve a chain spanning multiple records

For each old vertex having exactly two distinct sidewalk neighbors that both survive, hide the middle ID and find all simple paths between those controls up to eight edges. A 400-state exploration budget protects the prototype from branch explosion. Propose a vertex only on one path with exactly one interior node. Search never joins two unconnected coordinates by proximity.

| Source status | Same ID | Different ID | Several possibilities | No answer | Incomplete |
|---|---:|---:|---:|---:|---:|
| Stable | 20,414 | 1 | 2,513 | 1,422 | 7 |
| Moved more than 0.5 m | 1,070 | 1 | 194 | 354 | 0 |
| Missing from later sample | 0 | 59 | 20 | 562 | 0 |

The moved row includes long displacements. Of the recoveries, 1,364 crossed more than one way record on the later path. This is a practical benefit over searching inside a fixed way. The two mismatches with surviving IDs are also revealing. Source nodes 9319666033 and 9319666048 were redirected to 9319672967 and 9319672968 respectively. Local topology by itself did not preserve either identity.

## Experiment 3 · Select a role inside a longer bracket

Take a five-vertex window in the old way. Preserve the two outer IDs as landmarks. Choose a role of the central node in this priority order — curb, crossing contact, steps contact, crossing point. Require that the two immediate neighbors lack that chosen role, five distinct nodes and surviving outer IDs. Keep the first eligible window per central vertex in input order. This yields 960 old targets. The selection favors cases where a role was already informative at capture.

Compare two methods on the same bounded search. The index baseline requires one five-vertex path and selects its middle. The role method requires one path and one interior node with the selected role. Neither method sees whether the middle ID survived when proposing.

| Status | Index baseline | Role selector |
|---|---:|---:|
| Recovered out of 916 surviving | 651 | 735 |
| Different ID among those surviving | 5 | 0 |
| Withheld among those surviving | 260 | 181 |
| Proposed another ID out of 44 missing | 3 | 2 |
| Withheld among those missing | 41 | 42 |

Of the 916 surviving targets, both methods recovered 624. The role method recovered another 111. It lost 27 that the index method recovered, for a net gain of 84. The 181 withheld cases comprise 144 ambiguities, 36 unresolved and one incomplete. The 735 successes include 463 crossing points, 201 crossing contacts, 47 curb indications and 24 steps contacts. These role counts reflect selection priority. They cannot be interpreted as population frequencies.

This is the case for preserving multiple selectors. A sequence position is an inexpensive replay hint, a named role helps through densification, and the old node ID offers a direct check within OSM. Their errors can be correlated. The two missing-ID proposals from the role selector were also chosen by the index baseline. Agreement did not independently confirm either.

# Recommended use and migration

**Accept direct identifiers as evidence of record continuity.** Compare geometry and role changes even on an ID hit. A record’s role can change under the same ID. An old accessibility observation should retain its original date and evidence.

**Keep topology as explicit evidence.** Save the capture landmarks, the selected role, the route direction and the version of the integration that mapped vendor-specific names into those roles. Store intermediate network references as a set of competing paths, including the incomplete-search flag. Retain where an earlier decision failed. The graph commands are diagnostic and propose candidates. The archive comparison can detect an ID mismatch. A human or an independent decision system remains responsible for a new binding.

**Check property compatibility before crossing representations.** A sidewalk line, polygon and 3D face can support the same measurement only under explicit assertions about scope. The labels in the example are declared. The prototype does not infer a common corridor from a street name or identify a mesh face from coordinates alone. The next most useful field dataset would include side, exact landmarks, the width definition, level, a local diagram and an independently verified physical referent at a later date.

**Track changes to alternatives.** A new edge between landmarks can invalidate a formerly unique path even when its vertices are untouched. A cached path answer therefore depends on reachable adjacency within the search horizon, including exits explored and rejected. A new candidate facet with unknown level can change a proposal to review. Cache by source, release, time, policy and candidate domain, and invalidate positive and negative dependencies. The current implementation recomputes these searches on demand. The earlier incremental cache still covers explicit observation links.

**Separate physical validity from recording time.** The role fixture changes its mind about June when later assertions arrive. The source observation stays immutable. Carry ordered commits, facets, support identifiers, candidate evidence, invalidations and unresolved cases to a new backend. Require equality of historical answers under the same search settings. A future specification could add a separately versioned acceptance assertion with reviewer and reason.

## Reproducibility

The 0.3 archive includes all four graph inputs, checksums, extraction code, benchmarks, logic, examples and an offline test suite. Its README describes commands. The three new result CSVs reproduced byte for byte. The 54 unit tests cover the earlier kernel and geometry logic plus path branching, parallel edges, disconnected controls, reversal, search limits, semantic disagreement, unknown evidence, journal replay and the two actual crossing histories.

Literature coverage ranges from abstracts and accessible excerpts to full standards, implementations and project documentation. The comparisons benchmark our own algorithms. None of the external packages is claimed to have been benchmarked as an end-to-end matcher. OSM excerpts and derivative tables are based on [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright) via Geofabrik under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). The road-to-face example is synthetic. This release is an engineering research prototype with no public software license selected.

