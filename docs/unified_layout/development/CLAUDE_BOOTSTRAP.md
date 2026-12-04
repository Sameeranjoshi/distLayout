# Prompt for Claude: install the distLayout development scaffold

> **Status: Completed record.** This installation prompt was carried out on 2026-12-04; results are in [`INSTALLATION_REPORT.md`](INSTALLATION_REPORT.md). Do not run it again. For milestone work use [`AGENT_WORKFLOW.md`](AGENT_WORKFLOW.md); repository conventions are in root [`AGENTS.md`](../../../AGENTS.md), which takes precedence over anything below. Paths below were updated at installation: the design review is now [`docs/archive/DESIGN_REVIEW.md`](../../archive/DESIGN_REVIEW.md).

We have completed initial unified-layout feasibility experiments and discussed the abstraction in detail. I am providing a repository-ready documentation bundle. Preserve this discussion and prepare the project for small, individually selected development tasks.

## Scope for this session: scaffolding only

1. Inspect the current repository, working tree, latest commits, `docs/unified_layout/`, `docs/archive/DESIGN_REVIEW.md`, the existing package/test/example directories and explorer generator. Do not discard unrelated changes.
2. Place the supplied `development/` directory under `docs/unified_layout/`. If a file already exists, compare and reconcile; do not overwrite valuable prior work. Keep experiment reports and the earlier design review intact. If needed, adjust cross-references to match actual filenames, recording changes.
3. Verify the scaffold contains the design record, decision log, roadmap, status file, agent workflow and numbered TODO directories. Check that prerequisites and links make sense. Mark prior milestones complete only when actual evidence exists. Record whether earlier M0 baseline fixes have already landed.
4. Map each future task to likely existing package/module/test/example locations. Record the mapping in `STATUS.md` or task TODOs. Do not create parallel core implementations or rename existing code. The numbered directories are documentation/task folders, not the future Python import structure.
5. If an existing documentation index or repository README has an appropriate location, add one small link to the development workspace. Avoid unrelated edits. If you think source-level placeholder folders are useful, propose their locations and purpose; do not create empty importable modules or stub APIs with misleading behavior yet. The TODO files are tracked placeholders already.
6. Report changed files, any differences from the bundle, current baseline evidence and blockers. If Git workflow permits, prepare one documentation-only commit (AGENTS.md: commit only when asked; do not push without authorization). Stop here.

## Design constraints to preserve

- One generic Map abstraction, multiple independent instances; decompositions and maps independently controllable at every hierarchy level.
- Prefer `Layout(decomposition, mapping)` and named operations; exact signatures remain subject to source review.
- No mandatory monolithic LayoutConfig or new execution representation.
- Keep expressibility, verification, constraints, transformations, visualization, queryability, composition, serialization and AIR lowerability in view.
- Reuse existing distLayout and AIR Python infrastructure; preserve existing features.
- No matmul, new workloads, cost models, heuristics, search, autotuning, new dialect or speculative dependencies.

The purpose is durable project context, not implementation. In a later session I will say: "Read the development workspace and implement only folder 01_domains_decomposition/TODO.md" (or another selected stage). The TODO must carry enough context to start without reconstructing the old conversation. If an API decision is open, propose it first and stop for review.
