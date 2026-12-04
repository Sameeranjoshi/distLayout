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

