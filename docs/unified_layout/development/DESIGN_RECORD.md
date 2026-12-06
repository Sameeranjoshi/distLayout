# distLayout: Unified Layout Design Record

**Discussion snapshot:** December 2–3, 2026.  
**Status:** Direction agreed; detailed interfaces and implementation pending review.  
**Purpose:** Preserve the reasoning behind the design, independent of any chat session or coding agent.

This is a design record, not a description of a completed API. Existing experimental results are those reported and discussed in the conversations; this snapshot does not independently rerun the repository or tests. Keep the existing `DESIGN_REVIEW.md` and experiment reports as primary implementation evidence. Reconcile discrepancies against the source before making changes.

> **Installation note (2026-12-04).** The body below is preserved as written, except that paths were updated to the repository after preparation: the design review is now [`docs/archive/DESIGN_REVIEW.md`](../../archive/DESIGN_REVIEW.md), and the experiment index is [`docs/unified_layout/EXPERIMENTS.md`](../EXPERIMENTS.md). Facts that changed since the discussion (for example, the explorer regeneration defect is fixed) are recorded in [`STATUS.md`](STATUS.md) and [`00_baseline/TODO.md`](00_baseline/TODO.md), not here. Decisions made later go in [`DECISIONS.md`](DECISIONS.md).

> **Milestone 09 note (2026-12-06).** Section 11's explorer is realized, for now, as a producer–consumer contract (D34): `distlayout.viz.visualize` evaluates any bound views with the library's own queries and embeds a versioned document (`distlayout.viz/1`: layers with stable ids, pieces with global regions, primary owner and explicit holders, tree paths; relations with explicit `at` / `source` endpoints keeping every plan entry's `src_pe`, `local`, indices and `None`; problems; diagnostics with their origin) in one self-contained page. The browser only looks facts up; it evaluates no cut rule, map or planner. Sampling, collapsed cards and the summarised tree panel are presentation only. Legacy tabs keep their JavaScript models; AIR views, independent controls and before/after transforms are not part of it.

> **Milestone 07 note (2026-12-05).** Section 6 is realized for flat views by D33 without a new abstraction: the access relation is a list of constant offsets given to `access_plans`, which returns existing `plan`s per worker, compute box and offset; outputs use plans on the compute view (`output_plans`); `shared_workers` checks that the views name one worker domain. Clipping decides requested regions, not boundary values; logical locality is not memory accessibility; hierarchical access planning, replicated computation (O24) and redistribution (O23) remain open. The body below is unchanged.

## 1. Research vision and scope

Build a small, reusable Python framework for describing, composing, inspecting, verifying and transforming layouts of data, computation and hierarchical spatial resources. AIR is the first compiler integration and a design driver, not a dependency of the mathematical core. The explorer is a companion consumer of the same semantics. Future compiler passes or autotuners should be able to manipulate the same objects without reverse-engineering a flattened ownership expression.

The hypothesis is that explicitly separating domain decomposition and assignment, then composing these decisions with program access relations, can simplify reasoning about and materialization of distributed spatial programs. Novelty and performance benefits are not yet established. The abstraction is the immediate research focus; optimization built on top of it is later work.

### Scope boundary now

The initial feasibility phase is finished. Consolidate and understand what exists. Design a stable, readable and consistent API, supported features, examples, validation, AIR Python integration, readable generated AIR-MLIR and the explorer. No new benchmark workloads (including matmul), performance models, heuristics, search algorithms or autotuning in this phase. Preserve existing sparse/unstructured capabilities; generalizing every advanced feature across roles is deferred pending a concrete need and design review. Do not add a new dialect, solver dependency, runtime or general compiler IR without a demonstrated requirement.

## 2. How we arrived here

| Milestone | Repository evidence / reported finding | Boundary of evidence |
|---|---|---|
| AIR and placement audit | AIR hierarchy, rank splitting, placement and flattening expose recurring coordinate, enumeration and offset arithmetic. Existing AIR tooling and LEGO machinery are useful. | Not a claim that all AIR targets support arbitrary hierarchies or placements. |
| Spatial feasibility, `883d33b` | A regular 12×8 fabric with four 6×4 segments, six 2×2 herds per segment, and 96 PEs. Hierarchical layout queries and explicit herd pins were demonstrated. | Placement metadata and coordinate checks are not execution or target legality guarantees. |
| Phase 1, `80f3227` | Elementwise `C = 2*A + 1`; independent data and physical trees; four placement variants. Reported NumPy replay and AIR placement-pass checks. | Replay of layout windows is not execution of the emitted module. Compute assignment was implicit. |
| Three maps, `e12061d` | A small 8×4 data/iteration space, eight logical workers, and independently specified data, compute and physical maps using existing binding machinery. | Flat regular examples, analytical communication distances, not hardware cost measurements. |
| Stencil, `cf1714c` | Five-point stencil, access offsets, region requests and existing communication planning; linked explorer and reported Python/JS consistency checks. | Reported reference tests and modeled communication; not a general access analyzer or executed AIR stencil. |
| Design review, `docs/archive/DESIGN_REVIEW.md` (was `docs/unified_layout/`) | Existing `Layout`, `Map`, `bind`, `DistributedView`, hierarchy and AIR backend are promising reuse points. Reported explorer regeneration defect and AIR-specific test limitations. | Inspect current source and test environment before accepting proposed APIs or assuming defects still exist. |

Relevant repository: https://github.com/Sameeranjoshi/distLayout . Existing artifacts and commit IDs are preserved rather than superseded. Exact file names and current implementation details should be checked in the local checkout.

Reported stencil examples illustrate the distinction between logical requirements and physical placement: 40 versus 124 remote reads for owner-computes versus shifted assignment, 40 versus 60 unique remote elements, and 40 versus 56 modeled halo hops when placement alone changes. These are historical feasibility observations, not targets for a performance model or promises about AIR execution.

## 3. Five fundamental concepts

| Concept | Responsibility | Do not confuse with |
|---|---|---|
| Domain | A named index space, shape, bounds and possibly structural metadata | Its partitioning or a physical coordinate convention |
| Decomposition | Organize a domain into partitions; expose their identities, regions and local coordinates | Assigning those partitions to destinations |
| Map | Relate explicitly identified source and destination spaces | A specific role such as data ownership |
| Layout | Preserve a decomposition and mapping as a composable specification | A program, optimizer or giant configuration object |
| Bound view | Concrete realization of a layout on a compatible domain, providing queries | A reusable unbound layout specification |

A common primitive does not imply a single instance. There is **one generic Map abstraction, many independent Map instances**. Likewise, there may be multiple data layouts for different tensors, multiple compute layouts for different statements, and multiple mappings at each hierarchy level. Three layouts and three maps are a useful introductory model, not a hard-coded maximum.

### Mathematical interpretation

For a simple nonoverlapping decomposition of a domain X, let P be partition IDs. One can describe membership by D: X → P. A mapping M: P → Y assigns partitions to a destination domain Y. The derived point-to-destination relation is L = M ∘ D. For a map expressed as a relation rather than a function, composition uses relational semantics. A decomposition must also preserve partition geometry and local-index queries; a point-to-ID function alone is not the complete representation. Overlap, replication, partial coverage, and many-to-many relationships require explicit semantics and may be unsupported in initial roles.

Do not use a generic inverse as though every map were bijective. Use a preimage/reverse query when a destination has multiple sources. An inverse function is only valid when the requisite bijection holds over its stated domains.

### Three roles and their destinations

```
Data index space      -> data partitions    -- data_map ----+
                                                           v
                                              logical spatial hierarchy
                                                           ^
Iteration space       -> compute partitions -- compute_map -+
                                                           |
                                                       spatial_map
                                                           v
                                                  physical resource domain
```

Data mapping expresses ownership/storage assignment; compute mapping expresses execution assignment; spatial mapping expresses placement. A storage target may be a segment memory scope, a PE or another explicit logical resource. It is not necessarily the same kind of endpoint as a compute worker. Shared identities and explicit compatibility allow meaningful composition, but do not imply identical domain shapes or counts.

The earlier experimental placement view may be oriented physical-region → logical identity. The natural user-facing question is often logical resource → physical region. Define the semantic direction and coordinate convention; reuse an existing inverse/preimage when appropriate instead of silently changing existing behavior. Decide how footprints, offsets, holes and multi-PE resources are represented before claiming general placement.

## 4. Public API direction

The preferred construction is explicit, not operator overloading. The following is aspirational pseudocode, not a working API contract:

```python
# Independent specifications, each replaceable on its own.
data_decomposition = ...
data_map = Map(...)
data_layout = Layout(data_decomposition, data_map)

compute_decomposition = ...
compute_map = Map(...)
compute_layout = Layout(compute_decomposition, compute_map)

spatial_decomposition = ...
spatial_map = Map(...)
spatial_layout = Layout(spatial_decomposition, spatial_map)

# Reuse a specification on compatible concrete domains.
data_view = bind(data_domain, data_layout)
compute_view = bind(iteration_domain, compute_layout)
spatial_view = bind(resource_domain, spatial_layout)
```

A map must have explicit source and destination semantics. The exact way these are specified (constructor parameters, a bound map, typed domains or existing equivalent) is open. A layout can remain reusable before binding if domain requirements can be represented and checked at binding time. Resolve that tension deliberately; do not duplicate the same domain declaration needlessly.

Prefer `Layout(decomposition, mapping)` over `+`, `>>` or `@` for initial implementation. Named composition functions are useful if an equivalent does not already exist:

- `compose(map_a, map_b)` connects compatible domains; define order explicitly (e.g., apply a then b) and test it.
- `nest(layout_a, layout_b)` refines a parent layout with a child layout; it is not the same as flat function composition.
- `bind(domain, layout)` realizes a reusable layout on a concrete domain.

Keep existing syntax where it already expresses the intent. Do not introduce new names merely to match pseudocode.

### Why not two kinds of Map?

A permutation of partition IDs and an assignment of partitions to workers are both relations between index spaces. They may be represented by the same generic abstraction and composed when the intermediate spaces agree. Different **roles and legality constraints** do not inherently require different mathematical classes. Keep provenance and intermediate maps accessible so an external consumer can change one decision without reconstructing another. If existing map implementations are restricted to dense bijections, identify the limitation; do not assume arbitrary relation support is implemented.

### Why not a mandatory LayoutConfig?

Do not create a monolithic object owning decomposition, mappings, access semantics, communication, code generation and execution. Independently construct and inspect each object. Consumers may take the objects directly. A thin optional grouping or compatibility boundary can be added if actual reuse warrants it; no mandatory `LayoutConfig`, `Execution` or new program IR now. Association is not mathematical composition.

## 5. Hierarchy and independent control at every level

A hierarchy is recursive. Each level can expose its own decomposition and map. A single flat permutation is insufficient as the only user-facing control.

```python
# Illustrative only; reuse current hierarchy builders where possible.
segment_layout = Layout(segment_decomposition, segment_map)
herd_layout = Layout(herd_decomposition, herd_map)
pe_layout = Layout(pe_decomposition, pe_map)
spatial_layout = nest(segment_layout, herd_layout, pe_layout)
```

Support a shared child specification first if that matches existing code. Preserve the ability to express a child mapping specific to a parent in a later extension. Data and compute hierarchies should use the same vocabulary where meaningful. Clarify whether each node is expressed in parent-local or global coordinates and how coordinate embeddings compose.

### Running hierarchy example

Fabric: 12×8. Four logical segments in a 2×2 grid, each footprint 6×4; each segment has 3×2 herds with 2×2 PEs per herd. Total 24 actual herds and 96 PEs. Do not replace the six actual herds in each segment with six virtual groups inside one herd unless explicitly required by a backend limitation.

For an illustrative x-fast convention with identity placement and zero origin:

```
segment_id    = sx + 2*sy
local_herd_id = hx + 3*hy
global_herd   = 6*segment_id + local_herd_id
physical_x   = 6*sx + 2*hx + px
physical_y   = 4*sy + 2*hy + py
```

The existing implementation may enumerate last-coordinate-fastest; this example is a declared illustrative convention, not a demand to change it. Test the actual convention and document translations. Keep logical IDs, parent-local indices, global coordinates, origins, footprints and resource legality distinct. Do not assume that containment alone proves shared memory accessibility. AIR `segment`/`herd` semantics and target constraints must be checked against the actual fork and backend.

### Independent knobs versus independent validity

Changing any decomposition or map should not rewrite the other specifications implicitly. Some combinations are incompatible: a decomposition may create a different number of partitions, maps may refer to unavailable IDs, footprints may overlap, or data/compute assignments may violate program semantics. Explicit validation should reject or diagnose these cases. Independence is a property of representation and control, not a promise that the Cartesian product is legal. Constraints must support this eventual search-space interpretation without implementing search today.

## 6. Program access and communication are separate concerns

An access relation A maps an iteration to the data indices it reads or writes. For elementwise computation it may be identity; a five-point stencil has the center and four neighbor offsets, with a specified boundary policy. An access relation is program semantics, not a fourth placement layout.

Compute layout identifies which resource executes an iteration; access relations identify required data; data layout identifies storage ownership. Composing these relations and resource accessibility information yields local and nonlocal requirements. Existing `Request`/`plan` facilities should be reused where possible. Count unique requested elements separately from reference multiplicity. Do not conflate a logical communication plan with routing, scheduling, a performance model, or a legal hardware transfer. Read/write distinctions and output ownership need explicit treatment. Same logical owner does not guarantee the same memory address or access path.

## 7. Required properties of the abstraction

These are capabilities of the representation and its supporting operations, not a demand that every primitive expose an identical method list. The user's five original properties are essential: express, verify, prune/constrain, transform and visualize.

| Property | Meaning | Initial practical interpretation |
|---|---|---|
| Expressibility | Declarative, readable intent | Existing static regular layouts, map definitions and hierarchy |
| Verification | Validate an instance | Coverage, required nonoverlap, map endpoints, bounds, footprints, compatibility; role-specific legality |
| Constrainability / pruning | State restrictions; reject inadmissible configurations | Explicit checks/predicates and diagnostics; no candidate enumeration or solver now |
| Transformability | Modify the specification while declaring invariants | Replace one map, permute, refine where supported; no automatic program rewriting |
| Visualizability | Make components and relationships intelligible | Explorer shows independent controls, IDs, coordinates, hierarchy and composition |
| Composability | Combine compatible objects | Sequential maps, nested layouts, binding |
| Queryability | Inspect a bound object | Membership, regions, forward/preimage, local/global coordinates, hierarchy, footprint |
| Comparability | Distinguish structural equality and semantic equivalence | Explicit equality; bounded reference comparisons where practical |
| Serializability | Exchange reproducible specifications | Reuse existing `to_spec()` or equivalent if available; version the schema as needed |
| Lowerability | Materialize for other systems | AIR Python adapter, inspectable AIR-MLIR; affine or tables when appropriate |
| Parametricity | Describe a family of possible choices | Preserve explicit parameters and metadata; symbolic search-space machinery deferred |

Verification asks whether one candidate is legal; constraints describe conditions; pruning removes candidates. Provide constraints/checks now, not an autotuner. Distinguish layout legality from program dependence correctness and backend-specific legality. Diagnostics should identify which component failed and why. Visuals and emitted IR should agree with the same authoritative semantics.

## 8. Algebra: keep the operations small and well-defined

| Family | Candidate operations | Immediate approach |
|---|---|---|
| Construction | compose, nest, product, union, restrict | Start with existing construction, compose and nest; other operations only for demonstrated needs |
| Transformation | remap, permute, refine, coarsen, translate, reshape, flatten | Prioritize independent replacement, permutation, and supported refinement; document invariants |
| Reasoning | forward query, preimage, intersection, difference, projection, equivalence | Reuse existing region and map operations; avoid unneeded general symbolic machinery |

Algebraic operations require documented domains, codomains, preconditions, output representation and preservation laws. Composition is order-sensitive; a transformation is not necessarily invertible or semantics-preserving for the whole program. Do not add operators merely to increase expressiveness on paper. Preserve decomposition/map structure rather than flattening it irreversibly.

## 9. Relationship to polyhedral compilation

The conceptual overlap is real: integer iteration and data domains, tiling/decomposition, access relations, dependence relations, schedules, processor mappings and legality constraints. Polyhedral compilation is not exclusively about spatial hardware; conventional formulations model iteration instances and schedules, often with integer sets and affine/quasi-affine relations. Spatial polyhedral systems also exist. Do not claim that explicit processor mapping or data placement is novel by itself.

The proposed distLayout emphasis is independently manipulable data, compute and hierarchical resource layouts, role-specific inter-domain assignment, and materialization through a usable Python interface. It does not currently need a temporal schedule optimizer or dependence-analysis compiler. Potential underlying technologies include existing distLayout machinery, LEGO, ISL, MLIR Affine and Presburger, or constraint solvers. Use them only if concrete needs justify them; they are alternatives/reuse opportunities, not mandatory dependencies. Investigate related work properly before making paper claims. Useful entry points for later study: https://libisl.sourceforge.io/ , https://polly.llvm.org/ , AutoSA, and LEGO. These references are reading leads, not a completed literature review.

## 10. Feature scope and semantic differences

| Feature | Data | Compute | Spatial |
|---|---|---|---|
| Regular domains and block decomposition | Initial | Initial | Initial |
| Hierarchy and local/global queries | Initial | Initial where meaningful | Initial |
| Independent maps/permutations | Initial | Initial | Initial subject to legality |
| Uneven decompositions | Preserve existing; verify | Where meaningful | Subject to footprint and target bounds |
| Reverse queries | Preimage/ownership | Preimage/assignment | Region/coordinate lookup |
| Replication | Preserve existing semantics | Different correctness requirements; defer redundant execution | Requires explicit resource semantics |
| Sparse/unstructured | Preserve existing | Deferred extension | Deferred extension |
| Access relations | Data endpoint | Iteration endpoint | Resource/accessibility queries |
| Communication | Ownership and requests | Required data and output writes | Physical endpoints and backend realization |

This is a proposed initial scope, not an assertion of current implementation coverage. Update the matrix with actual supported, unsupported, deferred, and not-applicable entries after audit. Do not force semantic symmetry.

## 11. AIR integration and explorer

AIR is a consumer of the layout abstraction. Reuse the existing AIR Python backend (`distlayout/backends/air.py`, subject to checkout verification) and experimental emitters; consolidate rather than build parallel emitters. No AIR dialect changes by default. Materialize hierarchy and placement, memory allocation/data windows, computation assignment, indexing, DMA and communication as each supported case requires. Verify actual generated modules and preserve readable `.mlir` artifacts. Distinguish Python reference correctness, IR verification, pass success and actual execution. A shared-L2 halo implementation is not general PE-to-PE communication. Do not claim backend execution if unavailable.

The explorer should show independent decompositions and maps, linked views, hierarchy, logical and physical coordinates, selected access requirements, constraints/diagnostics, and actual Python and generated AIR-MLIR examples. Preserve its existing capabilities and regeneration workflow. A Python-exported specification or tested shared schema should reduce duplicated semantics; browser-side JS may remain when necessary for interaction, with differential tests on representative cases. No web server or in-browser compiler needed. The explorer should not pretend an illustrative IR string is generated IR.

## 12. Decisions and open questions

Agreed direction: independent first-class decomposition/map instances; one generic map vocabulary; `Layout(D, M)` preferred; recursive independent control; no mandatory container; explicit composition/binding and reusable queries; constraints separate from search; AIR and explorer are consumers; preservation of existing functionality; no new workloads or optimization in this phase.

Still open: exact `Domain`/`DataSource` relationship; named domain identity versus shape; unbound versus bound map signature; supported function/relation cardinalities and representation; composition order/API reuse; placement direction and inverse semantics; hierarchy-specific child maps and coordinate convention; resource footprints and holes; memory scopes versus hierarchy names; precise role-specific verification; serialization boundaries; compatibility policy; read/write/access boundary and output ownership; extent of existing backend support. Resolve these in the relevant TODOs before public API changes.

## 13. Working policy

Use the staged roadmap and per-stage TODOs. Each stage is a small reviewable change. Read the current code before implementing. Prefer reuse over duplication, preserve backwards compatibility unless explicitly approved, document decisions and evidence, and stop at the selected stage. No new feature merely because it appears in this vision. If a prerequisite is incomplete or an interface choice is disputed, report it and do not silently implement downstream work. The design record is historical context; approved changes go into the decision log and current status, not silent edits that erase the original reasoning.
