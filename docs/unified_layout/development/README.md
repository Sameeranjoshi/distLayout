# Unified layout development workspace

> **Status: Active development workspace.** Installed on 2026-12-04 (see [`INSTALLATION_REPORT.md`](INSTALLATION_REPORT.md)). It plans and records work; it does not by itself authorize implementation.

Start here in every unified-layout session, **after** root [`AGENTS.md`](../../../AGENTS.md), which holds the repository-wide conventions (tests, commits, invariants, vocabulary). This directory is a documentation-first scaffold, not a proposed Python package layout: the numbered directories are task folders, never import paths.

## Which document says what

| Question | Authority |
|---|---|
| What actually exists | The code and its tests |
| Library feature inventory | [`docs/FEATURES.md`](../../FEATURES.md) (the only feature list) |
| Why the design is what it is | [`DESIGN_RECORD.md`](DESIGN_RECORD.md) (preserved discussion, historical) |
| What has been decided, and what is still open | [`DECISIONS.md`](DECISIONS.md) |
| Milestone order | [`ROADMAP.md`](ROADMAP.md) |
| Milestone progress | [`STATUS.md`](STATUS.md) (milestones only, never features) |
| Scope of one selected task | its numbered `TODO.md` |
| How a session runs | [`AGENT_WORKFLOW.md`](AGENT_WORKFLOW.md) |
| Experiment results | [`../EXPERIMENTS.md`](../EXPERIMENTS.md) and the reports it indexes (evidence, not specification) |
| Historical context | [`docs/archive/`](../../archive/README.md), including [`DESIGN_REVIEW.md`](../../archive/DESIGN_REVIEW.md) (not instructions) |
| Commands and environment | [`docs/DEVELOPMENT.md`](../../DEVELOPMENT.md) |

When two documents disagree, the higher row wins, and the lower one should be corrected in the same commit.

## Files

- `DESIGN_RECORD.md`: preserved December 2–3 discussion and research design.
- `DECISIONS.md`: agreed direction and unresolved questions, each tied to a milestone; append revisions.
- `ROADMAP.md`: dependency-ordered milestones, and how they relate to the archived design review's M0–M9.
- `STATUS.md`: milestone progress, evidence, blockers and the next authorized task.
- `AGENT_WORKFLOW.md`: the session protocol and prompt.
- `CLAUDE_BOOTSTRAP.md`: the installation prompt (completed; kept as a record).
- `INSTALLATION_REPORT.md`: what installation changed and found.
- `00_baseline/` … `10_examples_stability/`, `90_future_research/`: one `TODO.md` each, with prerequisites, existing infrastructure, gaps, boundaries and acceptance criteria.

## Rules for this workspace

- Select one numbered folder at a time. Numbering is a review order, not a deadline.
- Keep experiment reports, code, tests and archived documents where they are; do not overwrite them.
- Do not create public APIs or empty production modules until the relevant design has been reviewed and approved.
- Keep test files out of this directory: `pytest docs/unified_layout` would collect them.
