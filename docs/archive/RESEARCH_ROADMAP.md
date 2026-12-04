# distLayout: Composable Layouts for Distributed and Spatial Execution

> **Status: Superseded planning.** Kept unchanged as a record of the 2026-12-02 research plan (baseline `883d33b`). Its schedule, "do next" list and status table are not active instructions.
> Its hypotheses and experiment designs remain useful background. What exists today: [`docs/FEATURES.md`](../FEATURES.md). What has been shown: [`docs/unified_layout/EXPERIMENTS.md`](../unified_layout/EXPERIMENTS.md).

**Research vision, technical design, and eight-week experimental roadmap**  
**Status:** Living research document, v0.1 · December 2, 2026  
**Baseline:** [`883d33b`](https://github.com/Sameeranjoshi/distLayout/commit/883d33b459a92a5b2a49ce8a212d4aa3303c334d)  
**Suggested repository location:** `docs/unified_layout/RESEARCH_ROADMAP.md`

> **Core idea:** Describe how domains are decomposed and mapped, independently of what those domains represent. Compose data, computation, and spatial layouts to derive executable mappings rather than repeatedly encoding their relationships in application code and compiler passes.

This document is a research contract, not a promise of results. It records the grand vision, the smallest useful tool, a controlled sequence of experiments, and the evidence required to turn the idea into a paper. The architecture should evolve when experiments contradict it. A simpler solution that survives the experiments is preferable to a larger system that does not.

## 1. The idea in one minute

A tensor can be divided into blocks and those blocks assigned to workers. A physical array of processing elements (PEs) can also be divided into rectangles and those rectangles assigned to logical execution instances. A computation's iteration space can similarly be divided and assigned to workers.

These are different semantic problems, but they share two mathematical operations: **decomposition** and **mapping**. They also share the need to compose mappings, recover local and global coordinates, and change one mapping without reconstructing unrelated ones.

The long-term goal is to make distLayout a small, reusable language and library for expressing these relationships. It should let a programmer describe a layout, inspect it, transform it, and materialize it in a compiler. MLIR-AIR is the first integration and the design driver, not a dependency of the mathematical core.

```mermaid
flowchart TB
    D[Data domain] --> C[Decompose and map]
    I[Iteration domain] --> C
    P[Physical resource domain] --> C
    C --> L[Composable layout representation]
    L --> Q[Query and verify]
    L --> T[Transform and compare]
    L --> A[Materialize through AIR Python]
    A --> B[Existing compiler and backend]
```

*Figure 1. One vocabulary for multiple domains; distinct semantics are preserved at the consumers.*

The simplest demonstration should fit on one page: use a block decomposition on a data domain, use the same primitive on a spatial resource domain, and show that the resulting layouts can drive an existing AIR program. A user should understand that example before encountering rank splitting, communication inference, optimization, or a new IR representation.

### Design philosophy

- **Small surface, deep semantics.** A few predictable primitives are more valuable than a large collection of special-purpose operations.
- **Independent core, real consumer.** Develop the generic minimum and its AIR adapter together; do not design an abstract framework in isolation.
- **Reuse before invention.** Extend distLayout's existing primitives and use existing layout algebras or compiler utilities when they suffice.
- **Explicit meaning.** Shape, enumeration, ownership, placement, and execution are not interchangeable.
- **Progressive disclosure.** A basic layout should work without knowledge of MLIR, affine maps, or hardware routing. Advanced users can inspect the derived representations.
- **Evidence before generalization.** A new primitive must solve a demonstrated problem or remove a concrete restriction. A new dialect is not a prerequisite for this project.

## 2. Motivation and research problem

Spatial accelerators expose physical execution resources and explicit data movement. A compiler targeting such hardware must decide how to partition work, distribute data, place execution instances, and connect communication endpoints. A single decision can affect several compiler representations: moving a logical rank changes its physical location and may change routing, but it should not silently change that rank's logical identity or data ownership.

The current AIR audit identifies separate mechanisms for herd placement, MPI placement, rank splitting, and segment flattening. Several derive coordinates using fixed offsets or mixed-radix arithmetic. This is not evidence that arithmetic itself is a problem: generated programs still need indexing. The concern is that the relationships behind those expressions are often implicit or represented separately, which makes transformations difficult to compose and validate.

Existing layout algebras can represent many of the coordinate mappings. The research question is whether a shared layout vocabulary, combined with domain-specific invariants and compiler integration, makes distributed and spatial program transformations easier to express and reason about.

**Primary research question:** Can composable decomposition and mapping abstractions provide a reusable representation of data ownership, computation assignment, and hierarchical spatial placement, such that a compiler can change layouts while preserving program semantics and expose useful optimization choices?

**Initial, falsifiable hypothesis:** For static, regular distributed computations, separating logical ownership and enumeration from physical placement allows a common layout representation to generate correct AIR programs across alternative mappings, with less layout-specific application and transformation code than direct AIR Python implementations.

**Secondary hypothesis:** Composing data-access, ownership, and placement mappings enables a compiler to derive communication requirements and explore placement choices that reduce communication cost relative to fixed placement. This requires experiments; no performance gain is assumed.

### The distinction that matters

We are not claiming that block decomposition, hierarchical layouts, affine maps, or layout algebra are new. We are testing whether they can be reused across *semantic domains* and connected to actual compiler transformations in a way that is useful, verifiable, and simple to adopt. The baseline audit establishes an engineering gap in a particular AIR fork; it does not establish a field-wide research gap.

## 3. Starting point: what exists today

The pinned [investigation report](https://github.com/Sameeranjoshi/distLayout/blob/883d33b459a92a5b2a49ce8a212d4aa3303c334d/docs/unified_layout/REPORT.md), its [prototype](https://github.com/Sameeranjoshi/distLayout/blob/883d33b459a92a5b2a49ce8a212d4aa3303c334d/docs/unified_layout/spatial_proto.py), [tests](https://github.com/Sameeranjoshi/distLayout/blob/883d33b459a92a5b2a49ce8a212d4aa3303c334d/docs/unified_layout/test_spatial_proto.py), and [AIR emitter](https://github.com/Sameeranjoshi/distLayout/blob/883d33b459a92a5b2a49ce8a212d4aa3303c334d/docs/unified_layout/air_emit.py) are the initial evidence. Preserve this revision as the experimental starting point.

| Evidence | Current status |
|---|---|
| Existing distLayout cuts, maps, and tree queries reused for spatial resources | Prototype exists; 15 tests reported passing |
| 12 x 8 fabric, four segments, six herds per segment | Exhaustive 96-PE oracle checks reported for identity and tested permutations |
| AIR Python generation of 24 pinned herds | Module generated; fork's fabric placement pass reported accepting the positions |
| Physical placement changes with fixed decomposition | Tested in Python; swapped AIR variant generated |
| Semantics-preserving execution of those variants | Not established by this prototype |
| Joint data, computation, and spatial mapping | Not demonstrated |
| Performance, cross-backend portability, research novelty | Not established |

The report is an important negative result as well: no new layout primitive was needed to express the regular spatial example. The starting point is therefore to consolidate and test existing machinery, not to write another layout system.

### Constraints discovered by the audits

The earlier AIR source audit (provided separately, fork `spatialair`, commit `821dcbd7` with local changes) reports absolute herd placement offsets, backend-dependent segment unrolling, and a flattening pass limited to one herd per segment. The distLayout report confirms that its multi-herd example cannot use that flattening pass unchanged. AIE/GPU execution was not demonstrated. The earlier separate SpaDA audit did execute a regular flattened layout, but that is not an execution result for the distLayout multi-herd emitter.

Existing distLayout representations also assume full coverage in relevant cases; spatial allocation needs different rules for replication, holes, and exclusive resources. Multidimensional table maps, non-affine permutations, explicit rank enumeration, and interior-node region queries require investigation. The existing solver can fall back to guarded enumeration for some inverse mappings; this is correct only where verified and may be expensive if emitted as runtime code.

The prototype computes partition counts from integer division. Before treating it as a public spatial API, explicitly reject or define non-divisible and inconsistent shapes; otherwise requested and actual footprints can differ. Its generated sample writes through shared buffers and should be treated as a structural placement test, not a race-free application example.

**Evidence convention throughout this document:** results above are reported by the committed experiments or earlier audit, not independently rerun here. All later experiments and expected capabilities are proposed.

## 4. The smallest useful abstraction

### 4.1 Existing vocabulary first

| Concept | Current building block | Meaning |
|---|---|---|
| Domain and region | `DataSource`, `Box`, `IndexSet` | Indexed objects and subregions |
| Decomposition | `Block`, `UnevenBlock`, `Decomposition` | Partition a domain |
| Mapping | `Grid`, `Map`, `OwnerMap`, `TableMap` | Assign partitions to a target grid |
| Hierarchy | `Layout`, `bind_tree`, `TreeView` | Compose local decompositions and mappings |
| Query | Ownership, local/global index, region, flatten | Recover relationships without caller-side arithmetic |
| Inversion | `solve` | Find pieces assigned to an owner |

This is the vocabulary reported at the pinned revision. Do not introduce equivalent classes under new names merely to make the spatial API look different. The semantic layers may add a domain-neutral source wrapper, typed mappings, resource rules, and clearer queries, but only where they remove a specific restriction.

### 4.2 Running example: 96 PEs

Take a 12 x 8 physical fabric. Divide it into a 2 x 2 grid of segments, each with a 6 x 4 footprint. Divide each segment into a 3 x 2 grid of actual AIR herds, each with a 2 x 2 footprint. Four segments, 24 herds, 96 PEs.

```text
                 x = 0..5                x = 6..11
            +-------------------+-------------------+
 y = 0..3   | S0                | S2                |
            | H0  H2  H4        | H0  H2  H4        |
            | H1  H3  H5        | H1  H3  H5        |
            +-------------------+-------------------+
 y = 4..7   | S1                | S3                |
            | H0  H2  H4        | H0  H2  H4        |
            | H1  H3  H5        | H1  H3  H5        |
            +-------------------+-------------------+
              Each H is a 2 x 2 rectangle of PEs.
```

*Figure 2. Hierarchical resource decomposition with the baseline's last-axis-fastest enumeration. Herd IDs shown are local to each segment.*

The baseline already provides a convenient experimental entry point:

```python
# Existing feasibility helper, in docs/unified_layout/spatial_proto.py
layout = spatial_tree(array=(12, 8), seg=(6, 4), herd=(2, 2))
table = placement_table(layout)
```

The helper builds an ordinary `Layout` tree using `Block(axis, parts)`, `Map`, and `bind_tree`. No nested herd operation is required. The adapter materializes six separate herds for each segment using the same body if the application is SPMD. Different bodies can be considered later; they do not require new mathematical primitives.

For the default mapping, using `(sx, sy)` for segment coordinates, `(hx, hy)` for herd coordinates and `(px, py)` for PE coordinates within a herd:

```text
segment_rank     = 2*sx + sy
local_herd_rank  = 2*hx + hy
global_herd_rank = 6*segment_rank + local_herd_rank
local_pe_rank    = 2*px + py
logical_pe_rank  = 4*global_herd_rank + local_pe_rank
physical_x       = 6*sx + 2*hx + px
physical_y       = 4*sy + 2*hy + py
physical_rank    = 8*physical_x + physical_y
```

The last expression is one *chosen* enumeration of the physical grid, not a hardware ID convention. Rank ordering must be explicit. Earlier design sketches used X-fastest order; this document deliberately follows the baseline's Y-fastest order for consistency. The hierarchical rank and physical-grid rank are distinct.

For example, segment `(1,1)`, herd `(2,1)`, PE `(1,0)` has segment rank 3, local herd rank 5, global herd rank 23, logical PE rank 94, and physical coordinate `(11,6)` (physical-grid rank 94 happens to coincide here). Under a segment-column reversal, the logical identity is unchanged but the coordinate becomes `(5,6)` and the physical-grid rank becomes 46.

### 4.3 Placement is independent of decomposition

```text
Identity placement            Reverse segment columns
+----------+----------+       +----------+----------+
| S0       | S2       |       | S2       | S0       |
| 6 x 4    | 6 x 4    |       | 6 x 4    | 6 x 4    |
+----------+----------+  -->  +----------+----------+
| S1       | S3       |       | S3       | S1       |
| 6 x 4    | 6 x 4    |       | 6 x 4    | 6 x 4    |
+----------+----------+       +----------+----------+
```

*Figure 3. Change the placement mapping, not logical enumeration, the cut, or the algorithm. Routes and backend resource feasibility may still change.*

The user-facing API should make the mapping direction explicit. In the current spatial prototype an `OwnerMap` maps a physical block to its logical owner; logical-to-physical placement is its inverse. A future wrapper can present a forward placement operation, but should not silently reverse existing `OwnerMap` semantics.

### 4.4 Input, output, and a small user interface

The tool is a **Python library**. The input is a domain, a decomposition, a mapping, and optional hierarchy and constraints. The output is a queryable layout representation, not a generated application. It may be inspected, visualized, validated, composed, serialized, and passed to an adapter.

A candidate future interface (illustrative, not current API):

```python
layout = spatial_layout(
    shape=(12, 8),
    levels=[((2, 2), "segment"), ((3, 2), "herd")],
    order="last-axis-fastest",
)
layout.region((1, 1))                       # segment footprint
layout.region(((1, 1), (2, 1)))             # herd footprint
layout.global_index((1, 0), ((1, 1), (2, 1)))
layout.validate()
```

The exact public API should emerge from the first two experiments. The example is a design target for simplicity, not an instruction to implement a second tree representation. Keep the current primitive-level API available for precise control. For static placement the adapter can consume concrete origin tuples; symbolic expressions are needed when indices vary within generated code.

## 5. Grand vision: independent mappings that compose

A unified framework does not mean one giant object containing every decision. It means that compatible maps and relations share a vocabulary, and that their composition has a defined meaning.

```mermaid
flowchart LR
    D[Data indices D] -->|Ownership O| L[Logical execution domain L]
    C[Iteration indices C] -->|Assignment E| L
    C -->|Access A| D
    L -->|Placement P| R[Physical resource domain R]
    D -.->|Local indexing| M[Storage coordinates]
```

*Figure 4. Ownership, assignment, access, placement, and storage indexing are different relationships. Their composition relates an application to hardware.*

A logical domain may contain segment IDs, herd IDs, and worker coordinates. Owners at a coarser level can be related to workers via parent/child projections; the comparison below assumes that ownership and assignment have been expressed at compatible granularity.

| Mapping | Domain and result | Semantic rule |
|---|---|---|
| Decomposition | Index -> piece; piece -> region | Complete, disjoint partition for a regular cut |
| Data ownership `O` | Data index -> logical owner(s) | Replication and multiple pieces per owner may be valid |
| Compute assignment `E` | Iteration/task -> logical worker(s) | Dependences, reductions, and execution multiplicity matter |
| Spatial placement `P` | Logical worker -> physical coordinate/region | Bounds, containment, and exclusivity for concurrent allocation |
| Access `A` | Iteration -> accessed data indices | May be multivalued and direction-dependent |
| Local indexing | Index plus owner -> storage coordinate | Must respect allocation, origin, and local representation |

In the simple single-owner case, `P(O(d))` determines where the owner of data element `d` is placed, and `P(E(c))` determines where computation `c` executes. Actual storage location also requires the memory-level and allocation mapping; an owner is not necessarily a PE-local address. For a read of `A(c)`, compare the computation location with all valid copies of the datum, at the relevant memory level. A difference may induce a transfer, subject to residency, caching, coherence, and hardware semantics. The layout itself does not prove that a communication schedule is deadlock-free.

This separation also defines two transformation families:

1. **Placement-only:** change `P` while preserving logical identities, ownership and computation assignment. Regenerate coordinate-dependent lowering and revalidate resources and routes.
2. **Coupled:** change ownership and/or compute assignment, possibly together with placement. Derive the new access/transfer requirements and prove correctness for the supported transformation.

MPI rank splitting is a useful stress test for the second family. Giving each logical rank more PEs changes resource allocation; it does not automatically partition the rank's computation or its data. Preserve original MPI rank and communicator semantics, and introduce local workers only where a supported transformation has an explicit correctness argument. Treat rank splitting as an application of the framework, not its defining use case.

## 6. Architecture and integration strategy

```mermaid
flowchart TB
    subgraph Core[Independent distLayout core]
        D[Domains and regions] --> K[Decomposition]
        K --> M[Maps and hierarchical composition]
        M --> Q[Queries and validation primitives]
    end
    LG[Optional LEGO or other algebra] -.-> M
    Q --> Data[Data semantics]
    Q --> Spatial[Spatial semantics]
    Q --> Compute[Compute semantics - proposed]
    Data --> AIR[AIR adapter]
    Spatial --> AIR
    Compute -.-> AIR
    AIR --> PY[Existing air.api Python DSL]
    PY --> IR[MLIR-AIR]
    IR --> B[SpaDA and supported backend]
    Q -.-> Other[Other consumer - future validation]
```

*Figure 5. A reusable core with domain-specific semantics and adapters. Dotted edges denote optional or future integrations, not implemented capabilities.*

The existing `distlayout/backends/air.py` already emits operations through `air.api` and works with `IndexExpr` for index arithmetic. The experimental `air_emit.py` builds launches, segments and herds with `at=` placement. Extend these paths rather than replacing them. An AIR adapter understands segment and herd names, memory scopes, placement attributes and backend restrictions; the mathematical core must remain usable without importing AIR.

**First implementation strategy:** generate existing AIR constructs from Python. Inspect emitted IR as an experimental artifact; do not initially change the AIR dialect or write textual MLIR generators. The [AIR Python example](https://xilinx.github.io/mlir-air/dev/#a-simple-air-program) is a suitable model for the kernel-facing interface. Where the high-level DSL cannot express a necessary segment attribute, either defer that capability or isolate a lower-level binding in the adapter. Do not claim that the high-level API supports every desired layout.

### Role of LEGO and affine expressions

[LEGO](https://github.com/tavakkoliamirmohammad/LEGO) is relevant for hierarchical coordinate layout and algebraic transformations. It is not a substitute for data ownership relations or hardware placement legality. The prior AIR audit reports actual LEGO package tests for regular layouts and failures in some generalized inverses; the distLayout audit used a transliteration for its comparison, not a new LEGO execution. These are distinct experiments.

Keep LEGO optional. distLayout already has expressions for constant-coefficient arithmetic, division and remainder, and existing AIR code consumes affine forms. Test equivalence with LEGO for their overlapping domain before adopting a dependency. MLIR `AffineMap` is one possible lowering representation, not the semantic definition of a layout. Static table maps can be evaluated during Python generation; arbitrary maps need not be representable as one affine expression. Reject unsupported dynamic lowerings explicitly instead of silently generating expensive or incorrect code.

### What belongs where

| Layer | Responsibility | Does not own |
|---|---|---|
| Core | Cuts, maps, composition, index/region queries | AIR operations or hardware scheduling |
| Data semantics | Owners, replicas, local storage, requests | Physical routing policy |
| Spatial semantics | Footprints, placement direction, capacity/exclusivity rules | Computation parallelization |
| Compute semantics | Iteration assignment and supported transformations | Arbitrary dependence analysis in v0 |
| AIR adapter | Materialize supported mappings with Python API; diagnose target limits | A second layout algebra |
| Backend | Execution, transport, scheduling and hardware legality | Redefining logical identities |

## 7. Controlled research scope

The two-month target is not the entire vision. A strong result would be a compact representation with a useful programming interface, a working integration, and experiments that isolate its benefits.

**Required scope (paper candidate):** static rectangular domains; regular cuts; two levels of spatial hierarchy; deterministic logical enumeration; identity and selected bijective permutations; an AIR Python consumer; disjoint output ownership; one communication-sensitive application; one controlled data/placement composition experiment.

**Conditional scope:** rank splitting on one already-understood kernel, holes or offsets if needed, table permutations, a bounded placement search, and a second adapter or independent consumer. Add these only if the required scope is stable.

**Explicitly defer:** arbitrary recursive AIR execution semantics, general MPI conversion, dynamic or sparse placement, complete routing/scheduling, a new MLIR dialect, and universal automatic optimization. These remain long-term directions, not eight-week obligations.

## 8. Experiments: what would make this a paper?

Use experiments to test claims, not to accumulate features. Every experiment records input layouts, reference implementation, oracle, output artifacts, target configuration and failure reason. Start small enough for exhaustive verification before scaling.

| ID | Research question and experiment | Baseline / control | Evidence and completion criterion |
|---|---|---|---|
| E0 | Can the reported baseline be reproduced? Run committed tests; regenerate and inspect identity/swapped AIR. | Pinned revision | Reproduce all available checks; record exact environment and differences. |
| E1 | Does the same core express data cuts and physical cuts? Use identical core calls on a tensor and a PE domain; vary shape and levels. | Independent integer/box oracle; existing data tests | Exhaustive forward/inverse and footprint checks, no duplicate cut implementation, no AIR dependency in core. |
| E2 | Does placement change preserve logical execution? Build elementwise add or ID-tagged copy with nonoverlapping logical outputs; change segment and herd placement independently and together. | Handwritten AIR Python with equivalent physical positions; identity layout | Exact integer results or appropriate float tolerance; identical logical outputs across permutations; physical origins read back and checked. No kernel-body edit. |
| E3 | Does composition preserve communication semantics? Use a 1-D/2-D neighbor exchange or stencil, including transfers crossing herd and segment boundaries. | Explicit logical neighbor graph and manually emitted channels/DMA; host reference | Match logical edge/payload multiset and output; reject unsupported routes; regenerate physical endpoints correctly. |
| E4 | Can data and computation layouts be composed? Compare aligned and intentionally misaligned ownership/assignment with a simple redistribution or halo. | Manual transfer plan; independent access-set enumeration | Correct required transfers under stated residency model; execution if supported, otherwise label plan-only. Demonstrate that layout changes alter derived transfer requirements. |
| E5 | Is the abstraction useful to a programmer? Implement the same layout variants using direct AIR Python and distLayout-driven AIR Python. | Idiomatic, parameterized manual implementation, not artificially repetitive code | Compare mapping-specific expressions, code edits, variants generated, API size, compile overhead and emitted IR. Keep compute body identical. |
| E6 | Can layout choices improve communication? Enumerate a small legal permutation/shape space on a stencil or collective-like kernel; rank by a simple cost proxy and execute selected candidates. | Fixed identity, random legal, and exhaustive best in small space; existing placer if comparable | Compare weighted hop count, max link-load estimate, cycles if available, memory and failures; establish whether the proxy predicts measured cost. |
| E7 | Does the abstraction support rank refinement? Preserve MPI rank identity and split one validated rank-local computation across 2 or 4 workers. | Existing rank-split pass or manually split reference, unsplit reference | Same numerical result and communicator semantics; shared layout code reused; report additional communication and resource usage. Conditional. |
| E8 | Is the core genuinely reusable outside AIR? Build a small second consumer (e.g. layout-to-NumPy simulator or MPI coordinate/ownership generator). | Independent reference | Consume the same unchanged layout objects and verify mapping results. No claim of full backend portability. Conditional. |

### Workload ladder

Start with an ID-tagged kernel (each logical worker writes a unique value), then elementwise addition, then neighbor exchange/stencil. These isolate placement, data indexing, and communication respectively. Once they work, consider a small SUMMA-style panel exchange or the existing MPI benchmark path for a richer case. Do not make a complex benchmark the first proof of correctness.

### Measurements and controls

- **Correctness:** independent NumPy or serial reference, exact integer checks, explicit tolerances for floating point, unique writes, no missing elements, expected communication endpoints. Test deliberately invalid layouts as well as valid ones.
- **Reusability:** record which existing primitives and implementations serve two domains and two consumers; a renamed copy is not reuse. Count mapping-specific code changes separately from kernel code and adapter implementation cost.
- **Compiler cost:** wall-clock generation/compilation time, number of generated operations and IR size, number of explicit herd operations, inverse lowering behavior. Compare identical backend settings and equivalent layouts.
- **Communication:** logical bytes, physical hop-weighted bytes, estimated max link load, number of transfers, queue/color or memory violations where measurable. A placement-only permutation should preserve logical transfers, not necessarily physical cost.
- **Performance:** on a supported execution target, cycles or runtime and throughput; distinguish interpreter, simulator and hardware. Fix problem size, dtype, arithmetic work, backend revision and resource count for placement-only comparisons. Use repeated runs with reported variation when timings are meaningful; label a deterministic cycle model as such.
- **Ablations:** manual mapping vs shared mapping; data-only vs spatial-only vs composed layouts; fixed vs chosen placement. Keep optimization budget and target constraints comparable. Report neutral or worse results as well as wins.

For a mesh-like target, a first proxy can be `sum(bytes(e) * ManhattanDistance(P(src(e)), P(dst(e))))` over the logical communication graph. It ignores routing contention, multicast, topology defects and execution overlap, so it is a hypothesis about cost, not a hardware timing model. If the proxy does not correlate with measured outcomes, report that and narrow the optimization claim.

### Candidate paper figures (to be produced from measured data)

| Figure | Question answered | Intended evidence |
|---|---|---|
| 1. Concept and motivating example | Why separate decomposition and placement? | The 12 x 8 running example and two mappings |
| 2. Representation and lowering | What exactly is reused? | Core/semantic-layer/adapter architecture |
| 3. Correctness and coverage | Which mapping transformations work? | Matrix of shapes, layouts, validation and execution outcomes |
| 4. Programming effort | Does the representation simplify use? | Mapping code and edit counts for equivalent implementations |
| 5. Design-space exploration | Can the abstraction expose useful choices? | Placement cost versus measured cycles; all legal candidates for a small grid |
| 6. Coupled transformation | Why do data and spatial layouts benefit from composition? | Transfer count/bytes or performance for aligned and misaligned ownership |

Do not invent bars or numerical results. These are figure specifications, not results.

## 9. Eight-week plan with exit gates

```mermaid
flowchart LR
    W1[W1 Reproduce] --> W2[W2 Core semantics]
    W2 --> W3[W3 AIR execution]
    W3 --> W4[W4 Communication]
    W4 --> W5[W5 Compose layouts]
    W5 --> W6[W6 Explore mappings]
    W6 --> W7[W7 Evaluate]
    W7 --> W8[W8 Paper decision]
```

*Figure 6. Sequential dependency gates. Literature review, documentation and experiment logging proceed throughout; later tasks do not override failed prerequisite gates.*

The schedule is a planning budget, not a deadline for proving a hypothesis. Reserve the last week for synthesis even if a prototype fails.

| Week | Work and output | Exit gate / decision |
|---|---|---|
| 1 (Dec 2-8) | Freeze baseline, reproduce E0, inventory core APIs and existing AIR backend. Read close prior work. Record coordinate conventions and target capabilities. | Reproducible tests and emitted artifacts, or a documented environment blocker. Choose executable backend path. |
| 2 (Dec 9-15) | E1: explicit enumeration, region query, spatial exclusivity and bounds, forward placement wrapper. Test small rectangular grids and invalid inputs. Keep API minimal. | Same core cuts used in data and spatial examples; no AIR import needed. |
| 3 (Dec 16-22) | E2: extend existing Python adapter; one correct SPMD kernel; compare pinned identity and permuted layouts. Inspect actual placement and output buffers. | Logical results invariant under supported placement changes. If backend cannot execute multi-herd IR, use a documented smaller supported case or isolate materialization limit. |
| 4 (Dec 23-29) | E3: minimal channel/DMA or neighbor exchange within and across regions. Track logical endpoints separately from physical routes. | Reference communication and output match. If cross-segment execution is blocked, report that boundary and test supported within-segment paths. |
| 5 (Dec 30-Jan 5) | E4/E5: compose ownership and computation mappings, compare against a manual transfer plan; build a short user tutorial and fair programming baseline. | At least one composition example yields independently verified transfer requirements or a clear counterexample. |
| 6 (Jan 6-12) | E6: small legal search, cost model and ablations. If prerequisites pass and time allows, E7 or E8 (not both by default). | Candidate results with a stated baseline, legality checks and cost-model limitations. |
| 7 (Jan 13-19) | Repeat experiments at multiple shapes, verify fair controls, quantify effort and compile/runtime cost, record failures, prepare plots. Review novelty against related work. | A reproducible evidence package and a claim-to-result matrix. |
| 8 (Jan 20-26) | Write the paper-shaped narrative, consolidate API/examples, identify unsupported claims, choose narrow paper scope or follow-up project. | Decision: paper candidate, infrastructure artifact, or revised research hypothesis. |

At every gate, do not compensate for a failed experiment by adding unrelated abstractions. Reduce scope, isolate the cause, and preserve negative results. If the simplest direct affine implementation performs equally well and is equally easy to use across domains, the proposed abstraction has not yet justified itself.

## 10. Paper framing and related work

### Candidate title

**distLayout: Composable Data and Spatial Layouts for Distributed Execution**

Alternative if the evidence stays narrower: **Layout-Driven Hierarchical Placement in MLIR-AIR**. Choose the title after the evaluation, not before.

### Candidate argument

1. Mapping a distributed computation onto spatial resources requires decisions about data decomposition, logical execution, and physical placement.
2. When these decisions are encoded independently in indexing and compiler-specific mechanisms, it becomes difficult to change one while preserving the meaning of the others.
3. A common decomposition and mapping representation, paired with distinct semantic constraints, exposes those relationships for composition and validation.
4. distLayout realizes this model through a compact Python interface and existing compiler APIs.
5. Experiments determine whether the model reduces mapping-specific code, preserves semantics under transformations, and exposes better communication choices.

Candidate contributions are (i) a precise compositional model and invariants, (ii) a layout-driven compiler materialization mechanism, and (iii) a controlled evaluation of correctness, reuse, and optimization. These are proposed contributions. Claim only the ones supported by experiments.

### Related-work investigation (week 1, revisit week 7)

Compare against the strongest alternatives, not only handwritten AIR. Use the following questions to structure a literature matrix: what does each framework map; can it express hierarchical resource regions; does it separate logical identity from physical placement; can it represent replicated ownership; can it derive communication or enforce execution legality; and how does it integrate with compilers?

| Starting point | What to investigate |
|---|---|
| [LEGO](https://github.com/tavakkoliamirmohammad/LEGO) and its paper | Hierarchical algebra, composition, inverse mappings, actual lowering interface, overlapping and missing semantics |
| [CuTe](https://github.com/NVIDIA/cutlass) and [Triton](https://github.com/triton-lang/triton) | Layout algebra, mapping across hardware hierarchy, transformation and codegen capabilities |
| [MLIR Affine](https://mlir.llvm.org/docs/Dialects/Affine/) and [MLIR Shard](https://mlir.llvm.org/docs/Dialects/Shard/) | Existing symbolic mapping and distributed tensor/device representations; reuse or extension opportunities |
| [MLIR-AIR](https://xilinx.github.io/mlir-air/dev/) | Existing hierarchical execution, placement and Python design-space exploration; direct competing baseline |
| Distributed arrays, SPMD partitioners and data-centric compilers | Distribution and redistribution, ownership/access analysis, communication generation, placement policies |
| Spatial accelerator mapping and distributed compiler systems | Resource allocation, placement/routing co-optimization, legality and performance models |

This is an investigation agenda, not an exhaustive related-work survey. In particular, data-centric frameworks and SPMD partitioners may already combine several of these mappings. The paper must distinguish the actual mechanism and scope of distLayout, not assert that no one has unified layouts before.

### Paper decision at week 8

| Evidence obtained | Appropriate outcome |
|---|---|
| Only coordinate reuse and placement generation | Useful engineering artifact or tool report; no broad novelty claim |
| Reusable semantics, verified transformation, fair programming-effort results | Candidate focused compiler/tooling paper; novelty review required |
| Above plus validated composition and measurable optimization benefit | Candidate broader systems/compiler research paper |
| Existing framework solves the same problem more simply | Reuse that framework; document negative result and revise direction |

A good paper may have a much smaller scope than the grand vision. A compact mechanism that solves a clear problem is preferable to presenting every future capability.

## 11. Risks, alternatives, and stopping rules

| Risk | Response |
|---|---|
| General abstraction becomes a collection of wrappers | Require actual implementation reuse in two domains and two query/materialization paths before introducing new interfaces. |
| AIR backend cannot lower the proposed multi-herd arrangement | Separate IR construction, placement acceptance and execution. Test a supported restricted configuration; treat backend work as a separate decision. |
| Physical and logical IDs are conflated | Define directions and enumeration once; test permutations with distinct outputs. |
| Data ownership semantics leak into spatial allocation | Use separate validators; allow holes/exclusivity only where explicitly represented; do not permit replication of exclusive PEs. |
| Inversion requires guarded scans or non-affine code | Measure cost, use compile-time tables where suitable, and restrict unsupported runtime forms. Do not force all layouts into affine maps. |
| Placement changes routing feasibility | Recheck target constraints; never infer execution legality from coordinate bijection alone. |
| Joint optimization is too large | Restrict to one workload, one placement family, one cost proxy, and exhaustive small-space comparison. |
| Novelty is weak or performance is unchanged | Report results; shift to a narrow reusable transformation or infrastructure contribution, or stop. |

## 12. Immediate implementation contract

**Do next, not everything:** create a race-free layout-driven AIR Python execution test using the existing spatial prototype. First reproduce E0, then make the smallest additions needed for E1/E2.

- Preserve the pinned report and artifacts; fix defects on a new branch or commit.
- Start from `spatial_proto.py`, `test_spatial_proto.py`, `air_emit.py`, and the existing `distlayout/backends/air.py` rather than creating a second package.
- Specify enumeration and mapping direction; test `linearize`/`delinearize` naming without overriding the existing `Grid.rank` dimensionality property.
- Validate dimensions, exclusivity, containment, and requested footprint before emitting AIR. Use actual herd operations; no new logical group construct.
- Generate an identity and one permuted kernel with each worker writing to a unique logical output. Verify output and placement independently. If execution is unavailable, label it clearly and isolate the backend blocker.
- Create one small, readable example demonstrating the same core decomposition for data and resources. Keep this example usable without understanding AIR IR.

Baseline reproduction command (from repository root, in the documented environment):

```bash
python -m pytest -q docs/unified_layout
```

The command is from the existing report; this document does not claim to have executed it. Record the appropriate AIR build, fork, and placement command in the experiment log.

## 13. Keeping the project scientific and usable

For each experiment, maintain a small entry in the repository with the following fields. Use the same structure for failures.

```text
Experiment ID / date / hypothesis:
Code revision / dependency revisions / target:
Layout and workload configuration:
Baseline and independent oracle:
Command(s) and raw artifacts:
Expected invariant or metric:
Observed result / uncertainty:
What this supports or refutes:
Decision: keep / simplify / revise / defer:
Next smallest experiment:
```

Keep the main research document stable enough to preserve the original questions. Add dated decisions and link detailed experiment reports instead of rewriting the original hypothesis after seeing the results. At the end of each week, check whether the tool is still simple enough for a new user to understand from one example. Every additional capability must justify the complexity it introduces.

### Initial decision log

| Date | Decision | Rationale / revisit condition |
|---|---|---|
| 2026-12-02 | Evolve existing distLayout, not a separate spatial package | Existing decomposition/tree machinery supports the regular spatial case. |
| 2026-12-02 | Python core + AIR Python adapter | Existing adapter and DSL provide an inexpensive integration boundary. Revisit if demonstrated compiler limitations require deeper integration. |
| 2026-12-02 | Separate logical enumeration, ownership and physical placement | Placement permutations must preserve the algorithm's logical identities. |
| 2026-12-02 | Use real AIR herds; no new group abstraction initially | Existing multi-herd IR generation works; backend execution still needs validation. |
| 2026-12-02 | LEGO optional; no new dialect | Existing math covers the initial experiment; compare and reuse where useful. |
| 2026-12-02 | Prioritize semantic correctness over performance search | A placement or composition transformation cannot be evaluated meaningfully until its outputs are correct. |

## 14. The longer-term direction

If the small core survives the next two months, grow it through applications rather than through speculative features: hierarchical data distribution, compute assignment, rank refinement, layout-aware communication planning, then joint search over compatible choices. Explore another compiler or accelerator when a second consumer has concrete requirements. Formalize new primitives only when they solve recurring limitations.

The enduring goal is not to make users learn a large framework. It is to give them a small set of concepts that remain useful as systems grow more complicated. A layout should be something a programmer can describe in a few lines, a compiler can analyze, and a researcher can change in a controlled experiment.

**The first proof of value is small:** one existing decomposition primitive, two different semantic domains, and one real program whose physical placement can change without rewriting its computation. Everything else should build on that result.
