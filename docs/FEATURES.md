# Feature list

Where distlayout stands overall. This is the one list to keep current: update it in the same commit as any feature. Sections 1–8 describe the **library** (`distlayout/`). Section 9 lists experiments, which are not part of it.

✅ done · ⚠️ partly · ❌ not yet · ⏸ on hold · — doesn't apply

"AIR ✅" means the real `air.api` builds the module and it's checked structurally. Nothing has been compiled for or run on an NPU yet.

## 1. Structured sharding

| Feature | Core | Explorer | AIR |
|---|---|---|---|
| Block | ✅ | ✅ | ✅ byte-identical to upstream `eltwise_add` |
| Uneven block (`parts=` / `sizes=`, balanced / tail) | ✅ | ✅ | ✅ one branch per size class |
| Replication (primary + replicas) | ✅ | ✅ | ✅ |
| Rectangular halo (`plan`, any boundary mode) | ✅ | ✅ | ✅ read from L2 |
| Partial source (a buffer holding one window of the tensor) | ✅ | — | ⚠️ inside the window only |
| Cuts that fall only on a granularity (`granularity=128`) | ❌ | ❌ | ❌ |
| 3-D PE grids | ✅ | ✅ | ❌ `air.api` herds are 1-D / 2-D |
| Domains (`Domain(shape, name)`): identity by shape and name, rank 0, empty extents | ✅ | — | — |
| Piece-local coordinates and linear piece ids from a decomposition alone (`local_index`, `global_index`, `partition_domain`) | ✅ | — | — |
| Explicit enumeration order (`linearize`, `delinearize`, `Grid.coords(order)`: C, F, any axis order) | ✅ | — | — |
| Coverage check of axis rules: built-in rules verified by construction; custom rules' tiling verified, `part_of` checked at part boundaries only | ✅ | — | — |
| Empty pieces (`Block` on extent 0, `"tail"`, `sizes` with zeros) | ✅ | ⚠️ not tested | ⚠️ not tested |
| Rank checks on every region operation (`plan` checks since 07; `Box.contains_box`, `Box.intersect`, `Box.shift` and `source_region` still truncate mismatched ranks silently: known bugs) | ⚠️ | — | — |
| Binding many uneven parts in linear time (each `UnevenBlock.bounds` is O(parts), so a view over k parts costs O(k²)) | ❌ | — | — |

## 2. Affine owner maps

| Feature | Core | Explorer | AIR |
|---|---|---|---|
| Quasi-affine owner expressions (`OwnerMap`) | ✅ | ✅ | ✅ owner-map inversion |
| Cyclic, block-cyclic, skew, tile split | ✅ | ✅ | ✅ |
| Several pieces per PE | ✅ | ✅ | ✅ |
| Rank split (`refine`) | ✅ | ✅ | ✅ |
| Non-invertible maps (gcd > 1, non-linear, repeated coordinate) | ✅ | ✅ | ✅ guards and guarded scans |
| Owner maps with uneven tiles | ✅ | ✅ | ❌ refused with a reason |
| Owner maps with halo | ✅ | ✅ | ❌ refused with a reason |
| One map abstraction (`IndexMap`) over `Map`, `OwnerMap`, `TableMap` | ✅ | — | — |
| Explicit map endpoints (`m.on(source, destination)` → `BoundMap`), named-domain matching rules | ✅ | — | — |
| Map composition keeping its parts (`compose`, `Composed.replace`), bindable | ✅ | ⚠️ drawn flat | ✅ flat form, same module as the flat map |
| Reverse queries on maps: `preimage`, `inverse` (placement or table), `is_bijective` (by enumeration) | ✅ | — | — |
| Composition after a replicated map (relations) | ❌ refused | — | — |
| Binding a map whose source domain is named (`Layout(..., pieces=)`; without it, refused) | ✅ `bind`, `bind_tree`, `flatten`; ❌ `nest` refuses it | ❌ not carried | ❌ not carried (nor by `to_attr`) |
| Binding a leaf `Layout` (`bind(source, layout)`), kept as `view.layout`; one abstraction for data, compute and spatial use | ✅ | — | — |
| Endpoint checks at `Layout` construction (shape-free); binding errors name the failing component | ✅ | — | — |

## 3. Irregular partitions

| Feature | Core | Explorer | AIR |
|---|---|---|---|
| Owner arrays (`owner_array`, `TableMap`) | ✅ | ✅ | ✅ `ghost_load` |
| Sparse access pattern (`CSRPattern`) | ✅ | ✅ | — |
| Inspector: owned, ghosts, import / export lists, local CSR | ✅ | ✅ | ✅ ghost gather |
| Count-balanced partitioners (block, random, BFS), `renumber` | ✅ | ✅ | — |
| Cost-aware partitioner (balance FLOPs or bytes, not counts) | ❌ | ❌ | — |
| Rectangle partitions (`rectangle_fetch`) | ✅ | ✅ | ❌ |
| Executor: `scatter` / `exchange` / `spmv` / `gather` | ✅ | — | ⚠️ data movement only |
| Owner tables over several cuts (`TableMap` on 2-D pieces) | ⚠️ map queries and composition only (`.on((2, 3))`); binding refused | ❌ | ❌ |
| Patterns that change at run time | ❌ | ❌ | ❌ |

## 4. Composition

| Feature | Core | Explorer | AIR |
|---|---|---|---|
| One inner layout in every piece (`nest`) | ✅ | ✅ | ✅ when the result is an emittable owner map |
| Layout tree: default inner layout, per-piece overrides, any depth (`Layout`, `bind_tree`) | ✅ | ✅ | ❌ |
| Inner-layout classes (`classes`) | ✅ | ✅ in the notes | ❌ |
| Per-level capacity check (`fit`, no halos yet) | ✅ | ✅ | ❌ |
| Worker paths at any level: interior-worker regions and local / global coordinates, `subtree(path)` | ✅ | ❌ | — |
| Hierarchy coordinate contract (five coordinate systems, piece-keyed overrides, flat correspondence, explicit linear order), tested on the 12x8 example | ✅ | — | — |
| Spatial placement checks (`placement_problems`, `check_placement`): exclusive, rectangular, occupied, opt-in and selectable, on flat views and trees | ✅ | ❌ | — |
| Spatial size or capacity bounds per level (e.g. herd shape limits), target placement limits | ❌ (memory capacity: `fit`) | ❌ | ❌ |
| Cross-layout worker compatibility (`shared_workers`: data, compute, output and placement views name one worker domain; flat views only) | ✅ | ❌ | — |
| Worker compatibility of layout trees, per level or with overrides | ❌ (flatten a uniform tree explicitly) | ❌ | — |
| Changing one decision with existing mechanisms (`dataclasses.replace` per field and per level, `Composed.replace`, per-piece overrides), stated contract (README "Changing one decision"); incompatible combinations reported, never adjusted | ✅ | — | — |
| Permutation as composition: pieces before the map (`compose(P, M)`), workers after it (`compose(M, Q)`) | ✅ | ⚠️ drawn flat | ✅ flat form |
| Refinement as an inner level of a leaf layout, equal to flat `refine` (owners, holders, regions, local coordinates) for layouts both accept: compatible endpoints, the refinement valid in every parent piece, no stacked parents, no overrides, no named-source inner map for `nest` | ✅ | — | — |
| A `Layout` owns its `overrides` container (copied when built, so no external aliasing; children shared; the dict stays mutable; no full immutability) | ✅ | — | — |
| Coarsen, translate, reshape | ❌ | ❌ | ❌ |
| Automatic rewriting of dependent layouts | ❌ by design (D10) | — | — |
| Planning requests across a tree | ❌ (flat views; `tree.flatten()` explicitly) | ❌ | ❌ |
| An inner layout across a PE's whole stack of pieces | ⚠️ write the owner map by hand | ✅ | ✅ |
| Several tensors assigned together (whole tensors as pieces) | ❌ | ❌ | ❌ |
| Layout inside one PE (tiling, swizzle) | ❌ | ❌ | ❌ |

## 5. Transitions

| Feature | Core | Explorer | AIR |
|---|---|---|---|
| Storage layout vs compute layout of one tensor (with the move between them) | ❌ | ❌ | ❌ |
| `plan_redistribution` between two views | ❌ | ❌ | ❌ |
| "No movement needed" detection | ❌ | ❌ | ❌ |
| `redistribute` executor | ❌ | ❌ | ❌ |

## 6. Compute side

| Feature | Core | Explorer | AIR |
|---|---|---|---|
| Requests given explicitly (`plan(pe, request)`) | ✅ | ✅ | ✅ |
| Requests inferred from a computation's accesses: identity and constant offsets, `boundary="clip"`, equal iteration and data shapes (`access_plans`, existing `plan`) | ✅ | ❌ | ❌ |
| Output ownership independent of compute assignment (`output_plans`: plans on the compute view per owned region) | ✅ unreplicated outputs | ❌ | ❌ |
| Affine or transposed accesses, periodic boundary, iteration domain ≠ data domain | ❌ | ❌ | ❌ |
| Replicated computation, replicated outputs (replica consistency) | ❌ refused | — | — |
| Pending-reduction state ("holds a partial sum") | ❌ | ❌ | ❌ |
| All-reduce, all-to-all | ⏸ | ⏸ | ⏸ |

## 7. Compiler integration

| Feature | Status |
|---|---|
| Python spec and `#dist.layout` text (`to_attr`) | ✅ |
| Parser for the `#dist.layout` text | ❌ |
| Native MLIR attribute and `dist.bind` op | ❌ |
| MPI → AIR rank-split pass consuming layouts | ❌ |

## 8. Verification and tooling

| Feature | Status |
|---|---|
| Unit tests and seeded combination suite with independent oracles | ✅ |
| Runs against real `air.api` | ✅ |
| Interactive explorer, kept equal to Python by a browser test | ✅ |
| `viz.visualize`: any bound flat or tree views, supplied plans, placement problems and diagnostics drawn from Python-resolved facts, checked against the library in a browser; sampled picture, collapsed cards (> 4,096 pieces or workers) and a summarised tree panel (> 256 leaf paths) | ✅ |
| Public JSON import / export of the visualization document | ❌ |
| `visualize` of tensors of rank above 2, replicated subtrees, interior tree paths, linked trees | ❌ |
| Soak mode (many more seeds on demand) | ❌ |
| Compiled through to an NPU binary | ❌ |
| Run on NPU hardware | ❌ |

## 9. Experimental demonstrations (not library features)

Code under `docs/unified_layout/`, built from existing library calls. There is no stable API, and a ✅ here does not change any row above. Details and limits: [`unified_layout/EXPERIMENTS.md`](unified_layout/EXPERIMENTS.md).

| Demonstration | Python | Explorer | AIR |
|---|---|---|---|
| PE array cut into a segment → herd tree | ✅ | ✅ | ⚠️ herd pins only, accepted by a placement pass |
| Placement changed with data cuts fixed (Phase 1, `C = 2A + 1`) | ✅ | ✅ | ⚠️ module built and checked as text, not executed |
| Compute assignment as a `bind` of the iteration space | ✅ | ✅ | ❌ |
| 5-point stencil: communication from offsets and `plan` | ✅ | ✅ | ❌ (library `halo_load` covers owner-computes halos separately) |
