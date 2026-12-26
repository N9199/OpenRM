---
title: "Open RM · Finding the same stretch of sidewalk"
subtitle: "Geographic selectors, executable rules and the limits of automatic reattachment"
date: "Research and implementation · 0.2 · 26 December 2026"
lang: en
---

# The result

**Keep the original selection reproducible. Ask separately where a later map should display it.** A measured curb can outlive the line used to capture it, the direction of that line and the mapping convention that put it there. A correction to the map can also reveal that the original attachment was wrong.

The most useful finding in Santiago was a reversal in the rankings. Projection was excellent when the selected geometry stayed in place. When the corresponding stretch moved more than half a metre, a simple fraction along the old way recovered more of our test intervals than projection. The user cannot know this displacement before establishing the correspondence. Choosing whichever method wins each row would use information unavailable in practice.

The prototype accepts a typed selector, reconstructs its original geometry and produces ranked alternatives on supplied records. Its answer can also be ambiguous or empty. A proposed correspondence never silently changes the observation, entity attribution, side or time interval. The sample uses [OSM way 585754458](https://www.openstreetmap.org/way/585754458/history) and an invented curb height. The sidewalks and map edits in the benchmark are real. There is no surveyed reference set of physical curbs.

## One real reversal

In the January 2024 extract a sidewalk ran for about 119 m. In December 2026 its node order had reversed, with a short extension at the new beginning. An interval chosen 20–40 m along the original is now traversed from about 101.683 m down to 81.683 m. An observation on the left of the old direction is on the right of the new one. Merely sorting the two output numbers would lose the traversal direction.

<figure><svg viewBox="0 0 700 326" role="img" aria-label="The selected sidewalk segment retains its location when the way reverses."><text font-weight="600" font-size="17" fill="#183946" x="18" y="24">2024   ·   20 → 40 m</text><path d="M646.3171199998562,31.947220002152008 L290.21225999993976,106.19901999825612" stroke="#547483" fill="none" stroke-width="6" stroke-linecap="round"/><path d="M290.21225999993976,106.19901999825612 L67.6809599999513,149.43040000222624" stroke="#547483" fill="none" stroke-width="6" stroke-linecap="round"/><circle cx="646.3171199998562" cy="31.947220002152008" r="6" fill="#133743"/><circle cx="290.21225999993976" cy="106.19901999825612" r="6" fill="#133743"/><circle cx="67.6809599999513" cy="149.43040000222624" r="6" fill="#133743"/><path d="M548.8087199998562,52.265620002152005 L451.30031999985624,72.58402000215202" stroke="#de752d" fill="none" stroke-width="12" stroke-linecap="round"/><path d="M335.21225999993976,97.19901999825612l22,-14 v19 z" fill="#10695c" transform="rotate(0 335.21225999993976 97.19901999825612)"/><text font-weight="600" font-size="17" fill="#183946" x="18" y="181">2026   ·   101.68 → 81.68 m</text><path d="M52.39733999986318,309.1544599988498 L67.6809599999513,306.43040000222624" stroke="#547483" fill="none" stroke-width="6" stroke-linecap="round"/><path d="M67.6809599999513,306.43040000222624 L290.21225999993976,263.1990199982561" stroke="#547483" fill="none" stroke-width="6" stroke-linecap="round"/><path d="M290.21225999993976,263.1990199982561 L646.3171199998562,188.947220002152" stroke="#547483" fill="none" stroke-width="6" stroke-linecap="round"/><circle cx="52.39733999986318" cy="309.1544599988498" r="6" fill="#133743"/><circle cx="67.6809599999513" cy="306.43040000222624" r="6" fill="#133743"/><circle cx="290.21225999993976" cy="263.1990199982561" r="6" fill="#133743"/><circle cx="646.3171199998562" cy="188.947220002152" r="6" fill="#133743"/><path d="M548.8087199998562,209.265620002152 L451.30031999985624,229.584020002152" stroke="#de752d" fill="none" stroke-width="12" stroke-linecap="round"/><path d="M112.6809599999513,297.43040000222624l22,-14 v19 z" fill="#10695c" transform="rotate(180 112.6809599999513 297.43040000222624)"/></svg><figcaption>OSM way 585754458 · Orange marks the same 20 m stretch in each extract. Green arrows indicate the way direction. North is up. © OpenStreetMap contributors, ODbL.</figcaption></figure>

One may want a sign to stay at its measured coordinates, a curb observation to follow a revised outline or a maintenance restriction to stay at chainage 20–40. The very same original numbers support three different requests. A selector needs a declared intent.

# What counts as an executable standard?

There are three contracts in this project. The first defines the language of the rules, the second defines the meaning of our predicates and the third describes the bytes we exchange.

| Contract | Current implementation | Reuse and limits |
|---|---|---|
| Logic | ASP-Core-2 subset in semantics.lp and selection.lp | A third-party grammar parses both. Clingo computes answers. |
| Input and output | Ground facts plus named relations for answers | Predicate meaning belongs to this project. Clingo display instructions live separately in display.lp. |
| History | Versioned JSON Lines with a SQLite projection | Project-specific, decoded by rm.py. Existing v1 histories still work. |
| Geographic location | A selected interval of a versioned directed path in metres | Draws on linear referencing. No claim of ISO encoding or W3C conformance. |
| Numeric search | Python geometry and distance calculations | The logical decision starts after candidate generation. The numeric algorithms remain outside ASP. |

[Calimeri et al.](https://www.cambridge.org/core/journals/theory-and-practice-of-logic-programming/article/abs/aspcore2-input-language-format/292E52334010C1F62E4469ABCD66228E) define a standard input language for answer set programming. Its [published grammar and semantics](https://arxiv.org/pdf/1911.04326) cover the finite rules we need. The [Clingo language guide](https://potassco.org/guide/language/) separately documents output control. The old file mixed the two. In a direct test the [tree-sitter ASP-Core-2 grammar](https://docs.rs/tree-sitter-aspcore2/latest/tree_sitter_aspcore2/) flagged errors on the old combined file and parsed the rules after the display directives were removed. This is stronger evidence than a filename extension. A parser cannot establish equivalent behavior of all solvers. The tests use one solver.

A concrete interface for another solver is to provide facts of the form cost(candidate, errorInMillimetres) and gap(500). Each candidate identifier denotes a specific oriented interval, including the particular visit to a looping geometry. At most one cost is supplied per candidate. There must be exactly one nonnegative gap. For a finite input let m be the minimum cost and let S contain every candidate costing at most m + gap. Empty input returns unresolved. A singleton S gives a proposal, and any larger S produces a contested selection. The Python name for contested is ambiguous. This is an absolute margin, with equality included. Costs are rounded to integer millimetres for comparison. They are residuals under the chosen metric, never probabilities or claims of survey accuracy.

The executable rules express those conditions in stratified relational form. The independent test covers all ordered lists of zero through three candidates with scores from {0, 1, 499, 500, 501, 1001}, using a 500 mm gap. It checks 259 decisions, including ties and both sides of the threshold. The earlier 54 temporal queries still agree. These checks say nothing about candidates excluded by the geometry search.

# Prior work and what to adopt

## Durable references to mutable resources

The [W3C Web Annotation Data Model](https://www.w3.org/TR/annotation-model/) separates the resource, its state and the selection within it. Its distinction between selecting by position and selecting by quoted material is useful here. A path interval is like a text position. The captured shape plus its surrounding context plays the role of a quotation. Two similar shapes in a repeated street layout create the same difficulty as a repeated sentence. [Hypothesis](https://web.hypothes.is/blog/fuzzy-anchoring/) describes its strategy for recovering annotations when textual positions drift. [Allmaps](https://docs.allmaps.org/georeference-annotations) demonstrates how annotations can carry control points between a digitized map and geography.

Use the positional selector for exact replay against a pinned version. Use the shape as independent search evidence. Keep the association with today's entity in its own assertion. If the source is no longer retrievable, an ID alone cannot regenerate the quote. The current journal stores the original coordinates. An externalized implementation must retain a dereferenceable snapshot or materialize the fragment and enough context.

## Linear referencing systems

[ISO 19148:2021](https://www.iso.org/standard/75150.html) defines the conceptual schema for locating something by measurement along a one-dimensional object and optionally an offset. [OGC LandInfra](https://docs.ogc.org/is/15-111r1/15-111r1.html) makes the roles of linear element, method and measured value explicit. The public ISO scope and LandInfra model informed this review. We did not audit the full paid ISO text or implement a conformance suite.

The [enterprise LRS literature](https://rosap.ntl.bts.gov/view/dot/4813/dot_4813_DS1.pdf) gives anchor points and sections their own role. This is attractive for a government-maintained route network. A route's chainage can survive replacement of its digitized edges. A kilometre post may not coincide with a kilometre of current cartographic length. The linear datum needs stewardship, versioning and calibration. A local object measured in a phone survey rarely comes with that infrastructure.

[ArcGIS event behavior](https://pro.arcgis.com/en/pro-app/2.7/help/production/roads-highways/what-is-event-behavior.htm) maps the distinction directly to update operations. A location can remain geographically fixed, preserve its measure or stay attached to a referent. This is the strongest operational precedent for making intent an explicit input. A road realignment can have a different consequence for a speed restriction and a drainage inlet at exactly the same original position.

| Representation | Useful property | Counterexample |
|---|---|---|
| Distance from start | Extending the far end does not move the selected location | A new section at the beginning shifts every old station |
| Fraction of total length | Stable under uniform scaling with unchanged origin and direction | A local detour alters fractions everywhere |
| Measure M | An authority can assign a route-specific calibrated coordinate | Repeated measures can return several locations |
| Two referents plus local fraction | Remote edits need not affect the local selection | Independent motion inside the bracket remains unknown |
| Geographic shape | Independent of digitization order and arbitrary segmentation if paths can be assembled | A moved curb and a new parallel curb can exchange rank |
| Topological role | Can transfer a node when ordered neighbors survive | A replacement can occupy the same slot |

[Overture](https://docs.overturemaps.org/guides/transportation/linear-referencing/) uses fractional positions to limit fragmentation when a property varies over part of a road. That works for describing a specific release. It does not settle whether to reuse the same fraction in a subsequent release. [OpenDRIVE](https://publications.pages.asam.net/standards/ASAM_OpenDRIVE/ASAM_OpenDRIVE_Specification/v1.9.0/specification/09_geometries/09_02_road_reference_line.html) illustrates the centrality of a directed road reference line, while [OSM](https://wiki.openstreetmap.org/wiki/Directional) defines sides using the direction of the way. Record what the carrier is. Left of a road centerline differs from left of the sidewalk centerline. [OpenSidewalks](https://github.com/OpenSidewalks/OpenSidewalks-Schema) treats pedestrian paths as network edges in their own right.

## Implementation details that affect correctness

[PostGIS ST_LineLocatePoint](https://www.postgis.net/docs/ST_LineLocatePoint.html) returns a fractional location based on closest position in 2D. [ST_LocateAlong](https://postgis.net/docs/ST_LocateAlong.html) uses measures and permits offsets. Treating one as an inverse of the other requires a calibration and uniqueness assumption. [JTS LengthIndexedLine](https://locationtech.github.io/jts/javadoc/org/locationtech/jts/linearref/LengthIndexedLine.html) exposes locations after a previous occurrence on a line. [GTFS shape_dist_traveled](https://gtfs.org/documentation/schedule/reference/) helps distinguish progression along a route that crosses or retraces itself. A single closest coordinate can lose the visit index.

An interchange adapter must also preserve coordinates. The spatial examples use projected E/N metres in EPSG:32719. Although the journal uses familiar coordinate arrays, these projected records do not constitute [RFC 7946 GeoJSON](https://www.rfc-editor.org/pdfrfc/rfc7946.txt.pdf). A web export must transform coordinates explicitly. Source chainages need their original metric, even when a viewer displays longitude and latitude.

## Linking independent networks

[OpenLR](https://www.openlr.org/location-referencing/), its [white paper](https://download.tomtom.com/open/banners/openlr-whitepaper_v1.5.pdf) and [Java implementation example](https://github.com/tomtom-international/openlr/blob/master/openlr-usage-sample/README.md) encode a location using strategically chosen reference points, attributes such as bearing and distance to the next point, and offsets. [SharedStreets](https://github.com/sharedstreets/sharedstreets-ref-system) associates directional references with ordered points and a street network. For a bus corridor exchanged between map providers, test such a decoder before designing an RM-specific network reference. For a two-metre section of a curb, road-class equivalence is weak evidence. Two sidewalks can share the road, bearing and nearby intersections.

[Newson and Krumm](https://www.microsoft.com/en-us/research/wp-content/uploads/2016/12/map-matching-ACM-GIS-camera-ready.pdf) use a hidden Markov model to score routes from a time-ordered GPS sequence. [OSRM Match](https://project-osrm.org/docs/v26.6.1/http) offers an operational trace-matching interface. These methods become relevant when a contributor walks a route. Sampling an existing polyline every metre does not create independent GPS observations. For a future phone application retain measurement times, accuracy and the original track with appropriate consent. This prototype needs no device traces.

[Hacar and Gökgöz](https://www.mdpi.com/2220-9964/8/2/81) study multiple signals in network conflation. A road matching score can combine geometry, connectivity and other features. Here, identity carryover and candidate generation need separate testing. Reusing the label that defines success as a matching feature can make a benchmark tautological. This is why the geometry search never sees the node pairs used to assess it.

## Curves, surfaces and names

[Eiter and Mannila](https://www.kr.tuwien.ac.at/staff/eiter/et-archive/files/cdtr9464.pdf) provide the discrete Fréchet recurrence. It minimizes the largest distance encountered during an order-preserving walk through two sequences. An unordered nearest-point statistic can miss a different visiting order. Work on [partial curve matching](https://cglab.ca/~zarrabi/files/papers/ESA11/frechet.pdf) studies how to find a matching subcurve of a longer curve. The implementation here enumerates projected endpoint candidates and checks those subcurves. It is a heuristic search and can miss the optimal partial match. Its dynamic program computes the exact discrete score on each chosen pair of sample sequences. Densification changes those sequences. It does not compute continuous Fréchet distance.

The [persistent naming problem in CAD](https://www.sciencedirect.com/science/article/pii/S0010448596000401) is closely related. A face can disappear, split or have an index reassigned by a rebuild. A geometric patch and the design operation that created a face provide different evidence. In [CityGML](https://docs.ogc.org/is/20-010/20-010.pdf), semantic wall surfaces make better candidate carriers for measured façade properties than arbitrary triangles. However, a footprint exterior cannot determine which floor or vertical section was measured. [GeoPose](https://www.ogc.org/standards/geopose/) is relevant when position and orientation are known, but a camera pose alone cannot identify a wall.

A future 3D selector should retain an oriented local surface frame, vertical reference, observed patch, uncertainty and a persistent reference to the source surface. Triangle indices or barycentric coordinates are excellent for exact replay on a frozen mesh. Retriangulation requires a new correspondence. The present release handles only horizontal geometry.

# Algorithms in the prototype

## Capturing a path

The observation names a record that already owns its source key, release, CRS and polygon or line geometry. Its selector is a project object.

```json
{"type":"rm:path:1","ring":null,"from_mm":20000,"to_mm":40000,
 "side":1,"intent":"follow"}
```

Ring zero selects the exterior and higher indices select holes. A line uses null. Measures are ordered, relative to original digitization and stored in millimetres. Positive side is left, negative is right, zero is unspecified or on the carrier. No lateral distance is inferred. The source interval must fit within one traversal. A source interval crossing the chosen origin of a ring needs two fragments in this version. A target interval may wrap.

For a path of length L let P(s) give its point at distance s along the digitized polyline. Interpolate the two endpoints and retain all interior vertices. This reconstructs the selected curve at any later date, even if the observation's applicability period has expired. Looking up that archived fragment never reactivates its attribution.

Under pure reversal, the ordered endpoints (a,b) become (L−a,L−b) and the side changes sign. For two control stations mapping u and v to x and y, a local affine calibration maps a station s to x + (s−u)(y−x)/(v−u). The library accepts multiple strictly monotone pieces, including descending ones. It refuses to extrapolate. A folded or branched route requires separate hypotheses.

## Candidate search and abstention

1. Reconstruct the source fragment. For fixed intent return that geometry. For a measure-based intent report needs_calibration. A caller with external control stations can explicitly invoke transfer. The command line handles follow intent with the geometric search.
2. Find local distance minima from each selected endpoint to the candidate path. Keep distinct visits at the same coordinate. For vertices check that no adjacent direction approaches the query. Combine starts and ends, allowing reversal and both arcs around closed rings.
3. The endpoint baseline scores each candidate by its larger endpoint residual. The curve method first excludes length differences exceeding the larger of twice the search radius and 35% of source length. Subdivide edges to at most one metre while keeping original corners. Run the two-row-equivalent dynamic program in linear working space and quadratic time in sample counts.
4. Keep candidates inside the radius and apply the decision rule. Defaults are a 2 m radius and a 0.5 m margin. Distinct close projections on the same way can trigger ambiguity. The score reflects the carrier only. Identical lines representing different levels remain indistinguishable without context.
5. Return the original geometry, ranked candidates, oriented bounds, wrap flag, direction, target-relative side and residual. No new link is created. The caller supplies the target set, so an omitted competitor can change the outcome.

An ordered list of connected fragments can be assembled with join. It requires exact shared endpoints and known traversal order. Discovering a path across several records is a separate graph search problem. A centerline compared to a sidewalk polygon may produce two nearly parallel boundary matches. This requires a decision about what was measured. A side-of-path record does not tell us whether the desired carrier is a curb, a façade edge or the walkable interior.

# Santiago experiments

## Sample and reference labels

From [Geofabrik's Chile extracts](https://download.geofabrik.de/south-america/chile.html) dated January 1, 2024 and December 25, 2026, take open ways tagged highway=footway and footway=sidewalk. Exclude marked areas and missing coordinates. The first node must be within 70.85°–70.45° W and 33.65°–33.30° S. This is a metropolitan window, with boundary effects from first-node selection. Transform to EPSG:32719 and round to millimetres. The sample contains 6,906 and 11,467 paths respectively. Of 6,643 shared way IDs, 3,016 changed in node list or coordinates.

These experiments ask whether a method reproduces a definition of **map continuity**. They do not establish physical truth, survey quality, construction dates, RM-wide coverage or human intent. The same source contributes both versions. Conditioning on surviving IDs makes this easier than transfer between independent maps. The 0.5 m tolerance is an engineering comparison parameter. A few centimetres can matter to accessibility work.

## A · Intervals within individual edges

For each old way, seek an adjacent node pair found exactly once as a pair in the later network in either order. Require both edges to be at least 5 m long. Prefer the longest old edge capped at 40 m, breaking ties by earlier position. Take the middle 60% capped at 20 m. Its proxy successor uses the same fractions **within the surviving node pair**. We hold those IDs back from the geometric method. The whole-way fraction baseline has only the way ID. Ground truth for a displaced interval would depend on the actual measurement's intent.

Of 6,906 old ways, 6,026 qualify. There are 76 reversed pairs and 134 changes of way ID, with 23 in both groups. The geometry matcher considers nearby later ways from a 50 m grid, including alternatives with different IDs. Success means the proxy way, correct direction and both along-path endpoint errors at most 0.5 m. Wrong-way, off, ambiguous and unresolved cases all count against recovery.

| Method | Unchanged · 3,353 | Edited, local movement ≤0.5 m · 1,922 | Local movement >0.5 m · 751 |
|---|---:|---:|---:|
| Whole-way fraction | 3,353 | 1,020 | 270 |
| Distance from origin | 3,353 | 1,354 | 119 |
| External controls excluding the two defining nodes | 821 | 681 | 37 |
| Endpoint projections at 2 m | 3,353 | 1,922 | 135 |
| Curve search at 2 m | 3,353 | 1,922 | 135 |

The edited middle group includes **1,626 cases of exactly stationary endpoints** at reporting precision. Perfect recovery here is a useful regression check. It is weak evidence about a genuinely moved sidewalk. The three columns use the destination to define the strata, which are unavailable when selecting a method for a new case. For the 134 way-ID changes, curve search recovered 104, misplaced 22 and abstained on eight.

<figure><svg viewBox="0 0 700 270" role="img" aria-label="Comparison of within-tolerance matches for edited and moved intervals"><text font-weight="600" font-size="17" fill="#183946" x="12" y="23">Edited · stable selection</text><text font-weight="600" font-size="17" fill="#183946" x="12" y="54">Fraction</text><rect x="123" y="39" width="466" height="18" rx="3" fill="#e2eae9"/><rect x="123" y="39" width="247.30489073881373" height="18" rx="3" fill="#0b7266"/><text font-weight="600" font-size="17" fill="#183946" x="605" y="54">53.1%</text><text font-weight="600" font-size="17" fill="#183946" x="12" y="85">Distance</text><rect x="123" y="70" width="466" height="18" rx="3" fill="#e2eae9"/><rect x="123" y="70" width="328.28511966701353" height="18" rx="3" fill="#a85e21"/><text font-weight="600" font-size="17" fill="#183946" x="605" y="85">70.4%</text><text font-weight="600" font-size="17" fill="#183946" x="12" y="116">Curve</text><rect x="123" y="101" width="466" height="18" rx="3" fill="#e2eae9"/><rect x="123" y="101" width="466.0" height="18" rx="3" fill="#315478"/><text font-weight="600" font-size="17" fill="#183946" x="605" y="116">100.0%</text><text font-weight="600" font-size="17" fill="#183946" x="12" y="158">Moved selection</text><text font-weight="600" font-size="17" fill="#183946" x="12" y="189">Fraction</text><rect x="123" y="174" width="466" height="18" rx="3" fill="#e2eae9"/><rect x="123" y="174" width="167.53661784287615" height="18" rx="3" fill="#0b7266"/><text font-weight="600" font-size="17" fill="#183946" x="605" y="189">36.0%</text><text font-weight="600" font-size="17" fill="#183946" x="12" y="220">Distance</text><rect x="123" y="205" width="466" height="18" rx="3" fill="#e2eae9"/><rect x="123" y="205" width="73.84021304926763" height="18" rx="3" fill="#a85e21"/><text font-weight="600" font-size="17" fill="#183946" x="605" y="220">15.8%</text><text font-weight="600" font-size="17" fill="#183946" x="12" y="251">Curve</text><rect x="123" y="236" width="466" height="18" rx="3" fill="#e2eae9"/><rect x="123" y="236" width="83.76830892143808" height="18" rx="3" fill="#315478"/><text font-weight="600" font-size="17" fill="#183946" x="605" y="251">18.0%</text></svg><figcaption>Share recovered within 0.5 m of the map-derived proxy. Abstentions count against recovery. Each set of bars uses the same eligible cases.</figcaption></figure>

The moved subset exposes why widening the search radius is risky. The sweep generates candidates once at 3 m, keeping that length prefilter fixed, then varies the score cutoff on rounded millimetres. The CLI instead uses the requested radius at both stages. In this experiment the score margin is 500 mm.

| Curve cutoff | Within tolerance | Misplaced | Ambiguous | No match |
|---|---:|---:|---:|---:|
| 1 m | 73 | 440 | 0 | 238 |
| 2 m | 135 | 505 | 0 | 111 |
| 3 m | 156 | 535 | 2 | 58 |

Going from 1 m to 3 m adds 83 recoveries and 95 misplaced proposals. The data also show why confidence cannot be defined by the margin alone. A unique candidate can be badly displaced along the right path. Projection discards the component of motion along a straight line. Sliding a marked patch down an otherwise unchanged straight wall leaves the wall geometry unchanged. No distance function on that wall recovers the slide by itself.

## B · Curves at bends

A straight interval offers little opportunity for a curve metric to help. In this second test take changed ways that retain their ID. Choose the sharpest old two-edge bend between 4 and 60 m with a turn of at least approximately 15° and distinct outer nodes that each occur once on the later way. The middle node can change. Search the whole local network with a 2 m radius. Check oriented measures against the two exterior node positions.

| Among 594 bends | Within | Misplaced including wrong way | Ambiguous | No match |
|---|---:|---:|---:|---:|
| Endpoints | 175 | 68 | 291 | 60 |
| Discrete Fréchet plus length filter | 172 | 62 | 288 | 72 |

The more expensive method reduced misplaced suggestions by six and lost three recoveries. Its benefit is clearest in constructed examples where two paths share endpoints but diverge between them. This result does not justify running it on every feature. The experiment changes both the length guard and the metric. A future ablation should vary them independently. Many ambiguities may be adjacent hypotheses on a single feature. Keeping them visible is safer until we define a domain-specific equivalence for candidate intervals.

## C · Withhold a middle node

Take changed paths with the same way ID where a triple of old nodes occurs uniquely in both versions and the middle remains between the other two. Each adjacent source edge must span at least 1 m. Select one triple per way by maximizing the smaller adjacent length, with later position breaking ties. Use the outer node correspondences as controls. Hide the central correspondence from the estimator while leaving the new path geometry available. The task is to recover the hidden node's **station** to 0.5 m.

| Method | Within of 1,865 stable | Within of 314 moved | Misplaced among moved | Abstained among moved |
|---|---:|---:|---:|---:|
| Fraction along the way | 985 | 71 | 243 | 0 |
| Fraction with direction corrected | 989 | 74 | 240 | 0 |
| Project old coordinate | 1,865 | 97 | 217 | 0 |
| Interpolate station between controls | 1,651 | 101 | 213 | 0 |
| Interpolate displacement, then project inside bracket | 1,653 | 102 | 212 | 0 |
| Require agreement between station transfer and projection | 1,648 | 67 | 128 | 119 |
| Select the only interior vertex when unique | 1,480 | 244 | 0 | 70 |

The last result has a built-in advantage. We conditioned the sample on survival and on the middle remaining between its neighbors. With one interior vertex, the answer follows from the selection criteria. This test tells us how often that condition occurs, with **no independent evidence of precision**.

## D · Remove the survival assumption

Now include every eligible triple on the changed same-ID ways with unique old nodes and surviving outer nodes, regardless of what happened to the middle. The unit is a triple, so counts are correlated within ways. Under the one-interior-vertex rule, 13,162 proposals recovered the old middle ID. The rule withheld 1,561 when the old middle was still present and 377 when it was missing.

**Of 443 triples with a missing middle ID, 66 still produced a proposed replacement.** Such a proposal could represent a new node at the same physical location or a different physical feature. Without more evidence those alternatives are indistinguishable. Treat rank as a review hint and keep the older node ID if known. For identity of the source node itself, a different ID cannot count as a recovery.

# Recommended implementation path

1. **Capture once.** Keep original record, selected metric, oriented bounds, side, intent and source version. If field evidence is available, preserve its separate measured position, horizontal and vertical uncertainty, direction and time. Never assign the accuracy of a map line to a phone observation.
2. **Use controlled transfers first.** Check surviving anchors and authoritative calibration where available. A documented edit operation can provide a mapping across a split or reversal. Keep its source and applicable dates. Projection is a useful baseline for local stability. Add an ordered shape comparison when plausible alternatives have similar endpoints.
3. **Preserve disagreement.** Offer a review queue showing the original, competing later geometries, side changes and reasons. Require stronger verification for accessibility barriers than for decorative rendering. Keep a decision about the depicted real-world entity separate from the decision about the geometric fragment.
4. **Make a later binding independently versioned.** An accepted display binding needs the observation ID, target record version, oriented interval or path, inference method and parameters, reviewer, validity and knowledge revision. This is a proposed addition. The current locate command is read-only. It returns a hypothesis for archived evidence, even if the claim is no longer active.
5. **Invalidate alternatives too.** Cache a proposal against the source version, relevant spatial cells, eligible target versions, transformation configuration, algorithm and policy. A new nearby line must cause reconsideration even when the previous winner is unchanged. Include old and new search envelopes on movement. A future network decoder must also cover searched graph paths. This release recomputes geometry on request.

The next dataset worth collecting is an adjudicated set of actual relocations, corrections, remappings and negative examples across several comunas. Sample difficult cases deliberately and reserve unseen places and later edits. Label separately whether the source records correspond, whether the physical object persisted and whether this particular observation transfers. Include stacked pedestrian levels, ramps, complex crossings and sidewalk-to-area conversions. Evaluate selective error against coverage within each class and publish unresolved cases. Until then no measured percentage here justifies autonomous transfer of public accessibility information.

## Reproducibility and rights

The companion archive includes the code, executable rules, extracted paths, result tables, the reversal fixture and instructions. The two original PBF files are identified by SHA-256 digests. Both main interval and middle-node CSVs reproduced byte for byte on rerun. Direction, ring seams, parallel boundaries, revisits, path assembly, simplification, partial corrections and ambiguity have automated tests.

Map geometry and derivative tables are based on [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright) via Geofabrik under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). The older building demonstration also includes Google Open Buildings with its ODbL option. No new field measurements were made. The standards and papers linked here were consulted at the level available, ranging from abstracts and public scopes to implementation documentation, source examples and full papers. None of the named third-party network decoders was benchmarked. The reported algorithms are the project's implementations.

