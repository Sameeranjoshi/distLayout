# Stencil experiment: three mappings plus an access pattern

> **Status: Experimental evidence** (commit `cf1714c`). A feasibility experiment, not the current or future public API. "Hypothetical" items are not active TODOs. Index: [`EXPERIMENTS.md`](EXPERIMENTS.md).

**Question.** Do the three independent mappings from `THREE_MAPS.md` (data, compute, placement) still compose when an iteration reads its neighbours, not only its own element?

**Short answer.** Yes, for this stencil. The mappings are reused unchanged. The only new information is the access pattern, a list of five offsets. Logical communication can be derived with the existing `plan`, by requesting each compute box shifted by every offset. Physical distance needs one extra join with the placement mapping.

| File | Contents |
|---|---|
| `stencil.py` | The experiment: `report`, the `plan_report` cross-check, a distributed `run`, the NumPy `reference` |
| `test_stencil.py` | NumPy reference, `plan` agreement, valid mappings, hand-checked counts |
| `three_maps.py` | The shared mappings. Changed here: "owner computes" now follows the data mapping, there is a fixed `blocks` compute mapping, and a `row strips` data decomposition was added |
| `../explorer.html#maps` | **Data · compute · placement** tab: seven guided examples, a program selector, linked selection |

```bash
python docs/unified_layout/stencil.py
python -m pytest -q docs/unified_layout/test_stencil.py
```

## Setup

```
B[i, j] = A[i, j] + A[i-1, j] + A[i+1, j] + A[i, j-1] + A[i, j+1]
```

- **Domain and workers.** The domain is 8×4. There are 8 logical workers (`Grid((4, 2))`) and 4×2 PEs, one worker per PE.
- **Boundary: zero padding.** A neighbour outside the domain reads 0. It has no owner, so it is not counted as an access. That leaves 136 in-domain reads, 160 minus 24 on the boundary.
- **Output.** The worker that computes B[i, j] writes it. The experiment counts **reads of A** only.

## How the accesses were represented (B2)

| Option | Used? | How |
|---|---|---|
| Existing `Box` requests | yes | One compute box from `compute.held_regions(w)` is one request |
| Shifts of iteration regions | yes | `box.shift(offset).intersect(Box.full(shape))`: the clip is the zero-padding policy |
| Existing `plan` | yes | `data.plan(w, shifted_box).transfers` marks each piece `local` or gives its `src_pe` |
| A list of offsets | yes | `OFFSETS["stencil"] = [(0,0), (-1,0), (1,0), (0,-1), (0,1)]`. This is the only new structure |

`plan_report` (shifted boxes through `plan`) and `report` (element by element) agree on local reads, remote reads and unique remote elements. They agree for every data × compute choice, for both programs.

## Composition (B3)

For each iteration, the experiment combines the mappings in six steps:

1. The compute map gives the executing worker.
2. `OFFSETS` gives the five elements read.
3. The data map gives each element's owner.
4. The read is local when the owner is the executor, and remote otherwise.
5. The placement map gives the PE of the executor and of each owner.
6. The PE distance is the Manhattan distance between those two PEs.

Four quantities are kept apart:

| Quantity | Meaning | Needs placement? |
|---|---|---|
| Remote reads | Every read whose owner is another worker, counted once per read | no |
| Unique remote elements | Distinct remote elements per worker, summed: the halo a real transfer would move once | no |
| Worker pairs | (owner, reader) pairs that exchange at least one element | no |
| Hops / halo hops | PE Manhattan distance, summed per remote read / per unique element | **yes** |

Hops are a layout proxy. There is no routing, contention or latency model.

## Controlled comparisons (B4)

Output of `stencil.py`. Each experiment changes one mapping.

**Experiment 1: change compute.** Data is blocks and placement is identity.

| Compute | Local | Remote | Unique | Pairs | Hops | Max | Halo hops |
|---|---|---|---|---|---|---|---|
| owner computes | 96 | 40 | 40 | 20 | 40 | 1 | 40 |
| shifted by one | 12 | 124 | 60 | 22 | 208 | 4 | 112 |

Moving computation away from its data makes most reads remote (40 → 124). The halo only grows from 40 to 60 unique elements, because many reads hit the same few elements. Counting reads and counting transfers give very different pictures.

**Experiment 2: change placement.** Data is blocks and compute is owner computes.

| Placement | Local | Remote | Unique | Pairs | Hops | Max | Halo hops |
|---|---|---|---|---|---|---|---|
| identity | 96 | 40 | 40 | 20 | 40 | 1 | 40 |
| interleave | 96 | 40 | 40 | 20 | 56 | 2 | 56 |

Placement changes only the distance. Every logical number is identical. The tests check this for every data × compute choice.

**Experiment 3: change data decomposition.** Compute is fixed blocks and placement is identity.

| Data | Local | Remote | Unique | Pairs | Hops | Max | Halo hops |
|---|---|---|---|---|---|---|---|
| blocks (2×2 per worker) | 96 | 40 | 40 | 20 | 40 | 1 | 40 |
| row strips (1 row per worker) | 56 | 80 | 48 | 20 | 92 | 2 | 60 |

This mixes two effects: different boundaries, and data no longer aligned with compute. To separate them, let compute follow the data (owner computes):

| Data, owner computes | Local | Remote | Unique | Pairs | Hops | Max | Halo hops |
|---|---|---|---|---|---|---|---|
| blocks | 96 | 40 | 40 | 20 | 40 | 1 | 40 |
| row strips | 80 | 56 | 56 | 14 | 80 | 2 | 80 |

Row strips need **more** remote elements (56 against 40) but **fewer** partners (14 pairs against 20). Which decomposition is better depends on whether volume or message count dominates. The layouts provide both numbers; they cannot choose between them.

## Correctness (B5)

- **Result.** Every program × data × compute combination gives exactly the NumPy result. `run` keeps A in per-owner stores, and each worker computes only its own iterations by fetching from the owners.
- **Validity.** `validate()` passes on every data, compute and placement view: each element, iteration and PE has exactly one owner. Every placement puts one worker on each PE.
- **Hand-checked counts.** These hold: 136 reads; 40 remote reads for 2×2 owner-computes blocks; 56 remote reads and 14 pairs for row strips.
- **Explorer.** `test_explorer.py` compares the tab's numbers with `report` for all 72 configurations it offers. It also runs the Python the tab shows, and checks that its owners and its `remote` count match.

## Interpretation (Part D)

1. **Did the vocabulary suffice?** Yes, for all three domains. The tensor, the iteration space and the PE array are each `bind(DataSource, Decomposition, Map/OwnerMap)` over one `Grid`. The caveat from `THREE_MAPS.md` remains: the three only share that grid by convention.
2. **What was genuinely reused?** `Block`, `Decomposition`, `Map`, `OwnerMap`, `bind`, `primary_owner`, `held_regions`, `validate`, `Box.shift` / `intersect`, and `plan` with its `Transfer.local` / `src_pe`. New code: the offset list, `pe_of` (inverting placement), and the join that adds distance and pairs (about 40 lines, outside the library).
3. **What extra information did the stencil need?** The access pattern (five constant offsets) and a boundary policy. Neither is a property of any mapping, and both had to be stated separately.
4. **Can communication be derived?** The logical part can, from the data and compute layouts plus the offsets, using `plan`. The physical part (distances) needs the placement as well. Pairs and unique elements need a union over requests that `plan` does not do itself.
5. **What affects logical communication?** The data mapping, the compute mapping and the access pattern. The boundary policy also changes the counts.
6. **What affects only physical distance?** Placement, and nothing else.
7. **What would layout-driven optimization need?**
   - A cost model beyond Manhattan hops.
   - A named shared worker space.
   - The access pattern as a first-class object.
   - A search over mappings. For example, choose placement to minimise halo hops given data and compute, or choose compute to minimise volume.
   - Merging of `plan` transfers into DMA-sized rectangles.
8. **Was there a fundamental limitation?** Not for affine, constant-offset accesses. Three things could become fundamental:
   - **"Local" is defined at one level only** (the logical worker). With several workers on one PE, or a herd/segment hierarchy, locality depends on the level, and the current join cannot say that.
   - **There is no notion of time.** The layouts say what must move, not when. Overlap, ordering and buffer capacity are outside the model.
   - **Non-box accesses do not fit.** Indirect accesses (`A[idx[i]]`) cannot be shifted boxes. They belong to the irregular module (`inspect`), which is a different path.

## Demonstrated vs hypothetical

| Demonstrated (here, with tests) | Hypothetical (not tried) |
|---|---|
| Data, compute and placement are three separate `bind`s over one worker grid | The same composition on real AIR herds, or on hardware |
| Changing one mapping leaves the others' views unchanged | Accesses that are not constant offsets (matmul, transpose, indirect) |
| A stencil needs only an offset list; `plan` with shifted boxes derives local and remote reads and the unique halo | Hop counts tracking real latency or bandwidth |
| Placement changes distance and never logical communication | Choosing a mapping automatically from these numbers |
| The result equals NumPy for every combination tried | Several workers per PE; hierarchy-aware locality |
| The explorer's numbers equal the Python experiment's | Time, overlap and buffer capacity |

## Later note (2026-12-03)

The experiment does not use, and does not mention, the library's existing owner-computes halo support: `backends.air.halo_load`, `store_owned` and `copy_kernel(halo=...)` already emit that data movement, reading neighbours from the shared L2 buffer.
