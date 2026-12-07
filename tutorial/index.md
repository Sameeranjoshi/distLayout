# distlayout, one chapter at a time

**distlayout** describes how a tensor is cut into pieces and spread over a grid of workers. From that one description it answers questions such as: who owns an element, where that element sits in the owner's local buffer, what has to move when a computation reads its neighbours, and whether a placement on physical processing elements (PEs) is legal. It can also emit the data movement as MLIR-AIR code.

This tutorial builds the idea up one question at a time, on **one running example**. Each chapter is a runnable Python script and a page that explains it. The figures on every page are drawn from what the library computed, never by hand.

```mermaid
flowchart LR
    S["data source<br/>(existing buffer)"] --> B
    C["cut<br/>Decomposition"] --> B
    M["map<br/>pieces → workers"] --> B
    B(("bind")) --> V["DistributedView<br/>who owns what"]
    V --> P["plan<br/>what moves where"]
    V --> T["tree, placement<br/>checks"]
    P --> A["AIR<br/>load / store"]
```

## The running example

One step of **heat diffusion on a 12×8 plate** of temperatures `A`, the five-point stencil

```text
B[i, j] = A[i, j] + A[i-1, j] + A[i+1, j] + A[i, j-1] + A[i, j+1]      (zero outside the plate)
```

computed by **8 logical workers** arranged as a 4×2 grid. The workers are finally placed on an array of physical PEs.

```text
   the plate A: 12 rows (i) x 8 columns (j)       8 workers, Grid(shape=(4, 2))
          j → 0 1 2 3 | 4 5 6 7
   i  0..2    [  00  ] [  01  ]                    00  01
   ↓  3..5    [  10  ] [  11  ]                    10  11
      6..8    [  20  ] [  21  ]                    20  21
      9..11   [  30  ] [  31  ]                    30  31

   each worker owns one 3x4 block; worker 10 owns rows 3..5, columns 0..3
```

Every chapter asks one question that a program for a spatial accelerator has to answer about this plate.

## The chapters, in order

<div class="chapter-table" markdown>

| # | Chapter | The question it answers | Library pieces |
|---|---|---|---|
| 1 | [The plate](01_plate/index.md) | What are the coordinates? | `Domain`, `Box`, `IndexSet`, `linearize`, C / F / any order |
| 2 | [Cutting it](02_cuts/index.md) | What are the pieces? | `Block`, `UnevenBlock`, `partition_of`, `local_index`, `partition_domain` |
| 3 | [Handing out pieces](03_maps/index.md) | Who gets which piece? | `Grid`, `Map`, replication, `OwnerMap`, `cyclic` / `skew`, `TableMap` |
| 4 | [Attaching to data](04_bind/index.md) | Who owns `A[5, 2]`, and where is it locally? | `Layout`, `bind`, `DistributedView` queries, `to_attr` |
| 5 | [What has to move](05_plan/index.md) | Which neighbour values does a worker need? | `plan`, `Transfer`, halo boxes |
| 6 | [Chaining decisions](06_compose/index.md) | How do I change one step of a mapping and keep the rest? | `compose`, `.on`, `preimage`, `inverse` |
| 7 | [Two levels](07_hierarchy/index.md) | How does an L2 piece split again into L1 pieces? | `Layout(inner=)`, `bind_tree`, `TreeView`, `fit` |
| 8 | [Is the placement legal?](08_placement/index.md) | Do two workers overlap, or a PE sit idle? | `placement_problems`, `check_placement` |
| 9 | [Changing one decision](09_transform/index.md) | What can I swap safely, and what is refused? | `replace`, `refine`, permutations |
| 10 | [Data, compute, output](10_access/index.md) | What does the stencil actually need? | `shared_workers`, `access_plans`, `output_plans` |
| 11 | [The whole picture](11_final/index.md) | The final example, assembled | everything above, in one picture |

</div>

### Extensions

Optional, read in any order once you have read what they need.

| Chapter | What it adds | Needs |
|---|---|---|
| [E1 · Generating AIR](e1_air/index.md) | The data movement as an MLIR-AIR module | chapters 4, 5; the MLIR-AIR Python package (recorded output without it) |
| [E2 · An irregular mesh](e2_irregular/index.md) | The same plate treated as a graph: owner arrays, ghosts, `spmv` | chapters 3, 5 |

## API reference

The [API reference](api/index.md) lists every public name by topic, read from the code: signatures, types and descriptions. Each name says whether you call it, receive it from another call, or rarely meet it at all. Each chapter page also ends with the part of the API it introduced.

## Quick start

From the repository root:

```bash
python3 tutorial/01_plate/run.py              # run one chapter: prints and checks its results
python3 tutorial/01_plate/run.py /tmp/figs    # ... and writes its figures to /tmp/figs

pip install -e ".[tutorial]"                  # MkDocs, Material, mkdocstrings: only to build this site
python3 tutorial/build.py                     # run every chapter, build tutorial/_build/site
python3 tutorial/build.py --serve             # live preview at http://127.0.0.1:8000
python3 -m pytest -q tutorial                 # every chapter runs and passes its checks
```

Chapter scripts need only Python 3.10+ and this repository. No GPU, NPU or AIR installation is needed, except for the real-AIR path of E1.

## What is real, what is not

- **Implemented** means listed ✅ in [`docs/FEATURES.md`](https://github.com/Sameeranjoshi/distLayout/blob/main/docs/FEATURES.md). Every chapter uses only the library (`distlayout/`).
- When a chapter reaches something the library does not do, it shows the library's **refusal**: an error that says what is missing. Unsupported input is never silently degraded.
- Experiments under `docs/unified_layout/` (spatial placement prototypes, the stencil and three-maps studies) are **not** library code. Chapter 11 points to them, labelled as experimental.
- Nothing here has been compiled for, or run on, an NPU.
