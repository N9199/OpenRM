# Identity as revisable attribution

## Decision

Keep a typed journal of assertions. Derive the map at a pair of times with a finite relational query. A correspondence is a named assertion, so it can itself be inspected and partially withdrawn. This lets a field observation keep its original anchor after the surrounding dataset has been reinterpreted.

The model deliberately leaves one decision to the domain specialist. A source way, a physical structure, a legal unit and a façade may have different conditions of persistence. Giving any of them an ID merely gives us a way to discuss it. Even a well-supported correspondence between outlines does not establish identity of everything described by them.

## Formal choices and alternatives

| Model | What it contributes | Boundary in this implementation |
|---|---|---|
| [Hornsby & Egenhofer, Identity-based change (2000)](https://doi.org/10.1080/136588100240813) | Change descriptions depend on continuing identity and existence. | Explicit merge and split assertions. We leave existence histories and replacement to a later policy. |
| [CityGML 3 conceptual model](https://docs.ogc.org/is/20-010/20-010.html) and [GeoSPARQL 1.1](https://docs.ogc.org/is/22-047r1/22-047r1.html) | Model objects, their representations and transitions separately. | The kernel can retain different outlines and record a group relation. It has no solid geometry, automatic equivalence or CityGML conformance claim. |
| [SOSA/SSN](https://www.w3.org/TR/vocab-ssn/) and [Web Annotation](https://www.w3.org/TR/annotation-model/) | Distinguish observation, property, target and selected fragment of the original resource. | Record and selector anchor evidence. Scope identifies comparable measurements within a target. A selector is text today. A future selector can contain a coordinate, direction and uncertainty in a declared reference system. |
| [PROV-O](https://www.w3.org/TR/prov-o/) and [provenance semirings](https://doi.org/10.1145/1265530.1265535) | Track why facts appear and distinguish combined premises from alternative derivations. | We expose supporting IDs and roots. We do not implement a general semiring. Absence tests and withdrawals require extra semantics beyond positive joins and unions. |
| [Bitemporal history](https://martinfowler.com/articles/bitemporal-history.html), [XTDB](https://docs.xtdb.com/intro/what-is-xtdb.html), [Datomic](https://docs.datomic.com/datomic-overview.html) | Independently address effective time and knowledge history. Append assertions and retractions. | Each assertion carries a day interval. Commit order is the authoritative knowledge axis. A user-supplied date alone cannot establish trusted receipt time. |
| [Clingo](https://potassco.org/clingo/) and [Alloy](https://alloytools.org/) | Check a small declarative model independently of the implementation. | Clingo runs the relational rules. A Python enumerator explores legal edit traces. Alloy would become attractive for structural counterexamples such as cycles across multiple event types. No Alloy results are claimed. |

These are design influences. None defines this exact combination. An RDF export could name each assertion as a resource and connect it to its supporting activity. It would need explicit rules for withdrawals and uniqueness. A graph edge meaning “candidate coverage” must never be promoted to owl:sameAs. A relational implementation expresses the same edge as a header plus member rows and can use an anti-join for withdrawals. SQL, JSON and the logic program play different roles here.

## State and transitions

Let K be a finite sequence of commits. Each commit has a unique key, nondecreasing recording day, agent, reason, additions and withdrawals. The initial state is empty. Revision n denotes the first n commits. All valid periods are nonempty half-open intervals [start,end). A day means a civil calendar date. A recording date query maps to the last revision on or before that day. Later imports can share that date, so cite the exact revision for a reproducible release.

Objects use one namespace. Use globally qualified IDs when combining producers. Identifiers for commits are separate. Each addition introduces a fresh identifier. References are type-checked against the old state plus the whole addition set. A withdrawal addresses an older assertion and specifies a subinterval. Repeated withdrawal is harmless. To restore support, create a new assertion with a new identifier. The original remains inspectable. A repeated identical commit is a no-op. A conflicting reuse fails. No implicit last-writer rule applies.

| Kind | Interpretation |
|---|---|
| record | A particular source representation with source, source key, release, CRS, polygon and rights label. The local ID pins the version. |
| entity | A typed referent. It is a registry entry with no implied physical lifetime. |
| obs | An anchored claim with selector, semantic scope, property, integer measurement, unit, provenance root and applicability interval. |
| link | One assertion that an observation describes an entity over a subinterval of its applicability. |
| group | A labelled relationship between two disjoint nonempty sets of source records. Membership order has no semantic force. |
| event | A split from one entity into many, or a merge from many into one. Its interval describes when the event is asserted to occur. |

Two groups with the same members may have separate support and different lifetimes. A group is a hyperedge. Replacing it with all pairwise equivalences would assert facts we do not know. Events are also hyperedges. An event can be disputed or withdrawn independently of a measurement. This version exposes competing event descriptions without inferring a globally consistent lineage graph.

## Query semantics

For an interval-bearing assertion x, let b(x) be its creation revision, I(x) its period and W(x) the withdrawals that target it. At day d and revision n define

    live(x,d,n) iff b(x) ≤ n and d ∈ I(x)
                     and there is no w ∈ W(x) with b(w) ≤ n and d ∈ I(w)

For each live observation o, form the set of live link IDs paired with their target entities. Project to a set T of distinct targets. Preserve the original pairs for inspection.

- Empty T gives an unassigned observation.
- More than one target gives ambiguity. The measurement contributes to no target in the conservative view.
- Exactly one target contributes a supporting tuple (entity, property, unit, scope, value, root, observation).

Group support by its first four fields. One distinct value yields single_value. More than one yields conflict with every alternative. Distinct units remain separate. Scope must be normalized by the producer. A wall and another wall can have different heights without disagreement. Equal numbers do not establish truth. A millimetre difference flags a disagreement even when measurement uncertainty could explain it. A future tolerance policy must expose its assumptions. Evidence sharing a root remains visible and gets no extra vote. Different root labels do not prove independence.

The rules in semantics.lp are a nonrecursive, stratified fragment of answer set programming. Closed-world reasoning applies to which assertions are *in this release*. An absent observation says nothing about the absence of a building. Negation refers only to predicates already resolved at a lower layer. Computing withdrawals, then live facts, then targets, then ambiguity, then support and conflicts determines a unique result by induction over those layers. The database query implements the first part using a temporal anti-join followed by a left join that preserves unassigned observations. Python handles grouping. The separate logic program derives both parts.

## Why an incremental update is local here

Fix d. After a commit, only a new or withdrawn observation, or the subject of a new or withdrawn link, can change its outgoing active-edge set. For every other observation all predicates in the live formula and its candidate links are unchanged. Replacing the touched entries therefore preserves equality with full recomputation by induction from an empty cache. Live.append implements this step. The returned view still regroups all observations and rescans context. The argument depends on explicit links. Adding spatial nearest-neighbour competition breaks it. Such a matcher must also track candidates previously rejected and changes to the searched area.

A second consequence is that a later commit cannot change a query at a fixed earlier revision. Each new fact and withdrawal fails the revision test. Two independently valid same-day commits with disjoint fresh IDs and dependencies only on their common prefix commute in the final semantic view because additions and withdrawal coverage combine by union. Their intermediate revisions can differ. Independent dataset merging still needs dependency ordering, ID coordination and a policy for recording dates.

## Verification and migration

- test_rm.py checks the scenario, real history, atomic failure, duplicate delivery, distinct scopes, withdrawals, event behavior, interleavings and journal round trips. It compares incrementally maintained views to fresh replay and reopened SQLite queries.
- bounded.py starts with one unlinked observation. Each step links A, links B or withdraws the first or second portion of the most recent link. Withdrawal is enabled only after an addition. Repeated cuts are allowed. There are 2 × 4⁴ = 512 length-five traces. Five prefixes and four days per trace produce 10,240 checks against a separate two-bit-per-link oracle. This is bounded exploration with repeated prefixes.
- logic.py extends the six example commits with two more. It compares the unique clingo answer with SQL plus Python on nine revision prefixes and six date regions. Every interval predicate is constant between consecutive boundaries. One representative per region therefore covers all civil days for that finite history. The test compares membership, attribution, provenance support, unresolved status, context IDs and conflict status. It does not verify the input validator or solve spatial matching.
- Migration requires ordered journal equality after decoding, plus equivalent derived answers. JSONL → SQLite → JSONL → fresh SQLite checks one path. A second database engine remains untested. For a new storage implementation, feed it identical prefixes, collect query answers at each boundary, and compare sets of support tuples, pending observations, edge IDs and context. Retain the original source bytes independently when archival rights permit.

## Deliberate limits

This is a small single-writer reference system. Loading the journal builds a full in-memory index. The model copies the object dictionary during validation. The SQLite read path also loads payloads into memory. The implementation assumes trusted JSON and immutable internal objects by convention. It checks polygon ring structure but performs no topology validation or reprojection. It has no concurrent sync, spatial candidate generation, security boundary, license enforcement, automated truth selection or deletion policy for sensitive data. Keep private evidence outside a public immutable journal.

A useful next experiment would replace the text selector with a typed façade segment, then deliberately reverse an outline, split a segment and replace the polygon. Require either an explicit reattachment or an unresolved outcome. Keep the current test corpus as a regression suite.
