# distLayout documentation audit

Status: **audit only**. Nothing was deleted, moved or rewritten. Audited at commit `641928d` (2026-12-03).

> **Snapshot.** Paths and states below are as of that commit. For what was done next, and where files are now, see [`REPOSITORY_PREPARATION.md`](REPOSITORY_PREPARATION.md).

The goal is to prepare a clean, authoritative development workspace for the unified-layout work without losing the reasoning and experimental evidence behind it.

## How the audit was done

- Read every tracked Markdown document, the roadmap PDF, and every script, test and MLIR artifact under `docs/unified_layout/`.
- Checked the module docstrings that act as specifications: `mapping.py`, `tree.py`, `view.py`, `schedule.py` and `viz.py`.
- Checked each claim against the source with grep, small Python probes, and a test run.

**Test run:** `pytest tests docs/unified_layout` on a login node gave **1834 passed, 304 skipped, 0 failed**. AIR, Node and Playwright were not installed there, so these were not verified:

- the AIR-dependent tests (`test_air_real`, `test_phase1`, the `air.api` combination tests);
- the browser tests.

**Three facts that shape everything below:**

1. **The library code has not changed since 2026-11-07.** Every December commit is under `docs/`: experiments, explorer tabs, roadmap and review. So no December document's proposals have been implemented in the library.
2. **`pyproject.toml` sets `testpaths = ["tests"]`.** The experiment tests in `docs/unified_layout/` never run under a plain `pytest`, so they can break without anyone noticing.
3. **The project's identity changed, and only some documents know it.**
   - `README.md` and `HANDOFF.md` describe "distributed *data* layouts over existing tensors".
   - `RESEARCH_ROADMAP.md`, `DESIGN_REVIEW.md` and the experiments describe "one decomposition-and-mapping vocabulary for data, compute and physical resources".
   - A new agent reading the README first gets the old framing.

---

## 1. Documentation inventory

| # | Document | Lines | Date / commit | Kind |
|---|---|---|---|---|
| 1 | `README.md` | 443 | Nov 5 to Dec 3 | Library user guide, API vocabulary, comparisons |
| 2 | `HANDOFF.md` | 127 | Nov 5–6 (`b1c80e5`, `6c17a8b`) | Agent onboarding: invariants, environment, conventions, next tasks, pitfalls |
| 3 | `docs/FEATURES.md` | 96 | Nov 5 onward | The one feature and status list |
| 4 | `docs/Machine_Learning_Layouts.md` | 73 | Nov 5 (renamed from `ML_PATTERNS.md`) | Prior-art study (FlexShard) |
| 5 | `docs/NESTED_LAYOUTS.md` | 115 | Nov 6 | Prior-art study and design recommendation for nesting, with AIR source citations |
| 6 | `docs/RESEARCH_ROADMAP.md` | 464 | Dec 2 (baseline `883d33b`) | Research contract: hypotheses, E0–E8, 8-week plan, decision log |
| 7 | `docs/unified_layout/distLayout_RESEARCH_ROADMAP_A4.pdf` | — | Dec 2 | The same document as #6, rendered (same sections; 5.8k vs 6.0k words) |
| 8 | `docs/unified_layout/REPORT.md` | 201 | Dec 2 (`883d33b`) | Spatial-layout feasibility report |
| 9 | `docs/unified_layout/EXPLORER.md` | 22 | Dec 3 | Notes on explorer tabs 2 and 3 |
| 10 | `docs/unified_layout/THREE_MAPS.md` | 81 | Dec 3 (`e12061d`) | Report on the three-mappings experiment |
| 11 | `docs/unified_layout/STENCIL_EXPERIMENT.md` | 135 | Dec 3 (`cf1714c`) | Stencil experiment report |
| 12 | `docs/unified_layout/DESIGN_REVIEW.md` | 717 | Dec 3 (`641928d`, reviewed at `cf1714c`) | Synthesis: inventory, vocabulary, problems P1–P12, milestones M0–M9, open questions Q1–Q10 |
| — | **Phase 1 experiment**: `phase1_kernel.py`, `test_phase1.py`, `mlir/phase1_both.mlir` | — | Dec 2 (`80f3227`) | **No report file.** Described only in README §8, EXPLORER.md and DESIGN_REVIEW §2 |
| — | Experiment code: `spatial_proto.py`, `air_emit.py`, `probe.py`, `probe2.py`, `three_maps.py`, `stencil.py`, `gen_artifacts.py` | — | Dec 2–3 | The code that is the evidence |
| — | `mlir/*.mlir` (5 files) | — | Dec 2 | Emitted artifacts |
| — | `docs/explorer.html` | 892 | Generated, then hand-edited | Explorer page: the data tab plus two tabs added by hand |
| — | `docs/unified_layout/explorer.html` | 1 | Dec 3 | Redirect to `#spatial` |
| — | Docstrings that act as specifications: `mapping.py`, `schedule.py`, `tree.py` (`fit`), `view.py` (`plan`), `viz.py` | — | Nov | In-code specifications |

---

## 2. Status of each document

| Document | Original purpose | Current status | Still authoritative? | Valuable content | Conflicts / staleness | Recommended action |
|---|---|---|---|---|---|---|
| `README.md` | User guide for the library | Core sections accurate (checked against the code) | **Yes, for the library API** | Vocabulary tables; owner-map, tree and irregular explanations; AIR emission examples | See the notes below | **UPDATE**: move §8 to the unified-layout index; add a caveat to the comparison table |
| `HANDOFF.md` | Onboard the next agent | Invariants, environment, conventions and pitfalls are still true. The repository map and next tasks are a November snapshot | **Partly** | Key invariants, CHPC environment, "tests are the spec", pitfalls, open decisions | See the notes below | **MERGE INTO NEW DESIGN RECORD**, then **ARCHIVE** the snapshot |
| `docs/FEATURES.md` | One live feature list | Accurate for the library: every ❌ checked is still missing | **Yes** | The status grid | Nothing about the spatial, compute or placement experiments; the "Storage layout vs compute layout" row is ambiguous (§4) | **KEEP ACTIVE + UPDATE**: add a section labelled "experimental (docs only)" |
| `Machine_Learning_Layouts.md` | Learn from FlexShard | Prior-art study; idea #5 has since been done (`nest`, trees) | Reference only | Storage-vs-compute redistribution, LPT cost balancing, granularity, `Partial` | None serious | **KEEP** as reference; mark idea #5 done |
| `NESTED_LAYOUTS.md` | Design nesting from prior art | Its main recommendation is **superseded** (see the notes) | Rationale only | 13-system comparison; MLIR-AIR source rules; NPU capacity arithmetic; fit-report specification | Depth two vs general depth; one open question since settled | **KEEP AS HISTORICAL DESIGN RATIONALE**, with a note on what was adopted |
| `RESEARCH_ROADMAP.md` | Research contract and 8-week plan | Framing still active; the §3 status table is frozen at `883d33b`; week 1 (Dec 2–8) under way | **Yes, for research questions and hypotheses**, not for implementation order | Hypotheses, E0–E8 with controls, workload ladder, measurement plan, stopping rules, experiment-log template, decision log | See the notes below | **KEEP ACTIVE, frozen** (its own §13 says to keep it stable). **REQUIRES DISCUSSION** on scope |
| Roadmap PDF | Shareable rendering | Duplicates the Markdown | No | Nothing beyond the Markdown | A second copy that can drift | **ARCHIVE** as a dated snapshot |
| `REPORT.md` | Can distLayout describe spatial placement? | Findings still reproduce: `solve` gives 2 and 3 guarded trips for the swap and rotation, as reported. None of its §7 missing primitives exists yet | Evidence | Gaps 1–8; case-study numbers; AIR acceptance of 24 pins; LEGO assessment; §7 primitive list | §1 vocabulary is a snapshot; §5b uses "category" differently from the README | **KEEP AS EXPERIMENTAL EVIDENCE** |
| `EXPLORER.md` | Document tabs 2 and 3 | Accurate about the page | Tooling notes | Tab contents; how they are tested | Describes tabs that regenerating the page would delete (DESIGN_REVIEW P1, confirmed) | **UPDATE** after the generator is fixed; until then **KEEP AS EXPERIMENTAL EVIDENCE** |
| `THREE_MAPS.md` | Data, compute and placement as three binds | Results reproduce (tests pass) | Evidence | Controlled comparison table; "placement never changes locality" | Misleading claim (see the notes) | **KEEP AS EXPERIMENTAL EVIDENCE** with an errata note |
| `STENCIL_EXPERIMENT.md` | Does composition survive neighbour reads? | Results reproduce | Evidence | Reads vs unique elements vs pairs; demonstrated-vs-hypothetical table | Missing cross-reference (see the notes) | **KEEP AS EXPERIMENTAL EVIDENCE** with a cross-reference |
| `DESIGN_REVIEW.md` | Synthesise the experiments | Every M0 hazard checked is still present; nothing it proposes is implemented | **Best current synthesis, but its questions are unanswered** | Vocabulary (§3), problems P1–P12, alternatives, M0–M9, Q1–Q10 | Its "leanings" read like decisions but are not | **MERGE INTO NEW DESIGN RECORD**; keep the original as a dated review |
| Phase 1 code and tests | One kernel: data windows from one tree, herd pins from another | Static checks only (§5) | Evidence | Modules are identical once `x_loc` / `y_loc` are masked | **No report document** | **KEEP AS EXPERIMENTAL EVIDENCE**; add a short record |
| `probe.py`, `probe2.py` | Exploratory scripts behind REPORT §4–5 | Print only; no assertions | No | Where REPORT's numbers came from | — | **ARCHIVE** next to REPORT |
| `mlir/*.mlir` | Emitted artifacts | See the notes | Evidence | Pins visible in the text | A reader may assume the "placed" files show a transformation | **KEEP AS EXPERIMENTAL EVIDENCE**; note that "placed" means "accepted unchanged" |
| `docs/explorer.html` | Generated explorer | Has tabs that the generator cannot reproduce (see the notes) | Tooling | Tabs 2 and 3 are experimental evidence | A generated file edited by hand | **REQUIRES DISCUSSION**; fix before any cleanup |
| `unified_layout/explorer.html` | Redirect | Works | — | External links may point to it | — | **KEEP** |
| `mapping.py` module docstring | Specification of the v0 mapping rules | Stale (see the notes) | Specification | Rules for placement and replication | One stale line | **UPDATE** |
| Docstrings in `schedule.py`, `tree.py` (`fit`), `viz.py`, `view.py` (`plan`) | In-code specifications | Accurate | **Yes** | The recipe table in `schedule.py` is the best specification of inversion | — | **KEEP ACTIVE** |

**Notes on the table**

- **`README.md`:**
  - §8 lists experiment helpers inside the "v0 vocabulary".
  - The `docs/unified_layout` row names only REPORT and EXPLORER.
  - "About 1,600 cases in about 15 s" is out of date: about 2,100 tests in 24 s, including the experiments.
  - The comparison table rates PartTensor and Spensor, which `NESTED_LAYOUTS.md` could not find publicly.
  - It describes only the old "data layout" identity.
- **`HANDOFF.md`:**
  - It points to `docs/ML_PATTERNS.md`, which no longer exists.
  - It does not mention `unified_layout/`, the roadmap or the design review.
  - Its order of next tasks disagrees with the December plans.
  - Merge plan: invariants, conventions and pitfalls go to the new start-here file; the next tasks go to the roadmap backlog.
- **`NESTED_LAYOUTS.md`:** it recommended "a tree of depth two by construction", but `tree.py` builds trees of any depth. Its "two segments in one launch: unverified" was later settled by REPORT.
- **`RESEARCH_ROADMAP.md`:**
  - It says it belongs in `docs/unified_layout/` but sits in `docs/`.
  - Its criteria that need execution (E2, E3, E6: cycles, SpaDA) may conflict with the AIR-level scope.
  - It cites external audits that are not in the repository.
- **`THREE_MAPS.md`:** "No worker → PE direction" is misleading, because `held_region(worker)` answers it (DESIGN_REVIEW §2.6). It is still uncorrected.
- **`STENCIL_EXPERIMENT.md`:** it does not mention that the backend's `halo_load` / `copy_kernel(halo=)` already emit owner-computes stencil data movement.
- **`mlir/*.mlir`:** `placed.mlir` is byte-identical to `spatial.mlir`, and `swap_placed.mlir` to `swap.mlir` (same md5). The placement pass accepted the pins and changed nothing.
- **`docs/explorer.html`:** the page contains the "Spatial layout" and "Data · compute · placement" tabs, but neither string appears in `viz.py` or `gallery.py`, so regenerating the page deletes them.
- **`mapping.py` docstring:** it says "Several partitions per PE … is a later extension", but `OwnerMap` has supported this since Nov 5.

---

## 3. Implemented vs still open

### Proposals that were completed

| Original proposal | Source | Implementation | Tests | Recommendation |
|---|---|---|---|---|
| "General layout composition, like `compose_global_layouts`, generalizing `refine`" | ML doc, idea 5 | `layouts.nest`; `tree.Layout` / `bind_tree` | `test_owner_maps.py`, `test_tree.py`, combination suite | Mark done; keep as history |
| A different inner layout per outer piece, as an explicit override | NESTED_LAYOUTS | `Layout(..., overrides=)` | `test_tree.py` | Done, but as a tree of any depth rather than the recommended depth-two record. Record that decision |
| Report the number of distinct inner classes | NESTED_LAYOUTS | `TreeView.classes()` | `test_tree.py` | The count is done. The AIR cost message ("k segments or a k-arm branch") is not |
| A static fit check per level, with buffer depth and the minimal split factor | NESTED_LAYOUTS | `TreeView.fit(capacity, element_bytes, depth)`, `Fit.split` | `test_tree.py` | **Partly done**: no halo, no per-tensor breakdown, no DMA or buffer-descriptor counts, no soft score |
| "Two `segment()` contexts in one launch: unverified" | NESTED_LAYOUTS (open question) | `air_emit.py` puts 4 segments in one launch | `mlir/spatial.mlir`, REPORT §5 | Settled; annotate NESTED_LAYOUTS |
| A compute tab in the explorer | THREE_MAPS, "smallest explorer extension" | Built as the `#maps` tab | `test_explorer.py` | Already marked "Since built"; treat as history |
| "Add the access relation when the first stencil is tried" | THREE_MAPS recommendation | **Partly**: `stencil.OFFSETS` is an ad hoc list. There is no library `Access` | `test_stencil.py` | Keep open; DESIGN_REVIEW M4 tracks it |
| "Race-free layout-driven AIR test; identity plus one permuted kernel; unique outputs; verify placement" | ROADMAP §12 | `phase1_kernel.py` (4 variants; every output element written once) | `test_phase1.py` (needs AIR; not run in this audit) | **Partly done**: static checks only, not executed |
| "One small readable example with the same core decomposition for data and resources" | ROADMAP §12 | Phase 1 and group 4 of the explorer's spatial tab | `test_phase1::test_data_and_spatial_layouts_use_the_same_primitives`, `test_explorer.py` | Done |
| "Joint data, computation and spatial mapping: not demonstrated" | ROADMAP §3 status table | `three_maps.py`, `stencil.py` (logical level; no AIR) | `test_three_maps.py`, `test_stencil.py` | The row is stale. Record the change in FEATURES or the decision log, not in the frozen roadmap |
| E0: reproduce the baseline | ROADMAP | Reproduced without AIR (by DESIGN_REVIEW and by this audit) | — | **Partly done**: the AIR tests have not been rerun since they were written |
| E1: the same core for data cuts and physical cuts | ROADMAP | Reuse shown in `spatial_proto` | `test_spatial_proto.py` | **Partly done**: no enumeration API, no exclusivity check, no region query for interior nodes |
| E4: compose data and compute; derive a transfer plan | ROADMAP | `three_maps.plan_join`, `stencil.plan_report` | Tests | **Done, plan only** (the roadmap allows "label plan-only") |

### Still open (verified absent from the code)

- **All four HANDOFF next tasks:**
  - `redistribute`;
  - owner maps with uneven tiles or halos on AIR (the refusals are still in `test_combinations.py:116`);
  - a `#dist.layout` parser or dialect;
  - soak mode (there is no `DISTLAYOUT_SEEDS`).
- **Every primitive in REPORT §7:**
  - `Grid` has no `linear` or `coord`; `Grid.rank` is still the number of dimensions;
  - there is no `TreeView.region`, no exclusivity validator, no `TableMap` over several cuts, and no holes;
  - `spatial_tree` still sizes pieces by integer division without validating shapes (ROADMAP §3 asked for that check).
- **Every DESIGN_REVIEW milestone, M0 to M9.** All the M0 hazards checked are still present:
  - the explorer regeneration problem;
  - the browser tests in `tests/` ignore `CHROMIUM`;
  - the uncorrected THREE_MAPS claim;
  - the stale `mapping.py` docstring;
  - the wrong HANDOFF path.
- **Every ❌ in FEATURES.md** (spot-checked: no granularity, redistribution or soak mode).

---

## 4. Conflicting terms and designs

These are the places where an older document will steer a new agent wrong. The first three are the most dangerous.

| Term | Meaning A | Meaning B (and C) | Where | Risk |
|---|---|---|---|---|
| **placement** | A `Map` that puts piece component *k* on grid axis *g*, one piece per point (`as_placement`, the combination tests' "not a placement" skip, `for_each_region is for placement maps`, HANDOFF's "`Map` (placement)") | Logical worker → physical PE (the spatial experiments, ROADMAP, DESIGN_REVIEW) | Core vs `unified_layout/` | **High**: one word for two unrelated things |
| **PE** | A *logical* grid point (the `mapping.py` docstring says the grid is the herd's iteration space, not physical cores) | A *physical* tile in the spatial experiments, where "worker" is the logical one | Core and README vs THREE_MAPS and REPORT | **High**: every core API (`plan(pe, …)`, "PE grid") reads as physical |
| **storage layout vs compute layout** | FlexShard's meaning: one tensor stored in layout X and computed in layout Y, with **redistribution** between them (FEATURES §5, ML doc, HANDOFF task 1) | Compute **assignment**: iteration → worker (THREE_MAPS, STENCIL) | DESIGN_REVIEW §2.6 calls the FEATURES row "demonstrated by reuse" | **High**: different features; compute assignment does not provide redistribution |
| **hierarchy level** | `Layout.level` names a memory (`"L2"`, `"L1"`), read by `fit` | A hierarchy name (`"segment"`, `"herd"`) in `spatial_proto` | `tree.py` vs `spatial_proto` (DESIGN_REVIEW P6) | Medium |
| **hierarchy depth** | Fixed at two (NESTED_LAYOUTS; AIR-level scope L3 → L2 → L1, nothing inside L1) | Any depth (`tree.py`, README "any depth"); `probe.py` builds three levels | NESTED_LAYOUTS vs code | Medium |
| **mapping** | The second half of a layout (`Mapping`, `Map`, `OwnerMap`) | A whole cut-plus-map binding (each of the "three mappings" includes a `Decomposition`) | Core vs THREE_MAPS and ROADMAP | Medium |
| **layout** | Cut plus map bound to storage (README) | `tree.Layout`: unbound, possibly with inner levels | — | Medium |
| **layout** (third meaning) | — | LEGO-style placement of elements inside one memory ("Layout inside one PE", FEATURES §4) | — | Medium |
| **rank** | `Grid.rank` and `Box.rank` mean the number of dimensions | An MPI rank ("rank split", `refine`) | — | Medium (ROADMAP §12 warns about it) |
| **rank** (more meanings) | A row-major linear id (`spatial_proto.linear`, the explorer's `W#`, `TableMap.linear()`) | Global herd rank `6·seg + local` (REPORT) | — | Medium |
| **herd** | The whole grid, one herd covering it one-to-one; `tx` is an **element offset** (`herd_space`, `range(0, extent, block)`) | A 2×2 rectangle of PEs; `tx` is a **PE index** (Phase 1, `range(2)`) | `backends/air.py` vs Phase 1 (Q5) | Medium |
| **segment** | The owner of L2 memory, one per outer piece of data (NESTED_LAYOUTS: L3 → L2 per `air.segment`) | A rectangular footprint of PEs (spatial) | — | Medium |
| **local / remote** | On the same logical worker (experiments) | In L1 vs in L2 (see the first note below) | Experiments vs backend (P7) | Medium |
| **ownership** | Stores the data; primary vs replica | Executes (compute); occupies (placement) | DESIGN_REVIEW §3 | Low (explained there) |
| **map direction** | piece → owner | Placement as written is physical block → logical worker, the inverse of what users write | REPORT §3.8, DESIGN_REVIEW Q2 | Medium |
| **`DataSource` / "tensor"** | Storage | Any domain: an iteration space or a PE array is `DataSource(None, shape)` | — | Low |
| **"owner computes"** | Fixed blocks | Follows the data mapping (since `cf1714c`) | THREE_MAPS before and after | Low (fixed in code) |
| **category** | Categories 1–3: structured, affine owner maps, irregular (README, FEATURES) | Six "categories" of use (REPORT §5b) | — | Low |
| **decomposition** | "What the pieces are; knows nothing about processors" | "Cut" (HANDOFF, REPORT); explorer step names (see the second note below) | — | Low |
| **axis orientation** | Axis 0 = rows (how a NumPy reader expects it) | Axis 0 = x, drawn horizontally (spatial tabs, Phase 1 `x_loc`) | DESIGN_REVIEW §2.5 | Low, but it will matter in AIR emission |

**Notes on the table**

- **local / remote:** the AIR backend reads halos from the segment's shared L2, so a read the experiments count as "remote" is an L2 read, not PE-to-PE traffic.
- **decomposition:** the explorer's "decompose, cut and map" steps do not match the "① Decomposition layout" step names.

Two **design** conflicts sit underneath the terminology:

- **What distLayout is.** README and HANDOFF say "data layouts over existing buffers". ROADMAP says "one vocabulary for data, compute and physical domains". Nothing reconciles the two for a new reader.
- **What comes next.** The three plans disagree on order:
  - HANDOFF: redistribution first;
  - DESIGN_REVIEW: M0 stabilisation, then conventions;
  - ROADMAP: E0 → E1 → E2 with *execution*.

---

## 5. Experimental evidence worth preserving

| Experiment | Artifacts | What it established | What to record with it |
|---|---|---|---|
| **Spatial-layout feasibility** (`883d33b`) | REPORT.md; `spatial_proto.py`; `test_spatial_proto.py` (13 functions, 15 cases); `air_emit.py`; probes; `mlir/spatial*`, `mlir/swap*` | See the details below | See the details below |
| **Independent data and placement (Phase 1)** (`80f3227`) | `phase1_kernel.py`, `test_phase1.py`, `mlir/phase1_both.mlir`, `gen_artifacts.py` | Emitted modules are identical once `x_loc` / `y_loc` are masked, and the pins equal the layout | See the details below. **It has no report**, so it most needs one |
| **Three mappings** (`e12061d`) | THREE_MAPS.md, `three_maps.py`, tests | Data, compute and placement are three ordinary `bind`s. Placement never changes locality | The wrong worker → PE claim (errata). Hop counts are a proxy |
| **Stencil** (`cf1714c`) | STENCIL_EXPERIMENT.md, `stencil.py`, tests | Five offsets plus `plan` on shifted boxes give local and remote reads, the unique halo and the pairs. Results equal NumPy in every combination | Flat only (one worker per PE); the backend's halo machinery was not used |
| **Unified explorer** (`e1f7933` → `cf1714c`) | EXPLORER.md; tabs 2 and 3 in `docs/explorer.html`; `test_explorer.py` | The page's JavaScript agrees with `bind_tree` (10 layouts) and with `stencil.report` (72 configurations) | Hand-edited into a generated file; three separate JavaScript mapping implementations |

**Spatial-layout feasibility, in detail**

- Established:
  - no new primitive is needed for regular segment → herd placement;
  - the 96-PE oracle agrees;
  - AIR's `-air-place-herds-by-token` accepted 24 pins and rejected an overlapping one;
  - `-air-flatten-segment` refuses more than one herd per segment.
- To record:
  - in the `air_emit` sample every core writes into one shared L2 buffer, so it is a structural test, not race-free (ROADMAP says so too);
  - the "placed" artifacts are identical to their inputs.

**Phase 1, in detail.** What to record:

- **`replay()` replays the layout's windows in NumPy, not the emitted module.** "Logical result correct" is a claim about the layout arithmetic, not about an executed AIR program.
- The data shape equals the PE-array shape.
- It bypasses `backends/air.py`.
- It targets `wse`.

**How to preserve the evidence without making it look like a specification:**

1. **Add a banner** at the top of each report: `Status: EXPERIMENTAL EVIDENCE — frozen at <commit>. Not the current API or design. Superseded parts: <link>. Errata: <list>.` Add errata notes; do not rewrite the body.
2. **Index the experiments.** Give each one a row in an index:
   - the question;
   - the answer;
   - the evidence;
   - what is not established;
   - the commit;
   - the command that reproduces it.

   This follows the experiment-log template in ROADMAP §13.
3. **Write a short Phase 1 record**, the one experiment without a report, from its commit message and DESIGN_REVIEW §2.1.
4. **Keep experiment code next to its report** and outside the library's test path, but add an opt-in command so it does not rot unnoticed.
5. **Make `docs/explorer.html` reproducible before moving anything** (DESIGN_REVIEW M0). Otherwise the next `gallery.py` run deletes two experiments' evidence.

---

## 6. Valuable ideas that were never implemented

Listed only. None of these is promoted into a plan here.

| Idea | Source | Why it may matter | Conflicts with current code? | Reconsider? |
|---|---|---|---|---|
| A disjoint/aliased flag per level (Legion) | NESTED_LAYOUTS | Halos at the L3 → L2 crossing; overlapping partitions | No | Yes, with access relations |
| A fit report that counts halo, gives a per-tensor breakdown and DMA/buffer-descriptor counts, flags fragmentation, and gives a soft score | NESTED_LAYOUTS | With 64 KB / 512 KB levels, "does it fit?" is the first question, and "fits" is not "fast" | Extends `fit` | Yes, once a kernel has several tensors |
| "Edge class" and "role class" inner layouts; reporting "k classes → k segments or a k-arm branch" | NESTED_LAYOUTS | Makes the AIR cost of uneven inner layouts visible | No | Yes, with tree emission |
| Virtual levels for a fabric that is not a tree (borrowing a neighbour's memtile) | NESTED_LAYOUTS (Sequoia) | NPU memtile borrowing | No | Later |
| Channel balance across `scf.if` arms; avoid 1-D herds (write `(N,1)`) | NESTED_LAYOUTS (AIR source) | Hard AIR legality rules for size-class branches | No | **Yes**: a constraint, not a feature |
| A cost-aware LPT partitioner | ML doc | Balance FLOPs or bytes, not counts | No | Maybe |
| Cuts only on a granularity (`granularity=128`) | ML doc, FEATURES ❌ | FP8 tiles, attention heads; fits the size-class machinery | No | Maybe |
| A `Partial` (pending reduction) state | ML doc, FEATURES ❌ | Needed before collectives | Collectives are on hold | Tied to the collectives decision |
| A flat-buffer (bucket) mode | ML doc | Megatron / FSDP style | No | Unlikely |
| Tile kinds (compute, memtile, shim) with per-kind capacity | REPORT gap 7 | Real NPU arrays are not uniform | Conflicts with "the domain is a uniform box" | Yes, for placement |
| Holes (reserved rows) | REPORT gap 5, DESIGN_REVIEW Q8 | Shim and memtile rows | **Conflicts** with "every element has an owner" | Requires discussion |
| Snake and other arbitrary orders via LEGO `GenP` or affine-map text | REPORT §6 | Rank orders without a table | No | As an optional front end |
| Simplify printed div/mod expressions (borrowing LEGO's rules) | REPORT §6 | `(t0 floordiv 2) floordiv 3` prints unsimplified | No | Cheap; helps readable MLIR (M7) |
| Emit `air.mpi.placement` or `#air.partition` | REPORT §5 | Existing affine consumers in the fork | No | Yes, with AIR consolidation (M6) |
| `solve` recipes for `c − t` and `(t + k) mod n` | REPORT §7.6 | Closed-form inverses for reversal and rotation (today: 2–3 guarded trips, confirmed) | No | Yes |
| Merge `plan` transfers into DMA-sized rectangles | STENCIL | Message count vs volume | No | Yes, with E3 |
| A forward placement constructor (worker → origin) | DESIGN_REVIEW Q2 | Easier to write | Must build the existing inverse view | Depends on Q2 |
| Programming-effort study (E5), cost-proxy search (E6), a second consumer such as a NumPy simulator (E8) | ROADMAP | The paper's evidence | No | Part of the research plan |
| Redistribution, with "no movement needed" detection | HANDOFF #1, FEATURES, ML doc | FlexShard shows this is what pays off in practice | No | **It was task #1 before the December change of direction**; its priority needs a decision |

---

## 7. Proposed actions (none performed)

| Action | Items |
|---|---|
| **KEEP ACTIVE** | `README.md` (library part); `docs/FEATURES.md`; the accurate docstrings (`schedule.py`, `tree.py`, `view.py`, `viz.py`); `RESEARCH_ROADMAP.md` (as a frozen research contract) |
| **UPDATE** | README (§8 out, docs index, test count, comparison caveat); FEATURES (experimental section; separate "storage vs compute layout" from compute assignment); the `mapping.py` docstring; EXPLORER.md (after the generator fix) |
| **MERGE INTO NEW DESIGN RECORD** | From DESIGN_REVIEW: §3 vocabulary, §4 problems, §11 milestones, §12 questions. From HANDOFF: invariants, conventions, pitfalls, environment. ROADMAP §13 decision log (the start of the new log). The terminology table in §4 |
| **KEEP AS EXPERIMENTAL EVIDENCE** | REPORT; THREE_MAPS (with errata); STENCIL (with a cross-reference); the EXPLORER notes; Phase 1 (with a new short record); all experiment code and tests; `mlir/` (with a note) |
| **KEEP AS HISTORICAL RATIONALE / REFERENCE** | NESTED_LAYOUTS (with an "adopted / not adopted" note); Machine_Learning_Layouts (with idea 5 marked done) |
| **ARCHIVE** | The HANDOFF snapshot (after the merge); the roadmap PDF; `probe.py` and `probe2.py` (next to REPORT); the original DESIGN_REVIEW (as a dated review) |
| **DELETE AFTER REVIEW** | Nothing. The redirect file may have external links, and the duplicated `placed.mlir` is cheap evidence |
| **REQUIRES DISCUSSION** | The source of truth for `docs/explorer.html`; the roadmap's scope vs the AIR-level scope; see §10 |

---

## 8. Recommended documentation structure

The structure follows two rules from the repository:

- **FEATURES.md stays the one status list**, so there is no competing `STATUS.md`.
- **Experiment code is interdependent**, so it moves together, flat:
  - `stencil.py` imports `three_maps.py`;
  - `phase1_kernel.py` and `gen_artifacts.py` import `spatial_proto.py`;
  - `gen_artifacts.py` writes `../explorer.html`.

```text
README.md                          library user guide (data-layout API); a paragraph and a link for unified work
AGENTS.md (or CLAUDE.md)           START HERE for any agent: invariants, conventions, environment, pitfalls, reading order
docs/
  FEATURES.md                      the ONE status list (+ an "Experimental, not library" section)
  explorer.html                    generated only (after the M0 fix)
  audit/                           this audit
  prior_art/
    NESTED_LAYOUTS.md              + header: rationale; adopted / not adopted
    Machine_Learning_Layouts.md
  unified_layout/
    README.md                      index: what is authoritative, what is evidence, what is history
    DESIGN.md                      current authoritative design: concepts, glossary, map directions, invariants
    DECISIONS.md                   dated decision log (seeded from ROADMAP §13; Q1–Q10 as they are answered)
    ROADMAP.md                     active milestones (M0–M9 reconciled with E0–E8 and the HANDOFF backlog)
    RESEARCH_PLAN.md               RESEARCH_ROADMAP.md moved here, frozen at v0.1 (amend through DECISIONS)
    experiments/                   flat; code and reports together; each report with a status banner
      INDEX.md                     one row per experiment: question, answer, evidence, not established, commit, command
      SPATIAL_FEASIBILITY.md       (= REPORT.md)
      PHASE1_PLACEMENT.md          (new, short)
      THREE_MAPS.md, STENCIL.md, EXPLORER.md
      *.py, test_*.py, mlir/
    reviews/
      2026-12-03_DESIGN_REVIEW.md
  archive/
    HANDOFF_2026-11.md
    distLayout_RESEARCH_ROADMAP_A4.pdf
```

| Need | Where |
|---|---|
| Current authoritative design | `unified_layout/DESIGN.md` + `DECISIONS.md` (library API: `README.md`) |
| Current implementation status | `docs/FEATURES.md` |
| Completed experimental evidence | `unified_layout/experiments/` (banners + INDEX) |
| Historical and superseded thinking | `reviews/`, `prior_art/`, `archive/`, the frozen `RESEARCH_PLAN.md` |
| Future work | `unified_layout/ROADMAP.md` |

**What moving files would break:**

- Every experiment sets `sys.path` with `parents[2]`; one level deeper needs `parents[3]`.
- `gen_artifacts.py` writes `../explorer.html` by relative path.
- README and EXPLORER links.
- External `raw.githubusercontent` links. The roadmap's links are pinned to `883d33b`, so they stay valid.

A lower-risk first step is to add the index, the banners and `DESIGN.md` without moving anything.

---

## 9. Recommended reading order for agents

```text
AGENTS.md (START HERE: invariants, conventions, environment, terminology warnings)
   │
   ├─ library work ──► README.md ──► FEATURES.md ──► the docstring of the module you touch ──► its tests
   │
   └─ unified-layout work
        ▼
      unified_layout/README.md   (what is authoritative, what is evidence)
        ▼
      DESIGN.md + DECISIONS.md   (current design; answered questions)
        ▼
      FEATURES.md                (what exists)
        ▼
      ROADMAP.md → pick ONE milestone
        ▼
      experiments/INDEX.md → only the experiment that milestone builds on
        ▼
      (only if needed) RESEARCH_PLAN.md for the hypothesis; prior_art/ for rationale
```

An agent should not start with the archive, the original DESIGN_REVIEW, the probe scripts or the PDF.

---

## 10. Decisions to make before cleanup

1. **Where the explorer comes from (this blocks everything else).** Either move tabs 2 and 3 into `viz.py` / `gallery.py` (DESIGN_REVIEW M0), or stop generating `docs/explorer.html`. Until then, regenerating the page destroys evidence.
2. **Scope vs the research plan.**
   - The current scope is AIR level only: L3 → L2 → L1, with no NPU lowering.
   - ROADMAP's E2, E3 and E6 assume execution and cycles (SpaDA, hardware).
   - Decide whether those criteria become "static / plan only", or whether the scope widens.
3. **Which plan orders the work?** The candidates are HANDOFF (redistribution first), DESIGN_REVIEW (M0 → M9) and ROADMAP (weekly E0 → E8). Also decide whether redistribution, the November #1 task, is deferred, folded into E4, or dropped.
4. **Which names to fix in `DESIGN.md`:**
   - "PE" (logical) vs "worker" vs physical PE;
   - the two meanings of "placement";
   - `Layout.level` as memory vs hierarchy name (Q7);
   - herd coordinates (Q5);
   - axis orientation;
   - "storage vs compute layout" vs "compute assignment".
5. **Hierarchy depth.** Keep trees of any depth (as implemented), or treat depth two (NESTED_LAYOUTS; L3 → L2 → L1) as the supported contract?
6. **DESIGN_REVIEW Q1–Q10.** Which "leanings" become decisions? At minimum Q1 (container or convention), Q2 (placement direction) and Q8 (holes).
7. **External audits.** ROADMAP cites an AIR source audit (fork `spatialair`, commit `821dcbd7`) and a SpaDA audit that are not in the repository, and REPORT says it could not find them. Bring them in, or label them as external references.
8. **Name of the start-here file:** `AGENTS.md`, `CLAUDE.md` (loaded automatically by Claude Code), or a rewritten `HANDOFF.md`.
9. **The README comparison table.** It rates PartTensor and Spensor, which NESTED_LAYOUTS could not verify. Keep it with a caveat, cite sources, or drop those columns.
10. **Experiment tests.** Should they get an opt-in command or marker? And should someone rerun `test_phase1.py` and the AIR suite on a compute node to close E0?
