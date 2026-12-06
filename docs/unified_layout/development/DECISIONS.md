# Decision log

Status vocabulary: **direction agreed** (design principle); **proposed** (specific design to review); **open** (unresolved); **implemented** (requires commit/tests evidence). Nothing is marked implemented merely by this document.

| ID | Status | Decision / rationale |
|---|---|---|
| D01 | direction agreed | Decomposition and mapping are independent first-class objects; preserve both when composing. |
| D02 | direction agreed | One generic Map abstraction, many independently controllable instances; no hard-coded count of maps. |
| D03 | direction agreed | Prefer explicit `Layout(decomposition, mapping)` over overloaded operators; exact existing constructor compatibility must be checked. |
| D04 | direction agreed | Explicit source/destination semantics; named composition operations where needed. |
| D05 | direction agreed | Independent mapping and decomposition at each hierarchy level; never require a flat permutation as sole control. |
| D06 | direction agreed | Data, compute and spatial roles share vocabulary but have different semantic validity rules. |
| D07 | direction agreed | No mandatory monolithic LayoutConfig; optional thin grouping only if a demonstrated consumer needs it. |
| D08 | direction agreed | Preserve separate reusable specs and concrete bound views where current abstractions permit. |
| D09 | direction agreed | Express, verify, constrain, transform, visualize, compose, query, compare, serialize, lower and enable future parameterization. Do not add identical methods mechanically. |
| D10 | direction agreed | No new workloads, performance/cost modeling, heuristics, autotuning or search now. Expose independent knobs and legality only. |
| D11 | direction agreed | AIR Python is first adapter; readable AIR-MLIR is an explicit deliverable; no dialect changes by default. |
| D12 | direction agreed | Explorer is a consumer of common semantics; preserve existing features and generation. |
| D13 | direction agreed | Preserve existing advanced support and backwards compatibility; avoid speculative generalization. |
| D14 | direction agreed | Access relation is program semantics, separate from placement. Reuse communication planning. |
| D15 | direction agreed (2026-12-04; was proposed, see entry below) | Documentation-first scaffold, code placement after source review; per-stage task activation. |
| D16 | direction agreed (2026-12-04, milestone 01) | A generic domain is an integer coordinate space. `DataSource` keeps data-specific responsibilities (handle, storage window). Reuse `Box`, `Grid` and existing infrastructure; add only the smallest compatible representation the code justifies. |
| D17 | direction agreed (2026-12-04, 01) | Geometric equality, shape compatibility and semantic identity are distinct. Anonymous domains are allowed. Named or explicitly identified domains never become interchangeable on shape alone. Endpoint compatibility mechanics are 02's. |
| D18 | direction agreed (2026-12-04, 01) | Domains are zero-based initially. Nonzero origins and translations relative to a parent stay expressible for hierarchy and spatial placement, and are not tied to `DataSource` storage windows. |
| D19 | direction agreed (2026-12-04, 01) | `Grid` is conceptually a structured coordinate domain, for logical worker grids and physical resource grids alike. Axis names are metadata and never determine enumeration or placement. A common interface is preferred to forced inheritance. |
| D20 | direction agreed (2026-12-04, 01) | `Decomposition` exposes piece identity, region, global-to-local and local-to-global queries itself, in existing vocabulary. Stack slots and owner-local storage offsets stay on bound views. |
| D21 | direction agreed (2026-12-04, 01) | Partitioning rules have explicit coverage and non-overlap contracts, verified for supported cases, without a general verification framework. Verified, invalid and unverified are distinguished where necessary. |
| D22 | direction agreed (2026-12-04, 01) | Empty pieces are allowed in the generic representation; data, compute and resource roles may impose their own legality rules. |
| D23 | direction agreed (2026-12-04, 01) | Common linearization and delinearization: `Grid` methods backed by reusable functions, explicit axis order with C/F shorthand, today's default preserved, the same infrastructure for linear partition ids. |
| D24 | direction agreed (2026-12-04, 01) | Logical workers and physical PEs are distinct terms; segment and herd are AIR-specific interpretations. Existing public APIs stay compatible. |
| D25 | direction agreed (2026-12-04, 01) | Milestone 01 API approved with the review's modifications: `Domain`, `linearize` / `delinearize`, `Grid` enumeration methods, piece-local queries and `partition_domain`, the coverage contract; maps, binding, AIR and the explorer untouched. See the D25 entry. |
| D26 | implemented (2026-12-04, 01) | Milestone 01 accepted: decisions 1–14 confirmed; private enumeration copies and the coverage contract accepted; the per-piece `bounds` cost deferred as a documented improvement. See the D26 entry. |
| D27 | implemented (2026-12-04, 02) | Milestone 02 design approved: explicit `BoundMap` from `.on(source, destination=None)` (M3); endpoint rules R1–R3, R5 and strict R4 (M5); structure-preserving `Composed(parts)` with `flat()` for existing consumers (M7); mixed bound/unbound composition rules; flat `nest` / `to_attr` output. See the D27 entry. |
| D28 | implemented (2026-12-04, 02) | Milestone 02 accepted: the four reported deviations approved; strict R4 kept at `bind` as a `ValueError` whose diagnostic says explicit association of named sources with partition domains belongs to milestone 03. See the D28 entry. |
| D29 | implemented (2026-12-04, 03) | Milestone 03 accepted: `bind(source, layout)`, `Layout(pieces=)`, `view.layout`, static endpoint checks at construction, `Layout` stays in `tree.py`, no `view.destination`; Q1–Q4 accepted. See the D29 entries. |
| D30 | implemented (2026-12-04, 04) | Milestone 04 accepted: worker paths at any level and `subtree(path)`; the five coordinate systems documented and tested; piece-keyed overrides; `level` a label; piece → worker direction kept; no legality claims. See the D30 entries. |
| D31 | implemented (2026-12-05, 05) | Milestone 05 accepted within its revised scope: opt-in spatial placement checks `placement_problems` / `check_placement` with `PlacementProblem`; selectable exclusive, rectangular and occupied constraints; generic validity unchanged; cross-layout compatibility moved to 07. See the D31 entries. |
| D32 | implemented (2026-12-05, 06) | Milestone 06 accepted as consolidation: no transformation API; replacement, permutation and refinement through existing mechanisms with a stated contract; a `Layout` owns its `overrides` container (copied when built), the only new library behaviour. See the D32 entries. |
| D33 | implemented (2026-12-05, 07) | Milestone 07 accepted: `shared_workers`, `access_plans`, `output_plans` over existing bound views and `plan`; strict symmetric worker compatibility; constant-offset reads with clip request generation; identity, unreplicated outputs through plans on the compute view; flat views only; replicated computation refused; the `plan` rank check. See the D33 entries. |

## Open decisions (resolve locally before implementation)

Original list, preserved. Milestones: O01 → 01; O02 → 02; O03 → 03; O04 → 04; O05 → 04 (representation) and 05 (legality); O06 → 05; O07 → 07; O08 → 09; O09 → 08.

- O01: domain identity, rank terminology, shape and binding; existing DataSource naming/compatibility.
- O02: Map endpoint representation, supported cardinality, function versus relation, inverse versus preimage, composition order and existing map primitives.
- O03: Layout construction and binding signatures; preserve structure and compatibility.
- O04: hierarchy node identity, parent-local versus global coordinates, enumeration and per-parent overrides.
- O05: physical placement orientation, footprints, usable resources, holes and target legality.
- O06: role-specific constraints and diagnostics; minimum supported feature matrix.
- O07: read/write accesses, boundary policy, output ownership, hierarchical memory accessibility.
- O08: serialization schema, explorer implementation/generation and shared semantics.
- O09: AIR backend adapter boundary, environment, verification and execution support.

For each future decision append: date, ID, alternatives, rationale, implications, reviewer approval, evidence/commit and superseded decision (if any). Do not treat proposed syntax as a finalized API.

## Additional open questions (added at installation, 2026-12-04)

Gathered from the repository preparation report ([`docs/audit/REPOSITORY_PREPARATION.md`](../../audit/REPOSITORY_PREPARATION.md), section H7) and the archived design review ([`docs/archive/DESIGN_REVIEW.md`](../../archive/DESIGN_REVIEW.md), section 12). **None is answered here.** The archived review's "leaning" column is not a decision. Each question is resolved in the milestone named, with an entry appended below.

| ID | Question | Resolve in | What exists today (facts, not answers) |
|---|---|---|---|
| O10 | Can the existing `distlayout.Layout` (tree node `Layout(cut, map, level, inner, overrides)`) serve as both the flat and the hierarchical construction interface, or is a new name with a compatibility path needed? | 03 (input from 04) | `Layout(cut, map)` already constructs; `bind(source, layout)` raises `TypeError`; flat layouts use `bind(source, cut, map)`, trees `bind_tree(source, layout)` |
| O11 | Is the one generic map a common protocol over `Mapping`, `OwnerMap` and `TableMap`, or a new common implementation type? | 02 | `Map(...)` is a function returning `Mapping`; `OwnerMap` and `TableMap` are separate classes with no shared base, but share the duck-typed methods `check`, `pes_of`, `is_primary`, `exprs` |
| O12 | How are a map's source and destination domains made explicit (constructor arguments, bound map, typed domains, or the existing implicit pair "decomposition part counts → `Grid`")? | 02 (domain side from 01) | Source is implicit (piece ids of the decomposition it is bound with); destination is a `Grid` |
| O13 | Placement direction: physical → logical (today) or logical → physical; and is the other direction a constructor, a query, or both? | 04 (map side in 02) | Experiments bind the PE array and map physical blocks to logical workers; `held_region(worker)` and `backends.schedule.solve` answer the reverse |
| O14 | What names logical workers versus physical PEs? (`PE` and `placement` each have two meanings; see AGENTS.md "Words with more than one meaning") | 01 (vocabulary), applied in 02–04 | Library "PE" = logical grid point; experiments use "worker" / "herd" for logical and "PE" for physical |
| O15 | Is `Layout.level` a memory level, a hierarchy role, or two fields? | 04 | Documented as memory (`"L2"`, `"L1"`), read only by `TreeView.fit`; the spatial experiments store `"segment"` / `"herd"` there |
| O16 | Coordinate conventions: enumeration order (last coordinate fastest today vs the design record's x-fast illustration), axis orientation (axis 0 drawn as x), and herd coordinates as element offsets (`backends/air.py`) or PE indices (Phase 1) | 01 (enumeration), 04 (hierarchy), 08 (herd coordinates) | `Grid.coords()` is row-major; `TableMap.linear()`, `mapping._unlinear` and `spatial_proto.linear` repeat the convention; there is no public linear-rank API |
| O17 | Partial resource occupancy and placement holes: may a spatial layout leave PEs unowned, and how are reserved tiles or multi-PE footprints represented? | 05 (representation in 04) | `DistributedView.validate` requires every element in exactly one piece; no footprint-rectangle or exclusivity check |
| O18 | Hierarchical locality: at which memory level is "local" judged? | 07 (needs 04) | Experiments: same logical worker. `backends/air.py` reads halos from shared L2. There is no planning across a tree |
| O19 | Is hierarchy depth open (the code) or fixed at L3 → L2 → L1 for AIR (the current AIR-level scope)? | 04, 08 | `Layout` trees have any depth; trees are not emitted to AIR |
| O20 | Serialization and round trip: what schema, which objects (views, trees, maps), versioning, and is a parser needed? | 09 (representation needs from 03) | `DistributedView.to_attr()` prints `#dist.layout` text without a parser; `viz.to_spec` exports JSON for the explorer (views and trees) |
| O21 | Backward-compatibility policy: which public names and call forms must keep working, and is deprecation allowed? | 03 first, then every milestone that touches public API | AGENTS.md: preserve compatibility unless the user decides otherwise; `distlayout.__all__` lists today's public API |
| O22 | Do older research criteria that need execution still apply under the AIR-level-only scope (L3 → L2 → L1, no NPU lowering)? | 08 (also 10) | Nothing has been compiled for or run on an NPU |
| O23 | Is redistribution (storage layout ↔ compute layout of one tensor, `plan_redistribution`), the November first task, still wanted, and in which milestone? | 07 or 90 (user decision) | All rows of `docs/FEATURES.md` section 5 are ❌ |
| O24 | Is replication meaningful for compute layouts (redundant halo compute), and is it in scope? | 05 / 07 (defer unless needed) | Replication exists and is tested for data only |
| O25 | Which experiment oracles move into `tests/` (design review Q10), and when? | the milestone that turns the experiment into library API (03, 04 or 07) | All unified-layout checks remain under `docs/unified_layout/` |

Mapping from earlier question lists:

| Source | Question | Here |
|---|---|---|
| Preparation H7 | 1 Layout class; 2 generic Map; 3 placement direction; 4 worker vs PE names; 5 `Layout.level`; 6 herd coordinates; 7 hierarchy depth; 8 unowned PEs; 9 locality level; 10 execution criteria; 11 redistribution | O10; O11; O13; O14; O15; O16; O19; O17; O18; O22; O23 |
| Design review §12 | Q1 relate the three roles (convention / container / typed); Q2 placement direction; Q3 access relation form; Q4 locality level; Q5 herd coordinates; Q6 `DataSource` name; Q7 `level` split; Q8 holes; Q9 compute replication; Q10 oracles in `tests/` | O03/D07; O13; O07; O18; O16; O01; O15; O17; O24; O25 |

## Decision entries

### 2026-12-04 — D15 accepted: documentation-first scaffold installed

- **Decision:** the development workspace is installed under `docs/unified_layout/development/` and is the active plan; milestones are activated one at a time by the user.
- **Alternatives:** keep working from the archived design review's M0–M9; no roadmap.
- **Rationale:** the user requested installation and reconciliation of the supplied scaffold.
- **Implications:** AGENTS.md item 3 now points here; `STATUS.md` tracks milestones, `docs/FEATURES.md` remains the only feature list. No architectural question above was answered.
- **Approval:** user request of 2026-12-04. **Evidence:** the installation commit; [`INSTALLATION_REPORT.md`](INSTALLATION_REPORT.md).
- **Supersedes:** D15 "proposed".


### 2026-12-04 — D16–D24: milestone 01 design direction (principles agreed, API proposed)

- **Decision:** the user's preferred direction for domains, identity, bounds, grids, piece-local queries, coverage, empty pieces, enumeration and terminology is agreed as principles D16–D24. It narrows O01, O14 and the enumeration part of O16; those stay open until the API is approved and implemented.
- **Alternatives considered:** a new `Domain` type, a generalised `DataSource`, `Box` with identity metadata (design discussion of the same date); `Grid` as the generic domain.
- **Rationale:** source findings recorded in [`01_domains_decomposition/TODO.md`](01_domains_decomposition/TODO.md), "Notes and evidence": `DataSource` equality and hashing fail with real handles; `Box` equality is shared by every piece and transfer; `Grid` refuses zero extents and rank 0; four row-major enumeration copies exist; coverage is unchecked for custom axis rules.
- **Proposed, not approved:** the public API in the TODO (`linearize`, `delinearize`, a small `Domain` value, `Grid.linearize` / `delinearize` / `coords(order)`, `Decomposition.local_index` / `global_index` / `partition_domain`, a coverage contract in `AxisRule.check`) and its eleven open implementation choices.
- **Conflicts found with existing semantics:** `Grid` equality includes axis names (kept for compatibility); the library's `pe` parameter names mean a logical point (kept; vocabulary fixed in documentation); `Decomposition.local_index` would share a name with `DistributedView.local_index`, which adds a slot for stacked pieces; linear partition ids cannot reach `TableMap` before 02.
- **Implications:** additive only (O21); no change to `DataSource`, `bind`, maps, AIR or the explorer in 01.
- **Approval:** principles by the user, 2026-12-04; API review pending. **Evidence:** this entry and the TODO notes; no commit yet.
- **Supersedes:** nothing.

### 2026-12-04 — D25: milestone 01 API approved (review decisions 1–14)

- **Decision:** the proposed milestone 01 API is approved, with the review's modifications. Decisions 1–14 of the review, each accepted:
  1. Function names `linearize` / `delinearize` (not `rank`, which means dimensionality).
  2. `order` is `"C"` (last axis fastest, the default), `"F"` (first axis fastest) or a permutation of axes from slowest to fastest; axis names are not orders. Arguments are validated: a bad order or shape is a `ValueError`, a coordinate or linear index outside the shape an `IndexError`.
  3. `Domain` is a minimal immutable value in `region.py` with `shape` and `name` only (no axis names, no origin).
  4. `Domain` allows rank 0 (one point, `()`, linear index 0) and zero extents (no points; every coordinate and linear index is out of range). Both behaviours are stated in the docstrings and tested.
  5. `Decomposition.local_index` returns the offset inside the piece only; the piece comes from `partition_of`.
  6. `Decomposition.partition_domain(shape)` returns an anonymous `Domain(num_parts(shape))`; naming it is 02's question.
  7. `Decomposition` methods keep taking a shape, not a `Domain`.
  8. No verified / invalid / unverified result type; `check` raises when invalid. Documentation states exactly what is verified.
  9. `DataSource.domain` deferred to 03; a domain name on `Grid` deferred to 02.
  10. `Grid` equality (with axis names) and the `pe` parameter names are unchanged; the worker / PE vocabulary goes into documentation.
  11. The quadratic cost of `UnevenBlock.check` is fixed in `check`; the per-piece `bounds` cost is a separate item.
  12. Resolutions A–F of the conflicts (entry D16–D24) are accepted.
  13. Scope: as proposed, plus the review's clarifications below.
  14. Implement now; stop after milestone 01 for review.
- **Review clarifications:** preserve `Grid` and `DataSource` semantics; improve `AxisRule` coverage checks without overstating what is verified for arbitrary custom rules; interior `part_of` consistency is a documented contract of custom rules, not a verified property; do not modify maps, binding, AIR emission or the explorer.
- **Consequence of "do not modify maps or binding":** the private enumeration copies in `mapping.py` (`_unlinear`, `TableMap.linear`) and `view.py` (`_rowmajor`, `_unrowmajor`) stay. Tests pin them to the public functions; replacing them belongs to the milestones that own those modules (02, 03).
- **Alternatives:** recorded in the D16–D24 entry and the TODO notes.
- **Approval:** the user, 2026-12-04 ("Milestone 01 design is approved, subject to the modifications and clarifications in this review"). **Evidence:** the milestone 01 implementation record in `01_domains_decomposition/TODO.md`, `tests/test_domains.py`, and the milestone 01 commit.
- **Supersedes:** the "proposed" status of the API in the D16–D24 entry. O01 (domain identity and the `DataSource` relationship, for 01's part), O14 (vocabulary) and the enumeration part of O16 are resolved by D16–D25.

### 2026-12-04 — D26: milestone 01 accepted

- **Decision:** milestone 01 is complete. Review decisions 1–14 (D25) are confirmed as recorded.
- **Accepted as built:** the private enumeration copies (`mapping._unlinear`, `TableMap.linear`, `view._rowmajor`, `view._unrowmajor`) stay, pinned to `linearize` / `delinearize` by tests, until milestones 02 and 03 own those modules; the coverage verification contract of `AxisRule.check`.
- **Deferred:** the O(parts) cost of each `UnevenBlock.bounds` call, which makes building a view over k uneven parts O(k²). Kept as a documented future improvement (`docs/FEATURES.md` §1, `STATUS.md` residual items); not scheduled.
- **Resolved:** O01 (milestone 01 part: domain identity; the `DataSource` link is 03's), O14 (vocabulary), O16 (enumeration order; hierarchy and herd coordinates remain with 04 and 08).
- **Approval:** the user, 2026-12-04 ("Milestone 01 is accepted. All recorded decisions 1–14 are confirmed."). **Evidence:** the milestone 01 commit.
- **Supersedes:** the "awaiting review" status of D25.

### 2026-12-04 — D27: milestone 02 design approved (M3, M5, M7 with conditions)

- **Decision:** the milestone 02 design is approved with these conditions.
  - **M3 (O12):** explicit `BoundMap` via `m.on(source, destination=None)`. Existing unbound map constructors and equality are preserved. `bind` is unchanged until milestone 03.
  - **M5 (D17):** endpoint rules R1 (shapes equal), R2 (two names must be equal), R3 (an anonymous required endpoint accepts a named one and is specialized to it), R5 (specialization only narrows; names never meet through an anonymous intermediate), and **strict R4**: a named required endpoint is never satisfied by an anonymous provided one without explicit specialization. Anonymous construction and binding stay convenient.
  - **M7:** structure-preserving `Composed(parts)`, with `flat()` for existing consumers; the constituent maps are kept and can be replaced independently. Only minimal compatibility edits in `mapping.py`, `view.py`, `viz.py` and `layouts.py`.
  - **Mixed bound/unbound composition:** the first component determines the source, the last the destination; adjacent endpoints are checked; unbound intermediate maps are specialized structurally without mutating the original specifications; reverse queries require a known source.
  - **Limits:** `nest` and `to_attr` output stays flat, documented.
- **Choices not discussed separately, implemented as proposed:** M1 abstract base class; M2 the name `IndexMap`; M6 `compose(a, b, *more)` applies left to right; M8 only the last part may replicate; M9 an inverse is a placement `Mapping` for bare placements, a `TableMap` otherwise; M10 `preimage` includes replicas; M11 a table over several piece coordinates through `.on(shape)`, for map queries and composition only (binding refused, as for a raw `TableMap`); M12 no public semantic comparison. **M4 (`Grid(name=)`) is dropped:** with M3, a destination name belongs on the `BoundMap`, so `Grid` is unchanged.
- **Alternatives:** an optional `source=` field on map constructors; lenient R4; immediate flattening in `compose` (milestone 02 TODO, choices M3, M5, M7 and the focused review).
- **Rationale:** a bound map separates the reusable rule from its endpoints as `Layout` / `DistributedView` already do; strict R4 never lets shape stand in for identity; a composition that keeps its parts is the smallest form that preserves independent tunability, and its flat form keeps every existing consumer unchanged.
- **Implications:** a map with a named source does not bind until 03 names partition domains; the explorer and AIR see the flat form; O02, O11 and O12 are resolved for maps; the map side of O13 is that maps are forward functions with `preimage` / `inverse` for the other direction.
- **Approval:** the user, 2026-12-04 ("Milestone 02 design decisions are approved with the following conditions"). **Evidence:** the milestone 02 implementation record in [`02_maps/TODO.md`](02_maps/TODO.md); `tests/test_maps.py`; the milestone 02 commit.
- **Supersedes:** nothing.

### 2026-12-04 — D28: milestone 02 accepted

- **Decision:** milestone 02 is complete. The four deviations reported after implementation are approved: M1, M2, M6, M8–M12 as proposed; M4 (`Grid(name=)`) dropped in favour of `BoundMap` destinations; tables over several piece coordinates at map level only (binding refused); `inverse()` as a placement or a table, with no closed form derived.
- **Strict R4 at bind:** kept, and kept a `ValueError`. Its diagnostic says that explicitly named source domains cannot yet be associated with anonymous decomposition partition domains through ordinary `bind`, and that explicit association belongs to milestone 03.
- **Final compatibility check:** existing unbound maps bind (the whole suite, and `test_anonymous_bound_maps_bind_and_named_ones_wait_for_milestone_03`); anonymous `BoundMap` instances bind with the same pieces per point; named-source `BoundMap` instances, alone or as the first part of a composition, are refused with the diagnostic (same test).
- **Resolved:** O02, O11, O12 (for maps); the map side of O13 (maps are forward functions; `preimage` / `inverse` give the other direction). The `mapping.py` enumeration copies of D26 are replaced.
- **Deferred to 03:** explicit association of named domains with partition domains at binding; the `view.py` enumeration copies.
- **Approval:** the user, 2026-12-04 ("Milestone 02 is accepted, subject to one final compatibility check"). **Evidence:** the milestone 02 commit.
- **Supersedes:** the "awaiting review" status of D27.

### 2026-12-04 — D29: milestone 03 design approved with revisions

- **Decision** (review IDs as in [`03_layout_binding/TODO.md`](03_layout_binding/TODO.md)):
  - **L1 (O03, O10):** add `bind(source, layout, *, global_shape=None)`; every existing form is kept. The existing `Layout` is the one layout type.
  - **L2:** `Layout(..., pieces=None)` names the decomposition's resulting piece domain; the decomposition and the map are not modified.
  - **L3 (revised):** every statically determinable endpoint invariant is checked at `Layout` construction; shape- and extent-dependent checks at binding; R1–R5 stay strict.
  - **L4:** explicit layout binding keeps the exact instance in `view.layout`; legacy binding constructs an equivalent one.
  - **L5:** `bind` refuses a hierarchical layout and points to `bind_tree`; never binds only the root.
  - **L6 (revised):** contextual `ValueError` / `TypeError` naming the component, the endpoints and the violated requirement; no custom exception types.
  - **L7:** shared spaces through named destination domains; no grouping container, no role annotation, no `view.destination`.
  - **L8:** `DataSource.domain` deferred until a consumer needs it.
  - **L9 (alternative):** `Layout` stays in `tree.py`; `view.py` imports it locally.
  - **L10 (O21):** existing APIs and call forms keep working; no deprecations.
- **Alternatives:** the choices table in the milestone 03 TODO.
- **Rationale:** the smallest additive form; no public class moves to solve an import cycle.
- **Approval:** the user, 2026-12-04 ("Approved with revisions. Proceed to implementation"). Acceptance of the implementation is pending.
- **Evidence:** the implementation record in the TODO; `tests/test_layout_binding.py`; not committed.
- **Supersedes:** strict R4's "does not bind until milestone 03" limitation in D28.

### 2026-12-04 — D29 accepted: milestone 03 complete

- **Decision:** the milestone 03 implementation is accepted. Q1–Q4 of the implementation report are accepted:
  - **Q1:** an unbound map declares no source, so its compatibility is checked at binding; no inference to check it earlier.
  - **Q2:** `TreeView.layout` is the original tree; a non-leaf node's `view.layout` is a derived, rebindable leaf layout; explicit leaf binding keeps the exact instance. Documented in `TreeView` and the README.
  - **Q3:** `nest` is unchanged; `TreeView.flatten` with named-source maps is verified (`test_flatten_with_named_sources_matches_the_tree`: owners and holders agree with the tree on every element; the flat view carries no endpoint names, as `nest` output never does). Direct `nest` with a named source is deferred.
  - **Q4:** explicit repetition of shapes and names is kept; ergonomics revisited when there are more consumers.
- **Deferred:** `nest` with a named-source map; `pieces` in `to_attr`, the explorer and AIR (serialization in 09).
- **Approval:** the user, 2026-12-04 ("Accepted, with one minor validation requirement. M03 may proceed to commit and completion"). **Evidence:** the milestone 03 commit.
- **Supersedes:** the "awaiting review" status of D29.

### 2026-12-04 — D30: milestone 04 design approved with revisions, implemented

- **Decision** (review IDs H1–H12, as revised): `Layout(inner=, overrides=)` stays the only hierarchical form (H1); path queries accept a worker at any level and `TreeView.subtree(path)` is added, with interior, replication, empty-worker and refusal behaviour tested (H2); five coordinate systems documented, mixed-radix ids stated with their order, no universal linear id (H3); overrides keyed by piece (H4); `level` a consumer-interpreted label (H5); maps stay piece → worker, no inverse storage (H6); footprints are piece regions, a reserved row is a representation by an explicit worker, no reservation or legality semantics (H7); open depth (H8); named-source `nest` deferred (H9); `dataclasses.replace` (H10); library example and arithmetic oracles (H11); stacked parents and flattening with overrides unsupported (H12).
- **Alternatives:** the H1–H12 table in `04_hierarchy/TODO.md`.
- **Approval:** design by the user, 2026-12-04 ("Approved with revisions. Proceed to implementation within the revised scope"); accepted in the entry below.
- **Evidence:** the implementation record in `04_hierarchy/TODO.md`; `tests/test_hierarchy.py`; `examples/hierarchy.py`; the milestone 04 commit.
- **Open decisions, resolution status (approved in the acceptance):** O04 resolved (node identity, parent-local versus global, enumeration, per-parent overrides); O15 resolved (a label); O16 hierarchy part resolved (herd coordinates stay with 08); O13 resolved for library semantics (piece → worker; logical → physical is a query); O19 resolved for the library (open depth; backend limits in 08); O05 and O17 partly: representation only, physical legality, holes and reservation remain with 05.
- **Supersedes:** nothing.

### 2026-12-04 — D30 accepted: milestone 04 implementation

- **Decision:** the milestone 04 implementation is accepted without further changes. The explicit `ValueError` for an empty path replaces an incidental `IndexError`.
- **Already supported before 04:** hierarchical layouts and binding; independent per-level decomposition and mapping; overrides; arbitrary depth; uniform-tree flattening.
- **Introduced by 04:** interior worker-path queries; `TreeView.subtree(path)`; the explicit hierarchical coordinate contract; systematic validation and a library example of independent per-level control.
- **Resolved:** O04; O15. **Resolved at the library abstraction level only:** O13 (backend orientation → 08; physical legality → 05), O19 (backend depth limits → 08). **Resolved for hierarchical coordinates only:** O16 (herd coordinates → 08). **Partly resolved:** O05 and O17 (representation only; holes, reservation, exclusivity and target legality → 05); O25 (spatial-hierarchy oracles ported to `tests/`; other experiment checks stay).
- **Constraint:** spatial footprint queries are not evidence that a physical placement is legal or exclusive.
- **Deferred:** the limitations listed in the acceptance section of `04_hierarchy/TODO.md`.
- **Approval:** the user, 2026-12-04 ("Accepted. Proceed to commit and mark M04 complete"). **Evidence:** the milestone 04 commit.
- **Supersedes:** the "proposed" status of D30.

### 2026-12-05 — D31: milestone 05 design approved with revisions, implemented

- **Decision** (review IDs V1–V10, as revised): generic validity (constructors, `bind`, `validate`) unchanged; spatial legality is opt-in (V1); a layout is read as a placement under the H6 orientation, physical domain → logical workers, with no role field (V2); `exclusive` counts each view's effective holders per nonempty piece, at every node (V3); `rectangular` is a selectable constraint, rectangular stacking accepted, empty footprints never a problem (V4); `occupied` off by default (V5); one-owner invariant kept, holes and reservation not resolved (V6); `distlayout/spatial.py` with `PlacementProblem(rule, path, level, detail)`, `placement_problems` and `check_placement`, options `require_exclusive=True, require_rectangular=True, require_occupied=False`, stable rule ids (V7); memory capacity stays with `fit`, spatial size bounds deferred (V8); target legality in 08 (V9); cross-layout compatibility and compute replication deferred, recorded as incomplete parts of 05's objective (V10).
- **Alternatives:** rules inside `validate` (rejected: data replication is legal); a role field (excluded); structural replicated-extent check (equivalent today, not relied on); refusing all stacking; idle workers refused by default; an unowned sentinel or `reserved=` parameter; plain strings or raise-only diagnostics.
- **Approval:** design by the user, 2026-12-05 ("Approved with revisions"); accepted in the entry below.
- **Evidence:** the implementation record in `05_verification_constraints/TODO.md`; `tests/test_spatial_legality.py`; `examples/spatial_legality.py`; the milestone 05 commit.
- **Open decisions, status (approved in the acceptance):** O06 resolved for spatial placement constraints and their diagnostics (role-specific constraints for data/compute compatibility remain with 07); O05 legality part resolved for hardware-independent constraints only (target legality → 08); O17 stays partly resolved (representation by domain choice or explicit worker; arbitrary holes and target-aware reservation deferred); O24 untouched.
- **Supersedes:** nothing.

### 2026-12-05 — D31 accepted: milestone 05 implementation

- **Decision:** the milestone 05 implementation is accepted within its revised scope, without API changes: opt-in `placement_problems` / `check_placement`; independently selectable exclusive, rectangular and occupied constraints; exclusivity from each view's effective holders, not from map implementations; rectangular stacking and idle workers allowed by default; empty pieces and extent-one replication handled; representative paths for shared subtrees; one semantics for flat views and trees; `PlacementProblem` diagnostics. Cost wording corrected: per distinct node, linear in workers plus piece-to-worker holder associations; no physical element is enumerated.
- **Revised scope versus original objective:** the revised scope is complete; 05's original objective is not. Not done: cross-layout compatibility and access-dependent legality → 07; target-specific spatial restrictions and capacity → 08; arbitrary holes and target-aware reservation → O17 (unresolved); compute replication → O24 (unresolved); explorer integration → 09.
- **Status:** O05, O06 and O17 are not fully resolved: O05 for hardware-independent constraints only; O06 for spatial placement constraints and diagnostics only; O17 partly (representation only). O24 untouched.
- **Approval:** the user, 2026-12-05 ("Accepted. Proceed to commit and mark M05 complete within the revised scope"). **Evidence:** the milestone 05 commit.
- **Supersedes:** the "proposed" status of D31.

### 2026-12-05 — D32: milestone 06 approved as a consolidation milestone, implemented

- **Decision** (review IDs T1–T9, as revised): no new public operation API, transformation abstraction or layout type (T1). A decision is changed with `dataclasses.replace` on `Layout` (nested once per level, T4), per-piece overrides, `Composed.replace(i, part)`, `compose` for permutations (pieces before the map, `compose(P, M)` = M∘P; workers after it, `compose(M, Q)` = Q∘M; the same assignment exactly when M∘P = Q∘M; neither changes the cut, T5), an inner level of a leaf layout or the unchanged flat `refine` / `nest` for refinement (equal owners, holders, regions and local coordinates for layouts both accept: compatible endpoints, the refinement valid in every parent piece, no stacked parents, no overrides, no named-source inner map for `nest`; not a general equivalence; on a non-leaf layout `replace(L, inner=…)` replaces the default child, T6), and a new `bind` / `bind_tree`. Representation is independent, validity is not: incompatible combinations are reported at construction or binding and never adjusted. Overrides are keyed by piece id; a recut keeps the key and redefines its region (T7). A `Layout` owns its `overrides` container: the dict is copied when built, so construction and `replace` introduce no external aliasing; children stay shared and the dict stays mutable (T2; a read-only `MappingProxyType` was rejected because it breaks `deepcopy`, `pickle` and `asdict`). Replacement forms documented, `Decomposition`, `UnevenBlock`, `OwnerMap` rebuilt directly (T3). Coarsen, translate and reshape deferred (T8); dependent-layout compatibility stays with 07 (T9).
- **Existed before 06:** every replacement, composition, refinement and rebinding mechanism used. **Introduced by 06:** the operation contract (README "Changing one decision"), the overrides copy, `examples/transformations.py`, `tests/test_transformations.py`.
- **Not claimed:** read-only overrides, deep immutability of `Layout` constituents, hashability, universal tree/flat equivalence, program correctness of any transformation.
- **Alternatives:** named wrappers (`remap`, `permute`, `refine_layout`); a per-level helper `replace_at`; `MappingProxyType`, a tuple of pairs, or documentation only for T2; `replace` methods on the value objects; diagnosing override re-targeting with a transformation history.
- **Approval:** design by the user, 2026-12-05 ("Approved with revisions"); accepted in the entry below.
- **Evidence:** the implementation record in `06_transformations/TODO.md`; `tests/test_transformations.py`; `examples/transformations.py`.
- **Open decisions:** none resolved or opened; O23 (redistribution) untouched.
- **Supersedes:** nothing.

### 2026-12-05 — D32 accepted: milestone 06 implementation

- **Decision:** the milestone 06 implementation is accepted with documentation corrections, made before the commit: the permutation equivalence (identity sufficient, not necessary; M∘P = Q∘M), the qualified refinement contract, leaf versus non-leaf `inner` replacement, and the overrides wording.
- **T2 deviation:** the plain-dict copy is accepted instead of `MappingProxyType`, because the compatibility probes justify it. Future architectural deviations are returned for review before an alternative is implemented.
- **Recorded:** 06 consolidates existing transformation functionality; the defensive overrides copy is the only substantive new library behaviour; full immutability of `Layout` remains unsupported; cross-layout compatibility remains with 07; redistribution (O23), automatic dependent rewriting and optimization (D10) remain deferred. **Principle carried into 07:** representation is independent; validity is not.
- **Open decisions:** none resolved; none opened.
- **Approval:** the user, 2026-12-05 ("Accepted with minor documentation corrections. Proceed to commit after addressing them"). **Evidence:** the milestone 06 commit.
- **Supersedes:** the "proposed" status of D32.

### 2026-12-05 — D33: milestone 07 approved with constraints, implemented

- **Decision** (review IDs X1–X12, as revised): three functions over existing bound views (X1). `shared_workers(first, second, *more)` returns the common worker domain: each view's map destination, compared with the existing endpoint rules in both directions, so equal shapes and both anonymous or both named alike; a named/anonymous mix is refused (X2). This strict symmetric rule applies to cross-layout peer comparison; the directional rules R1–R5 used elsewhere are unchanged. `access_plans(data, compute, offsets=None, *, boundary="clip")` gives `result[w][k][m] = data.plan(w, request)` for compute box `compute.held_regions(w)[k]` at `offsets[m]`, the request shifted and clipped, `None` when empty (X4, X7); `offsets=None` is one identity offset and an empty sequence is refused; clipping decides requested regions, not program boundary values (X5). `output_plans(output, compute)` gives `compute.plan(o, region)` for each region an output worker owns, so `MaterializationPlan` and `src_pe` keep their meaning (X6); identity correspondence and unreplicated outputs only. Every function checks its own prerequisites (flat views, worker domain, equal shapes, execution once). Replicated data reads its own copy, remote parts come from the primary owner; replicated computation is refused (X8, O24). Flat views only: `TreeView` inputs are refused, a uniform tree may be flattened explicitly, which loses named endpoints; no hierarchical compatibility or planning (X3, X9). `DistributedView.plan` refuses a request of another rank (X10). The missing-footprint check is a recipe (X11). Replacing the placement leaves the plans unchanged; replacing data, compute or output recomputes only its own requirements; incompatible worker domains are refused, never redistributed (X12).
- **Principles:** compatibility is not locality; a remote requirement is not an invalid layout; logical locality is not physical memory accessibility; remote references, unique remote elements and owner→reader pairs are not runtime message counts.
- **Existed before 07:** ownership, holder and footprint queries, `plan`, compute assignment by `bind`, `flatten`, `inspect`. **New public functionality:** `shared_workers`, `access_plans`, `output_plans`. **Bug fix:** the `plan` rank check. **Internal:** the effective-holder count moved to a private helper in `view.py`, shared by spatial and access. **Tests and docs:** `tests/test_access.py`, `examples/access.py`, README, FEATURES.
- **Alternatives considered:** documentation only (left silent wrong joins); an `Access` class or container (no demonstrated consumer, D07); a write mode reading `src_pe` as a destination (rejected: it reverses plan semantics); accepting named/anonymous mixes; per-level tree compatibility; a box-union helper; a general `Box` rank fix.
- **Open decisions:** O07 partly resolved: resolved for constant-offset reads, clip request generation and identity unreplicated outputs; hierarchical memory accessibility stays open. O18 partly resolved: locality means held by the executing worker of the given flat views, with no accessibility claim; physical and hierarchical accessibility unresolved. O23 unchanged. O24 open: replicated computation is refused, not semantically resolved. O25 partly resolved: the element oracles of the three-maps and stencil experiments are incorporated into `tests/test_access.py`; the experiments stay separate.
- **Known correctness bugs outside this fix:** silent rank truncation in `Box.contains_box`, `Box.intersect`, `Box.shift` and `DistributedView.source_region`.
- **Approval:** design by the user, 2026-12-05 ("Architecture approved with constraints"); accepted in the entry below.
- **Evidence:** `07_access_communication/TODO.md`; `tests/test_access.py`; `examples/access.py`.
- **Supersedes:** nothing.

### 2026-12-05 — D33 accepted: milestone 07 implementation

- **Decision:** the milestone 07 implementation is accepted without architectural change: the three functions; symmetric worker compatibility through existing endpoint rules; existing `MaterializationPlan` semantics for inputs and outputs; the private holder helper in `view.py`; flat-view planning and explicit flattening; execution-once and unreplicated-output requirements; the `plan` rank check; empty-offset refusal, empty output-plan preservation and effective replication checks. The named/anonymous error wording is accepted. Documentation clarifications were made before the commit.
- **Open decisions:** as in D33: O07 and O18 partly resolved, O23 unchanged, O24 open, O25 partly resolved.
- **Approval:** the user, 2026-12-05 ("The M07 implementation report is accepted"). **Evidence:** the milestone 07 commit.
- **Supersedes:** the "proposed" status of D33.

### 2026-12-05 — D34 (accepted 2026-12-06): milestone 09 as a generic visualization interface

- **Decision:** M09 is narrowed from explorer alignment to one library function, `distlayout.viz.visualize(views, *, relations, problems, diagnostics, labels, title, filename) -> str`, which draws any bound `DistributedView` / `TreeView`, or a dict of them by stable id, as a self-contained page. Python is the only source of layout semantics: a versioned resolved-facts document (`distlayout.viz/1`, `distlayout/viz_facts.py`) records pieces, global regions, primary owners, explicit holders, tree paths, supplied plans and problems; the page looks them up and draws them with the existing explorer components. Relations are plain dicts with explicit `at` / `source` endpoints; read and output plans are told apart by structure, and `src_pe`, `local`, box and offset indices and clipped `None` entries are kept (Q2; requirements 1–3). Tree regions are global (Q3). Large layouts: a Python-supplied sampled raster and collapsed worker cards above 4,096 pieces or workers, labelled, presentation only (Q4; requirement 6). Runnable Python only for exact generator cases (global source, `Block` / `UnevenBlock`, placement map), otherwise descriptive text (Q5). Flat layers linked when `shared_workers` accepts them; trees reported as unsupported, not incompatible (Q6). Identifier search through the highlighting (Q7). Axis 0 vertical with explicit axis labels (Q8). `access_plans` scalability recorded, not optimized (Q9).
- **Alternatives considered:** extending the legacy tabs; a browser-only or Python-backed (server) explorer; a reconstructible serialization schema with a parser; per-element export.
- **Open decisions:** O08 partly resolved (an internal versioned document; no public import/export, no parser for `to_attr` text, O20 unchanged); legacy tabs keep their JavaScript models.
- **Approval:** design by the user, 2026-12-05 ("Final architecture approval and implementation authorization"); implementation accepted 2026-12-06 ("Implementation acceptance and final correction": D1–D6 accepted, explicit holders kept, tree-panel summary above 256 leaf paths added).
- **Evidence:** `09_explorer/TODO.md`; `tests/test_visualize.py`; `examples/visualize.py`.
- **Supersedes:** the original 09 objective's independent controls and before/after transforms for this milestone (not rejected; unscheduled).
