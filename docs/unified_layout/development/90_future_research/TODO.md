# 90 — Deferred research directions

**Status:** Deferred; not authorized.

Read root [`AGENTS.md`](../../../../AGENTS.md) and [`docs/FEATURES.md`](../../../FEATURES.md), then [`../DESIGN_RECORD.md`](../DESIGN_RECORD.md), [`../DECISIONS.md`](../DECISIONS.md), [`../ROADMAP.md`](../ROADMAP.md), [`../STATUS.md`](../STATUS.md) and [`../AGENT_WORKFLOW.md`](../AGENT_WORKFLOW.md). This file is a task specification, not permission to start.

## Prerequisites
Separate explicit approval after stable abstraction.

## Objective
Preserve longer-term ideas without authorizing implementation.

## Work to perform when selected
Possible future study: symbolic/parametric configuration families, constraint-driven search and pruning, equivalence/deduplication, external autotuner, performance modeling, hierarchical locality, temporal scheduling, more general access relations and workloads, broader sparse/unstructured role coverage, additional backends, formal related work (polyhedral/LEGO/ISL), quantitative evaluation and paper. Revisit scope and novelty only after a stable implementation.

## Deliverables and tests
Research questions and priorities; no code deliverables now.

## Completion gate
Remain deferred. Do not implement these tasks merely because they are documented.

## Pointers (added 2026-12-04)

Background only. None of these documents authorizes work.

- `docs/Machine_Learning_Layouts.md`: ideas 1–4 are not done.
- `docs/NESTED_LAYOUTS.md`: hierarchical partitioning in other systems.
- `docs/archive/RESEARCH_ROADMAP.md` and its PDF: superseded research plan.
- `docs/unified_layout/REPORT.md` §6: LEGO assessment.
- Design record §9: relation to polyhedral compilation and reading leads.
- Possibly landing here, if the user decides: redistribution (O23) and compute replication (O24).

## Execution checklist
- [ ] Inspect existing implementation and reconcile prior work.
- [ ] Identify design decisions, supported cases, and smallest required change.
- [ ] Review proposed public API/semantics before implementation, if changes are necessary.
- [ ] Implement only approved scope and add focused examples/tests, if authorized.
- [ ] Record actual results, limitations, changed files and evidence.
- [ ] Update `../STATUS.md` and `../DECISIONS.md`; stop at this task.

## Notes and evidence
_To be filled when this task is selected. Record code locations, design choices, tests and commit references here._
