# Three independent mappings: data, computation, placement

> **Status: Experimental evidence** (commit `e12061d`). A feasibility experiment, not the current or future public API. Its proposals are not active TODOs. One claim is corrected in the erratum at the end. Index: [`EXPERIMENTS.md`](EXPERIMENTS.md).

Feasibility question: can data ownership, computation assignment and physical placement be three independently configurable mappings over one shared logical execution space?

**Answer: yes, with the current primitives and no new subsystem.** Each mapping is one ordinary `bind`. The demo is `three_maps.py` (no AIR), with basic checks in `test_three_maps.py`.

```bash
python docs/unified_layout/three_maps.py
python -m pytest -q docs/unified_layout/test_three_maps.py
```

## How each mapping is expressed

The shared space is a worker grid, `WORKERS = Grid((4, 2))`: 8 logical workers. Program: `C[i, j] = 2 * A[i, j] + 1` on 8×4 data, 4×2 PEs.

| Mapping | From → to | Existing call | What is bound |
|---|---|---|---|
| Data | index (i, j) → owning worker | `bind(DataSource(None, (8, 4)), cut, map)` | the tensor |
| Compute | iteration (i, j) → executing worker | `bind(DataSource(None, (8, 4)), cut, map)` | the **iteration space**, treated as a tensor |
| Placement | worker → PE | `bind(DataSource(None, (4, 2)), cut, map)` | the **PE array**, treated as a tensor |

Computation assignment needs nothing new because an iteration space is an index space, and `bind` only ever cuts and maps an index space. `OwnerMap` covers the variants used here (shift, flip, row strips, interleave).

Logical locality is also already there: `data.plan(worker, compute.held_region(worker))` returns transfers flagged `local` or not. The demo cross-checks its own per-element count against this.

## Controlled comparisons

Output of the demo. Each row changes the named mapping(s) from the baseline.

| Changed | Data | Compute | Placement | Local | Remote | Hops | Max |
|---|---|---|---|---|---|---|---|
| baseline | blocks | owner computes | identity | 32 | 0 | 0 | 0 |
| placement | blocks | owner computes | reverse x | 32 | 0 | 0 | 0 |
| placement | blocks | owner computes | interleave | 32 | 0 | 0 | 0 |
| compute | blocks | shifted by one | identity | 0 | 32 | 48 | 3 |
| compute | blocks | row strips | identity | 4 | 28 | 48 | 3 |
| data | blocks, x flip | blocks | identity | 0 | 32 | 64 | 3 |
| data + compute | blocks, x flip | owner computes | identity | 32 | 0 | 0 | 0 |
| compute + place | blocks | shifted by one | reverse x | 0 | 32 | 48 | 3 |
| compute + place | blocks | shifted by one | interleave | 0 | 32 | 64 | 3 |
| all three | blocks, x flip | row strips | interleave | 4 | 28 | 64 | 4 |

- **Local / remote** counts iterations whose data sits on the executing worker. It depends on data and compute only.
- **Hops** is the PE-grid Manhattan distance from the executing PE to the owning PE, summed over iterations. It is a layout proxy, not a measurement.

What the rows show:

- **Placement alone never changes locality.** It changes distance only when something is remote (48 → 64 with interleave).
- **"Owner computes" is not a special mode.** It reuses the data mapping as the compute mapping (rows 1 and 7). `blocks` is the same cut held fixed while the data moves.
- **The result is the same in every combination of the options.** The test replays the kernel with per-owner stores and gets `2*A + 1` every time.

## What is missing, exactly

Nothing blocks this demo. Three concepts are absent, and each would matter for the next step:

1. **No shared-space object.** The three binds agree on `Grid((4, 2))` only by convention. Nothing names the worker space or checks that the three views use the same one. `Grid` stands for both "logical workers" and "PEs".
2. **No access relation.** Iteration (i, j) touching `A[i, j]` is hard-coded as identity. A stencil or matmul needs "iteration → data indices" as a (quasi-affine) map. `plan` takes a `Box`, so a shifted box works for a stencil, but there is no object for the relation.
3. **No worker → PE direction.** A bound view answers PE → worker. The demo inverts it by enumeration (`pe_of`). `solve` gives a closed form only for some maps.

Also not addressed: replication, uneven cuts, more than one PE per worker, compute maps over a different iteration shape than the data, and any cost beyond hop count.

## Smallest explorer extension (proposal)

**Since built** as its own tab, **Data · compute · placement** (`../explorer.html#maps`), and extended to the stencil; see `STENCIL_EXPERIMENT.md`. The original proposal follows.

Add the compute mapping to the existing **Spatial layout (AIR)** tab. It reuses that tab's `compute(cfg)`, `grid(...)` drawer, `STEPS` list and click selection.

| Change | Size |
|---|---|
| One more dropdown, "Compute", next to the two placement ones (owner computes / shifted by one) | 1 control |
| `compute(cfg)` gives each herd a `runs` region alongside its `data` region | ~5 lines |
| A fourth picture, "Compute: who runs each iteration", coloured by executing herd, using the same `grid(...)` call | ~4 lines |
| Cells whose executor is not the owner get a red outline (the existing `--comm` colour) | ~2 lines |
| Clicking a herd highlights the data it owns, the iterations it runs and the PEs it sits on; the line under the pictures adds "local n, remote m, hops h" | ~6 lines |
| A new example group, "6. Compute assignment": owner computes, shifted, shifted + interleaved placement | 3 `STEPS` entries |

`test_explorer.py` would compare the new counts with `three_maps.report`.

## Recommendation

Keep three binds. Do not add a compute-assignment subsystem. The smallest useful library addition is a thin object that holds the three views over one named worker grid and offers the join (`locality`, `pe_of`). Add the access relation when the first non-identity kernel (a stencil) is tried.

## Erratum (2026-12-03)

Item 3 under "What is missing", **"No worker → PE direction", is wrong as stated.** A bound placement view already answers it: `place.held_region(worker)` returns the PE box that the worker occupies (for example, with "reverse x", worker `(0, 0)` gives `[3:4, 0:1)`). `three_maps.pe_of` rebuilds that by enumeration. What is true is narrower: this query enumerates, and a closed form (`backends.schedule.solve`) exists only for some maps.
