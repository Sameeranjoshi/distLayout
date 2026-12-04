# distLayout design review: from feasibility experiments to one abstraction

> **Status: Historical design rationale.** A review at commit `cf1714c`. Its proposed APIs are not implemented and its "leaning" answers are not decisions; milestones M0–M9 are not active instructions.
> Done since (see [`REPOSITORY_PREPARATION.md`](../audit/REPOSITORY_PREPARATION.md)): problem P1 (explorer regeneration), the `CHROMIUM` part of P12, and most of M0.

Status: **review only**. No library code was changed for this document. Throughout, items are labelled:

- **EXISTING**: in the code today, with the file named.
- **PROPOSED**: a suggestion, not implemented. Syntax marked this way does not run.
- **OPEN**: a question to decide together before implementing.

Reviewed at commit `cf1714c`.

---

## 0. Summary

1. **One representation already covers all three roles.** Data ownership, computation assignment and spatial placement are the *same* object, a `DistributedView` (a domain cut into pieces, with each piece mapped to a coordinate of a logical `Grid`). They differ only in what the domain *means*:

   | Role | Domain | Grid |
   |---|---|---|
   | Data | the tensor | logical workers |
   | Compute | the iteration space | logical workers |
   | Placement | the physical PE array | logical workers |

   Placement therefore runs in the reverse direction from the other two: it maps a **physical** block to the **logical** worker that occupies it.

2. **The genuinely missing concepts are few:**
   - an **access relation** (which data an iteration reads);
   - a **named shared worker space** that ties the three views together;
   - a **placement-specific validity rule** (exclusive, rectangular footprints, possibly with holes).

   Everything else in the experiments was reuse.

3. **The experiments are sound but disconnected**, and three facts need correcting:
   - `THREE_MAPS.md` says there is "no worker → PE direction". This is **wrong**. `held_regions(worker)` on the placement view already answers it (by enumeration), and `backends.schedule.solve` answers it in closed form when it can.
   - `docs/explorer.html` is **generated** by `examples/gallery.py`, but the two new tabs were hand-edited into the generated file. Re-running the generator **silently deletes them**. I verified this: the regenerated page contains neither tab.
   - The AIR backend **already** implements owner-computes stencil data movement: `halo_load`, `store_owned` and `copy_kernel(halo=...)`. These read neighbours from shared L2. The data explorer already draws halo imports too. The stencil experiment did not use either.

4. **Recommended direction:** keep `bind`/`DistributedView` as the single representation. Add a small set of extensions rather than a new subsystem:
   - accept a `Layout` value in `bind`;
   - give `Grid` an enumeration API;
   - add an `Access` value that reuses the quasi-affine `expr` language;
   - add an optional container that names one worker grid and holds the data, compute and placement views.

   Then fold the Phase 1 AIR emitter into `backends/air.py`, and make the explorer consume Python-exported specs instead of hand-written JavaScript mappings.

---

## 1. Existing architecture and implementation inventory

### 1.1 Layers

```
expr.py          quasi-affine expressions (t0, +, -, *const, floordiv, mod)
region.py        Box, IndexSet                                  geometry
decomposition.py AxisRule, Block, UnevenBlock, Decomposition     "what are the pieces"
mapping.py       Grid, Mapping/Map/Replicate, OwnerMap, TableMap "which grid point holds each piece"
view.py          DataSource, bind -> DistributedView             cut + map bound to a domain; queries; plan
layouts.py       cyclic, block_cyclic, skew, nest, refine        constructors / composition (flattening)
tree.py          Layout, bind_tree -> TreeView, Fit              hierarchy with levels kept
irregular.py     owner_array, CSRPattern, inspect, ...           category 3 (sparse / unstructured)
backends/schedule.py  solve                                      owner-map inversion (closed form)
backends/air.py       offsets, load/store, halo, ghosts, herd_space, copy_kernel   air.api emission
viz.py           to_spec, render_explorer                        explorer page + JS port of the algebra
```

The core has no dependencies. `backends/air.py` imports `air.api` lazily.

### 1.2 Component table

| Component | Public API | Mathematical semantics | Location | Depends on | Assumptions | Tests | Belongs in |
|---|---|---|---|---|---|---|---|
| Expressions | `t`, `parse`, `Expr` | Quasi-affine `Z^k → Z` over piece coordinates; prints MLIR affine syntax | `expr.py` | — | Multiply by constants only; `floordiv` / `mod` by positive constants | `test_owner_maps.py` | common core |
| Regions | `Box`, `IndexSet` | Half-open hyper-rectangle; sorted 1-D runs | `region.py` | — | Row-major `indices()` | `test_core.py`, `test_irregular.py` | common core |
| Cuts | `Block`, `UnevenBlock`, `Decomposition`, `AxisRule` | Product of per-axis interval partitions. Piece id = one part index per rule, in rule order | `decomposition.py` | region | Contiguous parts; an indivisible `Block` is an error; an axis with no rule stays whole | `test_core.py`, `test_combinations.py` | common core |
| Grid | `Grid(shape, names)` | Finite product space of logical coordinates; `coords()` row-major | `mapping.py` | — | `Grid.rank` means **dimensionality**; there is no linear-rank API, except a hidden one in `TableMap` (`_unlinear`, `linear()`) | indirect | common core |
| Placement map | `Map`/`Mapping`, `Replicate` | Piece component `k` → grid axis `g`, one piece per point; other axes replicated | `mapping.py` | grid | Part count equals grid extent; every axis placed or replicated | `test_core.py` | common core |
| Owner map | `OwnerMap` | Grid coordinate `g = e_g(t)`, quasi-affine; unmapped axes replicated | `mapping.py` | expr | Several pieces per point allowed; a point may hold none | `test_owner_maps.py` | common core |
| Table map | `TableMap` | Piece (one coordinate) → listed grid point | `mapping.py` | grid | **One piece coordinate only** | `test_irregular.py` | common core |
| Binding | `DataSource`, `bind`, `DistributedView` | `(domain, cut, map)` → queries: `primary_owner`, `holders`, `pieces_at`, `held_region(s)`, `owned_region(s)`, `local_shape`, `local_index` / `global_index`, `is_local`, `plan`, `validate`, `table`, `to_attr` | `view.py` | all above | **Every element has exactly one piece** (cover, no overlap); one primary owner; exact extents | `test_core.py`, combos | common core |
| Plan | `plan(pe, Box)` → `MaterializationPlan(Transfer...)` | Splits a requested box at piece boundaries; each part is local or from its primary owner | `view.py` | view | The request is a single `Box`, given explicitly ("inferring it from accesses is a later pass") | `test_core.py` | common core (communication) |
| Composition (flat) | `nest`, `refine`, `cyclic`, `block_cyclic`, `skew` | `nest`: inner layout in every piece, combined into one view; grid = outer × inner | `layouts.py` | view, expr | Same inner piece count everywhere; tables need one coordinate | `test_owner_maps.py` | common core |
| Hierarchy | `Layout(cut, map, level, inner, overrides)`, `bind_tree`, `TreeView` (`primary_owner` → path, `held_regions(path)`, `local_index`, `global_index`, `paths`, `classes`, `fit`, `flatten`, `validate`) | A tree of views; each child is a view over its parent's piece, in piece coordinates | `tree.py` | view, layouts | `level` is documented as a **memory name** (L2, L1) read only by `fit`; a PE with several pieces cannot have inner layouts; no interior-node region query | `test_tree.py` | common core |
| Irregular | `owner_array`, partitioners, `renumber`, `CSRPattern`, `grid_graph`, `inspect` → `GhostSchedule`, `scatter` / `exchange` / `spmv` / `gather`, `rectangle_fetch` | Owner array → `UnevenBlock` runs + `TableMap`; inspector derives ghosts, imports and exports from a sparsity pattern | `irregular.py` | view, mapping | 1-D id spaces | `test_irregular.py`, `test_air_ghosts.py` | **semantic layer** (category 3) |
| Owner-map inversion | `solve(view)` → `Schedule` | For grid point `x`: loop nest and recipes `t(x, s)`; guards when not invertible; verified by enumeration | `backends/schedule.py` | expr, view | Quasi-affine maps; uniform trip counts | `test_air_schedule.py` | backend-neutral codegen (could move to core) |
| AIR backend | `herd_space`, `alloc_local`, `load_local`, `store_local`, `offsets`, `slice_key`, `local_region`, `for_each_piece`, `for_each_region`, `halo_load`, `store_owned`, `region_shape`, `size_classes`, `ghost_load`, `ghost_gather_kernel`, `copy_kernel` | One view → `air.api` calls inside a herd; windows as affine `IndexExpr` | `backends/air.py` | view, schedule, `air.api` | **One herd covers the grid one-to-one**; halos are read from the shared L2 buffer (no PE-to-PE traffic); herd coordinates are **element offsets** for placements (`range(0, extent, block)`) | `test_air_backend.py`, `test_air_regions.py`, `test_air_real.py` (needs AIR) | backend |
| Explorer generator | `to_spec`, `render_explorer`, `render_html` | Exports cut and map expressions as JSON; the page re-evaluates them in a JS port | `viz.py`, `examples/gallery.py` → `docs/explorer.html` | view, tree | The page is **generated** | `test_viz.py`, `test_combinations.py` (browser) | tooling |
| Spatial helpers | `spatial_tree`, `placement_table`, `linear`, `air_placement`, `herd_body_inverse` | The PE array bound as a domain; two-level tree segment → herd | `docs/unified_layout/spatial_proto.py` | tree, schedule | Every PE belongs to some herd; data tensor and PE array have the same shape | `test_spatial_proto.py` | experimental |
| Phase 1 emitter | `build`, `module_text`, `variants` | Hand-written AIR launch: one `air.segment` per logical segment, one pinned `air.herd` per logical herd | `docs/unified_layout/phase1_kernel.py` | spatial helpers, `air.api` | 1 element per core; data shape = PE array shape; does **not** use `backends/air.py` | `test_phase1.py` (needs AIR) | experimental |
| Three mappings | `views`, `report`, `plan_join`, `run`, `pe_of` | Three binds over `Grid((4, 2))`; per-element join | `docs/unified_layout/three_maps.py` | view | Fixed 8×4 domain; one worker per PE | `test_three_maps.py` | experimental |
| Stencil | `OFFSETS`, `report`, `plan_report`, `run`, `reference` | Offsets as shifted `Box` requests to `plan` | `docs/unified_layout/stencil.py` | three_maps, numpy | Constant offsets; zero padding | `test_stencil.py` | experimental |
| Explorer tabs 2 and 3 | Spatial layout (AIR), Data · compute · placement | JS re-implementations (`compute`, `model`) with hard-coded mapping lambdas | hand-edited into `docs/explorer.html` | — | Checked against Python by `docs/unified_layout/test_explorer.py` | `test_explorer.py` | tooling (experimental) |

### 1.3 Test status (this review, on a login node without AIR)

`python -m pytest tests docs/unified_layout` gives **1836 passed, 300 skipped, 2 failed**.

- **The 2 failures are environmental.** `tests/test_viz.py` and `tests/test_combinations.py` launch Chromium without honouring a `CHROMIUM` path. Re-run with the local Chromium, both pass.
- **The skips are by design**: AIR not importable here, plus the combination suite's "not a placement" / "not emittable" filters.
- **Not verified in this review:** the AIR-dependent tests (`test_air_real.py`, `test_phase1.py`, the `air.api` combination tests) were not run, because AIR is not on this node.

---

## 2. Feasibility experiment review

### 2.1 How each experiment works

| Experiment | Input | Mechanism | Output | Verified by |
|---|---|---|---|---|
| **Spatial** (`883d33b`, `spatial_proto.py`) | PE array (12, 8), segment (6, 4), herd (2, 2); optional `seg_map` / `herd_map` | `bind_tree(DataSource(None, (12, 8)), Layout(seg_cut, seg_map, inner=Layout(herd_cut, herd_map)))`. Pieces are **physical blocks**; the grid is **logical segment / herd ids** | `placement_table`: per (seg, herd), its ranks, segment origin, herd origin (relative / absolute), sizes | Arithmetic oracles (`x // 6`, …), flatten equivalence, limit tests |
| **Phase 1** (`80f3227`, `phase1_kernel.py`) | Data tree and placement tree, from the same `spatial_tree` | Data tree gives each herd's data window; placement tree gives `at=(x, y)`. Emits 4 segments × 6 pinned 2×2 herds, each core computing `2a + 1` on one element | AIR module text | NumPy replay of the per-core body; pins match the layout; modules identical after masking `x_loc` / `y_loc` |
| **Three mappings** (`e12061d`, `three_maps.py`) | Names of data, compute and placement options | Three binds over `WORKERS = Grid((4, 2))`; `report` joins per element; `plan_join` uses `data.plan(w, compute.held_region(w))` | Local / remote reads, hops | Distributed replay equals `2A + 1`; `plan` cross-check; hand-worked hops |
| **Stencil** (`cf1714c`, `stencil.py`) | Same, plus program (elementwise / stencil) | Offsets → `box.shift(off).intersect(domain)` → `data.plan` | Local / remote reads, unique halo, pairs, hops | NumPy reference for every combination; `plan` agreement; hand counts |

### 2.2 What is demonstrated, and where it lives

| Claim | Demonstrated? | Core or experimental |
|---|---|---|
| The PE array can be cut with the data vocabulary (Block, Map, OwnerMap, Layout tree) | yes | **core**, used unchanged |
| Permuted placement leaves the cuts unchanged | yes | core |
| Herd pins can come from a layout, and AIR accepts them (`-air-place-herds-by-token`) | yes, statically | experimental emitter |
| Data and placement are independent in emitted AIR | yes: only `x_loc` / `y_loc` differ | experimental emitter |
| Compute assignment is a `bind` of the iteration space | yes | core, used unchanged |
| Logical locality is derivable with `plan` | yes, for constant offsets | core `plan` + experimental join |
| Placement changes distance, never logical communication | yes, by test | experimental join |
| Compute assignment reaches AIR | **no** | — |
| Stencil reaches AIR | **no** in the experiments. But owner-computes halo data movement **already exists** in `backends/air.py` | core backend (unused by the experiments) |

### 2.3 Duplicated functionality

| Duplicate | Original | Note |
|---|---|---|
| `spatial_proto.linear` | `TableMap.linear()` and `mapping._unlinear` already encode row-major linearisation | One convention, three places |
| `three_maps.pe_of` (enumeration inverse) | `placement_view.held_region(worker)`, plus `solve` for closed form | `THREE_MAPS.md` wrongly called this "missing" |
| `phase1_kernel.build` window arithmetic | `backends/air.py`: `offsets` / `local_region` / `load_local` | Phase 1 bypasses the backend |
| Stencil halo counting | `backends/air.py` `halo_load` / `size_classes` and the `viz` halo picture | Different model (see 2.5) |
| JS mapping logic in three places | `viz.py` JS port (full algebra); spatial tab `compute()`; maps tab `model()` with hard-coded lambdas | Tabs 2 and 3 do not reuse the port |
| `placement_table` | `TreeView` queries plus offset arithmetic | Fine as a helper; the gap is an interior-node region query |

### 2.4 Hard-coded assumptions

- **Phase 1:** data shape equals PE-array shape (one element per core); `range(2)` herd shape; four variant maps.
- **Three mappings / stencil:** 8×4 domain, `Grid((4, 2))`, a 4×2 PE array, one worker per PE, constant offsets, zero padding, reads counted (writes not).
- **Spatial tab:** physical presets 12×8, 16×8 and 8×8; data must be a multiple of the PE array.
- **Maps tab:** option lambdas duplicated from Python dictionaries.

### 2.5 Inconsistent conventions and semantic ambiguities

| Issue | Where | Why it matters |
|---|---|---|
| **Direction of the placement map.** Data / compute maps send *piece → worker*; placement maps send *physical block → worker* | `spatial_proto`, `three_maps.PLACE`, both tabs | Users naturally write worker → PE. The inverse exists (`held_region(worker)`), but the asymmetry is undocumented |
| **"Rank"** | `Grid.rank` = dimensionality; explorer `W#` = row-major rank; spatial `gRank` = segRank · nHerd + herdRank (equal to row-major over (seg, herd)) | Needs one documented enumeration API |
| **Herd coordinates** | `backends/air.herd_space` uses element offsets (`range(0, extent, block)`); Phase 1 uses PE indices (`range(2)`) | Two meanings of `tx` |
| **Axis orientation** | Axis 0 is drawn horizontally (x) in the spatial / maps tabs, and Phase 1 maps data axis 0 to AIR `x_loc`. A NumPy reader expects axis 0 to be rows | Must be stated once |
| **`Layout.level`** | Documented as a memory name (`"L2"`, `"L1"`, read by `fit`); the spatial experiments put `"segment"` / `"herd"` there | One field, two meanings: needs a separate name |
| **"Local" vs "remote"** | Experiments: same logical worker. AIR backend: halos come from the segment's shared L2, so a "remote" read is an L2 read, not PE-to-PE traffic | Locality depends on the memory level. No hierarchy-aware definition exists |
| **`DataSource` for non-data domains** | Iteration spaces and PE arrays are `DataSource(None, shape)` | The name suggests storage; the concept is a domain |
| **"Owner computes"** | Changed meaning in `cf1714c` (now follows the data mapping) | Fixed; record as a convention |

### 2.6 Potential correctness issues

1. **Generated page edited by hand (high).** `docs/explorer.html` comes from `examples/gallery.py`. Regenerating it drops both new tabs. `test_viz.py` writes a fresh page and never sees the committed one, so nothing catches this.
2. **Wrong claim in `THREE_MAPS.md` (medium):** "No worker → PE direction". Correct it.
3. **Browser tests ignore `CHROMIUM` (low):** core tests fail rather than skip when the default Playwright browser is missing.
4. **Stale documentation (low):**
   - the `mapping.py` docstring says several pieces per PE "is a later extension", but `OwnerMap` supports it;
   - `HANDOFF.md` names `docs/ML_PATTERNS.md`, but the file is `docs/Machine_Learning_Layouts.md`;
   - `FEATURES.md` does not list the spatial or compute experiments (e.g. "Storage layout vs compute layout ❌", although the pattern is demonstrated by reuse).
5. **Placement validity is not checked.** `bind` checks that every PE has exactly one owner. It does not check that a worker's footprint is one rectangle. That happens to hold for `Block` cuts, but would not for a `TableMap` over several cuts.

### 2.7 Missing connections between experiments

- **Phase 1 is the only AIR path for placement**, and it ignores compute assignment and stencils.
- **The stencil experiment is flat** (workers = PEs). It never meets the segment / herd hierarchy.
- **The spatial tab and the maps tab** use two separate models (segments / herds vs flat workers) and share no code.
- **The backend's halo machinery** (owner-computes stencil on AIR) and the stencil experiment describe the same thing in two vocabularies (`halo=1` vs five offsets).

---

## 3. Common vocabulary and semantics

All names below are **existing** unless marked otherwise.

| Concept | Represents | Input → output | Implemented by | Domain-independent? | Relations |
|---|---|---|---|---|---|
| **Domain** | A finite index set being laid out | shape → `Box.full(shape)` (regular) or ids (irregular) | `DataSource(handle, shape)`, `Box`, `IndexSet` | yes | Cut by a decomposition. *Name issue: `DataSource` is used for non-data domains* |
| **Shape** | Extents of a regular domain | tuple of ints | `global_shape` | yes | — |
| **Grid** | The logical owner space (workers, ranks, herd points) | shape → coordinates (row-major `coords()`) | `Grid` | yes | Target of every mapping. *Missing: linear rank API* |
| **Decomposition** | Partition of a domain into pieces | domain → pieces `t` with regions | `Decomposition`, `Block`, `UnevenBlock`; `owner_array` for irregular | yes (regular); irregular via runs | Input to mapping |
| **Mapping** | Which grid point(s) hold each piece | piece `t` → primary grid point (+ replicas) | `Map`, `OwnerMap`, `TableMap`, `Replicate` | yes | With a decomposition, forms a layout |
| **Layout** | Decomposition + mapping, unbound; optionally with inner levels | — | `tree.Layout` (single level when `inner=None`); `cyclic()` etc. return `(cut, map)` tuples | yes | `bind` / `bind_tree` make it concrete. *Inconsistency: `bind` takes `(cut, map)`, not a `Layout`* |
| **Bound layout (view)** | A layout applied to a domain | — | `DistributedView`, `TreeView` | yes | The object all queries live on |
| **Hierarchy** | Layout inside each piece | outer piece → inner layout | `Layout.inner` / `overrides` (levels kept); `nest` (flattened) | yes | Paths name leaf owners |
| **Logical identity** | Name of an owner | grid coordinate; path `(c₀, c₁, …)` in a tree | `Coord`, `Path` | yes | — |
| **Enumeration** | Order of grid points / pieces | coordinate ↔ integer | `Grid.coords()` order; `TableMap.linear()`; `_unlinear` | yes | *No public API; three private versions* |
| **Ownership** | Who holds an element | element → grid point(s) | `primary_owner`, `holders` | yes | Primary vs replica |
| **Resource footprint** | What an owner holds | grid point → region(s) | `held_region(s)`, `local_shape`, `max_local_shape`, `TreeView.fit` | yes | For placement, this **is** the physical footprint |
| **Physical placement** | Which hardware a logical worker occupies | worker → PE region | A view over the PE-array domain; `held_region(worker)`; `solve` for closed form | interpretation | Category-specific validity (exclusive, rectangular) |
| **Computation assignment** | Which worker executes each iteration | iteration → worker | A view over the iteration domain | interpretation | Owner computes = same layout as data |
| **Access relation** | Data read by an iteration | iteration → set of data indices | **Not in core.** Special cases: `halo` radius (backend, viz), `CSRPattern` (irregular), `OFFSETS` (experiment) | category-specific | Turns compute regions into requests |
| **Communication request** | Data a worker needs | worker → region(s) | `plan(pe, Box)` request; irregular: ghosts from `inspect` | yes (Box) / irregular | Derived from compute ⨯ access |
| **Communication plan** | How a request is satisfied | request → transfers (`region`, `src_pe`, `local`) | `MaterializationPlan` / `Transfer`; `GhostSchedule` | yes | Placement adds distances (experimental) |

**Are data, compute and spatial layouts distinct abstractions?** The evidence says **no**: they are one representation, a `DistributedView` over a domain with a grid of logical owners, under three interpretations. The real differences are:

1. **What the domain is.** Data elements, iterations, or physical PEs.
2. **What "holding a piece" means.**
   - Data: storing it.
   - Compute: executing it.
   - Placement: occupying it, which forces the map direction to be physical → logical.
3. **Which invariants and options make sense.**

   | Option | Data | Compute | Placement |
   |---|---|---|---|
   | Replication | replicas | redundant compute | not meaningful |
   | Holes (unowned elements) | invalid | invalid | needed (reserved tiles) |
   | Rectangular footprint | optional | optional | required |
4. **Which queries matter.**
   - Data: local indexing.
   - Compute: requests derived via accesses.
   - Placement: origin / footprint, for AIR `at=`.

So the design should **keep one representation and add role-specific validation and queries**, not three classes.

---

## 4. Identified design problems (ranked)

| # | Problem | Severity |
|---|---|---|
| P1 | Generated explorer page carries hand edits that regeneration deletes | high (data loss) |
| P2 | No access relation; requests are hand-built boxes. Three partial versions exist (`halo`, `CSRPattern`, `OFFSETS`) | high (semantic gap) |
| P3 | Nothing ties data, compute and placement to one named worker grid; shared by convention only | medium |
| P4 | Placement direction (physical → logical) is undocumented and counter-intuitive; no placement-specific validation | medium |
| P5 | No public enumeration / rank API; `Grid.rank` name clash | medium |
| P6 | `Layout.level` means both memory level and hierarchy name | medium |
| P7 | Locality is defined at one level; the AIR backend's L2 halo reads and the experiments' "remote" disagree | medium |
| P8 | Phase 1 AIR emission bypasses `backends/air.py`; two herd-coordinate conventions | medium |
| P9 | Three JS mapping implementations; tabs 2 and 3 hard-code mappings | medium |
| P10 | `bind` takes `(cut, map)` while trees take `Layout`; two spellings of one idea | low |
| P11 | `DataSource` name for non-storage domains | low |
| P12 | Stale docs; browser tests ignore `CHROMIUM` | low |

---

## 5. Alternative abstraction designs

### 5.1 How to relate data, compute and placement

**A. Roles by convention (minimal).** Keep three plain views. Add free functions that take them explicitly.

```python
# PROPOSED
from distlayout import bind, requests, locality
reqs = requests(compute, access, worker)     # Boxes this worker needs
locality(data, compute, access)              # local / remote counts, via plan
```

- *Pro:* no new class; matches today's code; nothing to learn.
- *Con:* nothing checks that the three share a grid; every call repeats the arguments.

**B. A thin container over one worker grid (recommended for discussion).** One object names the shared grid and holds the views. It *adds no new mapping semantics*; it validates shared grids and hosts the cross-view queries.

```python
# PROPOSED
ex = Execution(workers=Grid((4, 2)),
               data={"A": bind(A, *block_2d), "B": bind(B, *block_2d)},
               compute=bind(Domain((8, 4)), *block_2d),          # iteration space
               place=bind(Domain((4, 2)), pe_cut, pe_map),       # PE array (physical -> logical)
               reads={"A": Access.offsets([(0,0),(-1,0),(1,0),(0,-1),(0,1)])})
ex.requests(worker)          # {"A": [Box, ...]}
ex.plan(worker)              # {"A": [MaterializationPlan, ...]}
ex.footprint(worker)         # physical Box (from place.held_region)
```

- *Pro:* one place for shared-grid checks and composed queries; explorer and AIR consume one object.
- *Con:* a new public class. The name and scope need agreement. Risk of growing into a program representation.

**C. Typed role wrappers.** `DataLayout`, `ComputeLayout` and `Placement` wrap `DistributedView` with role validation.

- *Pro:* role-specific checks are explicit (exclusive placement, no replication on placement).
- *Con:* three types for one representation. Users must convert between them. It duplicates queries.

**Assessment:** A is enough for the library core. B is worth it only if the explorer and AIR adapter both consume it. C conflicts with the finding that the representation is shared. **OPEN Q1.**

### 5.2 Placement direction

**P1. Keep physical → logical** (today). The PE array is a domain; the owner map says who occupies each block; footprints come from `held_region(worker)`.

- Reuses everything, including `solve` for a closed form.
- Holes need the "every element owned" invariant relaxed.

**P2. Forward worker → origin map** (PROPOSED). `Placement(workers, footprint=(2, 2), origin={0: "t0 * 2", 1: "t1 * 2"})`, written in the same expression language over worker coordinates, with the occupancy view derived and validated for exclusivity.

- Natural to write.
- Holes are free (unoccupied PEs).
- Needs an injectivity / overlap check, and a new small type.

**OPEN Q2.** P1 is consistent with the vocabulary; P2 is easier to read. Both can coexist if P2 builds a P1 view.

### 5.3 Access relation

| Option | Form | Reuse | Covers |
|---|---|---|---|
| **Offsets** | `Access.offsets([(0,0), (-1,0), …], boundary="zero")` | `Box.shift` / `intersect` + `plan` (shown in `stencil.py`) | Constant-offset stencils |
| **Halo radius** | `halo=1` (as in `backends/air.py`, `viz`) | Existing backend `size_classes` / `halo_load` | Box neighbourhoods (9-point for 2-D), owner computes only |
| **Quasi-affine access map** | `Access.affine({0: "t0 + 1", 1: "t1"})`, one per read, in **iteration** coordinates | `expr.py` parser / printer; maps a compute `Box` to a data `Box` when each data axis depends on one iteration axis | Offsets, transposes, broadcasts, strided reads |
| **Pattern (irregular)** | `CSRPattern` | `inspect` | Sparse / unstructured |

**Recommendation for discussion:** the quasi-affine access map is the unifying form. Offsets are its simplest case, and it reuses `expr.py`. The halo radius stays as a backend convenience. `CSRPattern` remains the irregular path. **OPEN Q3:** do we need non-rectangular images (diagonal accesses) at all in the first version?

### 5.4 Where locality is judged

- **L1. Logical-worker level** (today's experiments).
- **L2. Per hierarchy level** (PROPOSED). `plan` is asked at a named level of a `TreeView` ("remote at herd level, local at segment level" = L2 read, as the AIR backend does).

The feature list already has "planning requests across a tree ❌". **OPEN Q4.**

---

## 6. Proposed public API examples

Each example shows the **current** code, which runs today. Proposed lines are marked `# PROPOSED`.

### 6.1 Basic block decomposition

```python
from distlayout import Block, Box, DataSource, Decomposition, Grid, Map, bind
A = DataSource(None, (100,))                                # or any handle with .shape == (100,)
view = bind(A, Decomposition(Block(0, 4)), Map(Grid(4), {0: 0}))
view.primary_owner(57)          # (2,)
view.held_region((2,))          # [50:75)
view.plan((1,), Box((20,), (40,)))   # local [25:50), remote [20:25) from (0,), [50:60) from (2,)
```

```python
view = bind(A, Layout(Decomposition(Block(0, 4)), Map(Grid(4), {0: 0})))   # PROPOSED: bind accepts a Layout
```

- **Why:** one spelling for flat and hierarchical layouts.
- **AIR:** `herd_space`, `alloc_local`, `load_local` (existing).

### 6.2 Hierarchical decomposition

```python
from distlayout import Layout, bind_tree
tree = bind_tree(DataSource(None, (16, 32)), Layout(Decomposition(Block(0, 2)), Map(Grid(2), {0: 0}), level="L2",
                             inner=Layout(Decomposition(Block(1, 4)), Map(Grid(4), {0: 0}), level="L1")))
tree.primary_owner((5, 9))      # ((0,), (1,)): outer piece 0, inner PE 1
tree.held_regions(((0,), (1,))) # (Box(offset=(0, 8), size=(8, 8)),): global coordinates
tree.fit({"L2": 512*1024, "L1": 64*1024}, element_bytes=4)   # 1024 B fullest L2, 256 B fullest L1
tree.flatten()                  # an ordinary view (nest)
```

- **AIR:** not yet for trees ("Layout tree … AIR ❌" in `FEATURES.md`).

### 6.3 Segment and herd placement

```python
# EXISTING primitives (as in spatial_proto.spatial_tree)
pes = bind_tree(DataSource(None, (12, 8)),
                Layout(Decomposition(Block(0, 2), Block(1, 2)), seg_map, level="segment",
                       inner=Layout(Decomposition(Block(0, 3), Block(1, 2)), herd_map, level="herd")))
pes.primary_owner((7, 5))                      # (logical segment, logical herd) occupying PE (7, 5)
pes.view.held_region(seg)                      # physical footprint of logical segment `seg`
pes.children[seg].view.held_region(herd)       # herd footprint, in segment coordinates
```

```python
# PROPOSED alternatives
pes = bind_tree(Domain((12, 8)), Layout(..., name="segment", inner=Layout(..., name="herd")))   # name vs memory level
pes.region(path=(seg,))                        # interior-node region in global coordinates
pes.region(path=(seg, herd))                   # herd footprint, global
```

- **Composition:** the segment and herd maps are independent; the cuts are unchanged by placement.
- **AIR:** `air.herd(..., at=origin)` from the herd footprint. Segments cannot be pinned in the DSL today.

### 6.4 Independent data and compute mappings

```python
# EXISTING (three_maps.py)
WORKERS = Grid((4, 2))
data    = bind(DataSource(None, (8, 4)), Decomposition(Block(0, 4), Block(1, 2)), Map(WORKERS, {0: 0, 1: 1}))
compute = bind(DataSource(None, (8, 4)), Decomposition(Block(0, 4), Block(1, 2)),
               OwnerMap(WORKERS, {0: "(t0 + 1) mod 4", 1: "t1"}))
data.plan(w, compute.held_region(w))           # what w must fetch to run its iterations
```

```python
# PROPOSED (design B)
ex = Execution(workers=WORKERS, data={"A": data}, compute=compute, reads={"A": Access.identity()})
ex.plan(w)["A"]
```

### 6.5 Independent physical placement

```python
# EXISTING
place = bind(DataSource(None, (4, 2)), Decomposition(Block(0, 4), Block(1, 2)),
             OwnerMap(WORKERS, {0: "(t0 mod 2) * 2 + t0 floordiv 2", 1: "t1"}))   # physical slot -> worker
place.held_region(w)            # physical PE(s) of worker w  (the worker -> PE direction)
```

```python
# PROPOSED (alternative P2: forward form)
place = Placement(WORKERS, pe_grid=(4, 2), origin={0: "(t0 mod 2) * 2 + t0 floordiv 2", 1: "t1"})
```

### 6.6 Elementwise computation

```python
# EXISTING: owner computes, so the compute layout is the data layout; the access is identity.
data = bind(A, cut, Map(WORKERS, {0: 0, 1: 1}))
assert data.plan(w, data.held_region(w)).is_local
```

```python
reads = {"A": Access.identity()}   # PROPOSED
```

- **AIR:** `load_local` / `store_local` today. With placement, `at=` from 6.5.

### 6.7 Five-point stencil

```python
# EXISTING (stencil.py), no new library type
OFFSETS = [(0, 0), (-1, 0), (1, 0), (0, -1), (0, 1)]
reqs = [b.shift(o).intersect(Box.full(shape)) for b in compute.held_regions(w) for o in OFFSETS]
plans = [data.plan(w, r) for r in reqs if r is not None and not r.empty]
# EXISTING AIR path for owner computes: copy_kernel(view, halo=1) / halo_load(view, tile, coords, 1)
```

```python
# PROPOSED
reads = {"A": Access.offsets(OFFSETS, boundary="zero")}
# or, the same in the quasi-affine form
reads = {"A": [Access.affine({0: f"t0 + {di}", 1: f"t1 + {dj}"}) for di, dj in OFFSETS]}
```

**Why the proposals help.**

- **Composition.** Access × compute gives requests; requests × data gives plans (existing `plan`); plans × placement give distances.
- **Connection to AIR.** For owner computes, the existing `halo_load` already emits the transfers. An offsets access with radius 1 on a placement map *is* `halo=1` minus the corners.

---

## 7. Feature support matrix

Key:

- ✅ supported
- ♻️ supported through reuse
- 🔧 requires a small extension
- ≠ requires different semantics
- — not applicable
- ⏸ deferred

| Feature | Data | Compute (iteration space) | Spatial (PE array) |
|---|---|---|---|
| Regular domains | ✅ | ♻️ `DataSource(None, shape)` | ♻️ |
| Block decomposition | ✅ | ♻️ | ♻️ |
| Uneven decomposition | ✅ | ♻️ (load imbalance by design) | ≠ uneven herds are legal in AIR, but footprints must stay rectangular and exclusive |
| Mapping primitives (Map / OwnerMap / TableMap) | ✅ | ♻️ | ♻️ (direction physical → logical) |
| Permutations | ✅ quasi-affine; `TableMap` 1-coord | ♻️ | ♻️; 🔧 `TableMap` over several cuts for arbitrary permutations |
| Replication | ✅ replicas | ≠ redundant compute (meaningful, untested) | — not meaningful |
| Hierarchical composition | ✅ `nest`, `Layout` trees | ♻️ | ♻️ segment → herd tree |
| Local / global coordinates | ✅ | ♻️ (iteration-local indices) | ♻️ (PE within herd) |
| Rank enumeration | 🔧 no public API | 🔧 | 🔧 (spatial ranks via `spatial_proto.linear`) |
| Forward mapping (element → owner) | ✅ `primary_owner` | ✅ | ✅ (PE → logical id) |
| Inverse mapping (owner → elements) | ✅ `held_regions`; closed form `solve` | ✅ | ✅ (worker → PE) |
| Ownership | ✅ | ≠ "executes" | ≠ "occupies"; 🔧 holes for reserved tiles |
| Resource footprint | ✅ `local_shape`, `fit` | 🔧 (work per worker = volume) | ✅ `held_region` = physical footprint; 🔧 rectangle / exclusivity check |
| Access relations | — | 🔧 offsets / affine (`OFFSETS` experimental; `halo` in backend) | — |
| Communication planning | ✅ `plan` (explicit `Box`) | 🔧 requests from accesses | ♻️ distances (experimental); ⏸ routing |
| Sparse / unstructured domains | ✅ `owner_array`, `inspect` | ⏸ (sparse iteration spaces) | — |

**Coherent initial feature set (proposal):**

- regular domains;
- Block / UnevenBlock;
- Map / OwnerMap, with `TableMap` on data only;
- two-level hierarchy (segment → herd) for placement;
- one worker grid shared by data and compute;
- constant-offset and identity accesses;
- `plan`-based requests;
- footprints from `held_region`.

Irregular data stays fully supported, outside the unified container.

---

## 8. AIR integration design

### 8.1 Flow

```
layout specs (data views, compute view, placement tree, accesses)
        │  bind / bind_tree           (existing)
        ▼
bound views ── queries: held_region, footprint, plan, solve recipes   (existing; access → requests: proposed)
        │
        ▼
backends/air.py adapter     (existing for one view; proposed: placement + compute + multiple tensors)
        │  air.api: launch / segment / herd(at=) / alloc / ops.load / ops.store
        ▼
AIR-MLIR (module.build)
```

### 8.2 What maps to what

| AIR construct | Source in distLayout | Today |
|---|---|---|
| `air.launch` | One per program | `copy_kernel` and Phase 1 create it |
| `air.segment` | Outer level of the placement tree; one per logical segment, or one per `TreeView.classes()` class | Phase 1: one per logical segment (unpinned) |
| `air.herd` shape | Herd footprint size (`held_region(worker).size`) | Phase 1 hard-codes `range(2)` |
| `air.herd(at=)` | Absolute herd origin = segment origin + herd origin | Phase 1 (via `placement_table`) |
| `air.alloc` L2 | Segment data window: data view region per segment | Phase 1 by hand; `copy_kernel` whole tensor |
| `air.alloc` L1 | `local_shape` / `region_shape(halo)` | backend |
| Logical data windows | `offsets` / `local_region` / `slice_key` (affine `IndexExpr`) | backend; Phase 1 recomputes them |
| Compute assignment | Compute view: which iterations herd point `x` runs = `compute.held_regions(x)`, in closed form via `solve` | **not emitted anywhere** |
| DMA (`air.ops.load` / `store`) | `plan` transfers or windows; `halo_load` / `store_owned` | backend |
| Channels | PE-to-PE transfers from `plan.remote` | **none**: the backend reads halos from L2 |
| Coordinate expressions | `solve` recipes over herd coordinates (`IndexExpr`) | backend |

### 8.3 Consolidation steps (PROPOSED)

1. **One herd-coordinate convention.** Choose PE indices (Phase 1) or element offsets (`herd_space`), and convert in one function. **OPEN Q5.**
2. **Move Phase 1's structure into the backend** as `emit_placed(data_views, place_tree, body)`. It loops over segments and herds and uses the existing `load_local` / `store_local` / `halo_load` for windows. The per-core body stays user code.
3. **Owner-computes stencil.** Reuse `halo_load(view, tile, coords, 1)` and `store_owned`; no new emission code.
4. **Non-owner compute** (shifted / strips). Emit loads from the plan's remote transfers, still from L2. Channels only when L2 is not shared: deferred.

### 8.4 Limits: AIR bindings vs distLayout

| Limitation | Belongs to |
|---|---|
| `air.segment` has no `at=` | AIR Python bindings |
| Segment unroll is column-only | AIR |
| `-air-flatten-segment` accepts one herd per segment | AIR pass |
| `air.mpi.placement` affine maps cover one herd | AIR |
| Static transfer sizes (one branch per size class) | AIR DSL; handled by the backend |
| Herds are 1-D / 2-D | AIR DSL |
| No compute-assignment emission; no channels; Phase 1 outside the backend | distLayout |
| No holes in a placement (reserved rows) | distLayout invariant |
| Trees not emitted | distLayout |

### 8.5 Readable MLIR target

The goal is golden-text tests per example, masking only generated SSA names. The existing check, Phase 1 modules identical after masking `x_loc` / `y_loc`, is the model to follow.

---

## 9. Explorer design

### 9.1 Current state

| Tab | Source | Mapping logic | Tied to Python by |
|---|---|---|---|
| Data layout | **Generated**: `viz.render_explorer` via `examples/gallery.py` | JS port of the full algebra (cuts, owner expressions, halo, trees) | `tests/test_viz.py`, `tests/test_combinations.py` |
| Spatial layout (AIR) | Hand-edited into the generated file | `compute()` with its own `MAPS` table | `docs/unified_layout/test_explorer.py` |
| Data · compute · placement | Hand-edited into the generated file | `model()` with hard-coded lambdas | `docs/unified_layout/test_explorer.py` |

**Reusable components:**

- cell-grid SVG drawing;
- owner colours;
- the halo-import arrows (data tab);
- the presets / guided-example rows;
- code tabs;
- the browser-test harness that compares the page with Python.

**Problems:**

- P1 (regeneration deletes tabs 2 and 3).
- Three mapping implementations.
- Tabs 2 and 3 cannot show arbitrary expressions, though the data tab can.
- The data tab's halo radius and the maps tab's stencil are the same idea shown twice.
- There is no view of the generated AIR for tab 3.

### 9.2 Proposed minimal architecture

```
Python  ── to_spec(view) / to_spec(tree)   (existing)  + to_spec for {data, compute, place, accesses}   (PROPOSED)
   │        JSON: cuts + owner expressions + names
   ▼
page    ── one JS port (existing, viz.py) evaluates every spec; tabs differ only in which views they draw
```

### 9.3 Smallest improvements, in order

1. **Stop the data loss.** Move tabs 2 and 3 into `viz.py`'s template (or into a static file that `render_explorer` includes), so `gallery.py` reproduces the committed page. Add a test that regenerates and compares with `docs/explorer.html`.
2. **Use the existing port.** Tabs 2 and 3 load specs exported from Python (`to_spec` of each view) instead of hard-coded lambdas. The data-tab port already evaluates owner expressions.
3. **Merge the stencil and halo views:** an access drawn as halo arrows in the existing style.
4. **Show the Python spec and the AIR excerpt** from the same exported object. No server and no compiler in the browser: artifacts are pre-generated, as today.

---

## 10. Educational example organization

Reuse only existing experiments and presets.

| # | Example | Teaches | APIs | Expected output | Visualization | AIR | Minimal test |
|---|---|---|---|---|---|---|---|
| 1 | **Block** (100 elements, 4 PEs) | Cut, then map; ownership | `Block`, `Map`, `bind`, `primary_owner`, `held_region` | Owner of 57 is PE 2; PE 2 holds [50:75) | Data tab "Block" preset | ✅ `copy_kernel` | Ownership equals `i // 25` |
| 2 | **Cyclic / owner map** | Expressions; several pieces per PE | `cyclic`, `OwnerMap` | Element `i` → PE `i mod 4` | Data tab presets | ✅ | `primary_owner(i) == i % 4` |
| 3 | **Halo request** | `plan`: local vs remote | `plan`, `Box` | Transfers split at piece boundaries | Data tab halo arrows | ✅ `halo_load` | Plan regions cover the request |
| 4 | **Hierarchy** | Layout inside each piece; paths | `Layout`, `bind_tree`, `fit` | Paths, `fit` result | Data tab tree presets | ❌ trees | Tree vs `flatten` agree |
| 5 | **PE array as a domain** | Placement = layout of hardware | `bind_tree` over `(12, 8)` | Segment / herd footprints | Spatial tab steps 1–3 | ✅ Phase 1 pins | Footprints tile the array exactly |
| 6 | **Move placement** | Placement independent of cuts | Permuting `OwnerMap` | Only origins move | Spatial tab "Placement" | ✅ only `x_loc` / `y_loc` change | Module text identical after masking |
| 7 | **Compute ≠ data** | Compute assignment as a bind | Three binds, `plan` | 0 / 32 local reads (shifted) | Maps tab examples 1–4 | ❌ | `plan_join == report` |
| 8 | **Stencil** | Access pattern → requests | Offsets, `Box.shift`, `plan` | 40 of 136 reads remote (owner computes) | Maps tab examples 5–7 | ⚠️ owner computes via `halo_load` | NumPy reference |

Example 1 needs no prior knowledge. Examples 5–8 should each come with a 10-line script, extracted from the existing experiment files, not newly written workloads.

---

## 11. Incremental implementation roadmap (PROPOSED)

Each milestone is small, keeps all existing tests green, and depends only on earlier ones.

### M0 — Stabilize what exists (no API change)

- **Objective:** remove hazards found in this review.
- **Changes:**
  - move explorer tabs 2 and 3 into the generator path (P1);
  - add a regenerate-and-compare test;
  - honour `CHROMIUM` in the core browser tests;
  - correct `THREE_MAPS.md` (the worker → PE direction exists);
  - fix stale docs (`mapping.py` docstring, `HANDOFF.md` path, `FEATURES.md` rows for compute and placement).
- **Tests:** the existing suite, plus regeneration equality.
- **Done when:** `gallery.py` reproduces `docs/explorer.html` exactly and the full suite passes with only AIR skips.

### M1 — Conventions and vocabulary

- **Objective:** make the semantics explicit before adding API.
- **Changes:**
  - a `docs/CONCEPTS.md` with section 3's table, the placement direction, the axis-orientation rule and the enumeration rule;
  - `Grid.linear(coord)` / `Grid.coord(rank)` built from the existing `_unlinear` (the only code change).
- **APIs:** `Grid`.
- **Tests:** round trip, and agreement with `TableMap.linear()`.
- **Done when:** the experiments use `Grid.linear` instead of local copies.

### M2 — One spelling of "layout"

- **Objective:** `bind(source, Layout(...))` accepted alongside `(cut, map)`.
- **Also:** decide OPEN Q6 (the `Domain` name) and Q7 (the `level` vs `name` split).
- **APIs:** `bind`, `Layout`.
- **Tests:** both spellings give equal views.
- **Depends on:** M1.

### M3 — Placement semantics

- **Objective:** placement as a validated interpretation.
- **Changes:**
  - a placement validity check (exclusive, rectangular footprints);
  - an interior-node region query on `TreeView` (`region(path)`);
  - optionally the forward form (Q2).
- **Reuse:** `held_region`, `solve`.
- **Examples:** 5 and 6.
- **Tests:** existing spatial tests, moved from `docs/` into `tests/`.
- **Depends on:** M1, M2.

### M4 — Access relation and requests

- **Objective:** requests derived from compute × access.
- **Changes:** a minimal `Access` (identity, offsets with boundary policy; affine if Q3 says so), and `requests(compute, access, worker) → [Box]`. Reuse `plan` unchanged.
- **Examples:** 7 and 8.
- **Tests:** the existing three-mappings and stencil tests rewritten against the API; the NumPy reference stays.
- **Depends on:** M2.

### M5 — Shared worker space (only if design B is chosen)

- **Objective:** a container that validates shared grids and hosts `requests`, `plan` and `footprint`.
- **Tests:** shared-grid mismatch errors; the same numbers as M4.
- **Depends on:** M3, M4.

### M6 — AIR consolidation

- **Objective:** Phase 1 through `backends/air.py`.
- **Changes:**
  - one herd-coordinate convention (Q5);
  - `emit_placed(...)` using `load_local` / `store_local` / `halo_load`.
- **Examples:** elementwise with placement; owner-computes stencil.
- **Tests:** existing Phase 1 checks (pins, masked identity) on a node with AIR.
- **Depends on:** M3, M4.

### M7 — Readable AIR-MLIR

- **Objective:** golden-text tests for the elementwise and owner-computes stencil modules.
- **Done when:** the text is stable and diff-reviewable.
- **Depends on:** M6.

### M8 — Explorer alignment

- **Objective:** tabs 2 and 3 consume Python-exported specs and use the single JS port; the stencil is drawn with the halo machinery.
- **Tests:** the existing browser tests, extended.
- **Depends on:** M0, M4.

### M9 — Documentation and examples

- **Objective:** section 10's examples as short scripts with tests; README sections updated.
- **Depends on:** M4, M6.

---

## 12. Open design questions

| # | Question | Options | Leaning |
|---|---|---|---|
| Q1 | Relate data, compute and placement by convention, a container, or typed wrappers? | A / B / C (5.1) | A now; B if the explorer and AIR both need one object |
| Q2 | Placement written physical → logical (today) or worker → origin? | P1 / P2 (5.2) | Keep P1 as the representation; consider P2 as a constructor that builds it |
| Q3 | Access relation: offsets only, or quasi-affine maps from the start? | 5.3 | Affine form with offsets as a helper, if non-rectangular images are out of scope |
| Q4 | At which level is "local" judged in a hierarchy? | Logical worker / per tree level | Per level; needs "planning across a tree" |
| Q5 | Herd coordinates: PE indices or element offsets? | — | PE indices, converted at the window boundary |
| Q6 | Rename `DataSource` for non-storage domains? | Keep / alias `Domain` / new type | Alias, no behaviour change |
| Q7 | Split `Layout.level` into a memory level and a hierarchy name? | — | Yes, as two optional fields |
| Q8 | Allow holes in placement (reserved memtile / shim rows)? | Relax "every element owned" for placement only / model reserved rows as a separate segment | Undecided; affects `validate` |
| Q9 | Should replication be allowed in compute layouts (redundant halo compute)? | — | Defer; document as meaningful but untested |
| Q10 | Which test oracles stay in `docs/` vs move to `tests/`? | — | Move spatial and stencil checks into `tests/` with the API they test |
