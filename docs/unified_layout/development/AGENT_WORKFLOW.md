# Per-stage agent workflow

This file adds the milestone protocol to root [`AGENTS.md`](../../../AGENTS.md). It does not restate or override it: repository conventions (tests as specification, `NotImplementedError` for unsupported input, lazy AIR imports, the generated explorer page, vocabulary, commit style, commit/push only when asked) come from `AGENTS.md`; commands and environments come from [`docs/DEVELOPMENT.md`](../../DEVELOPMENT.md). If this file and `AGENTS.md` ever disagree, `AGENTS.md` wins and this file should be fixed.

## Prompt for a fresh session

> Read AGENTS.md and the unified-layout development workspace. Work only on `<numbered-folder>/TODO.md`.

That is enough. The agent then reads, in order: `AGENTS.md` → `docs/FEATURES.md` → `development/README.md` → `DESIGN_RECORD.md`, `DECISIONS.md`, `ROADMAP.md`, `STATUS.md`, this file → the selected `TODO.md` → the modules, tests and experiments it lists.

A longer form, if wanted: *First inspect the current checkout and prerequisites. Identify what already exists, what needs a decision, and the smallest change. If the task requires an unresolved design choice or its prerequisites are incomplete, report the blocker rather than implementing downstream features. Otherwise implement the agreed scope, write readable examples/tests, run relevant checks, update the task and status/decision records, and stop. Do not automatically begin the next stage.*

## Workflow

1. **Orient.** Check branch, working tree and current commit; preserve unrelated user changes. Check `STATUS.md` for prerequisites and `DECISIONS.md` for the open questions the TODO names.
2. **Reconcile.** Read the TODO's "Existing infrastructure" section and confirm it against the current code; it may be stale. Identify already implemented pieces. Do not create duplicate primitives, and do not assume a feature is absent because its name differs.
3. **Propose before public API changes.** Present concrete before/after examples, alternatives, compatibility effects (O21) and exact semantics, and **stop for the user's decision**. A design-only task means no production implementation. Record the decision in `DECISIONS.md` (date, ID, alternatives, rationale, implications, approval, evidence).
4. **Implement only what was approved.** A small focused change; tests first or with the change (AGENTS.md); existing test frameworks and style; clear code over abstraction. A library feature updates `docs/FEATURES.md` in the same commit.
5. **Verify.** Run the commands in `docs/DEVELOPMENT.md` that cover the change, at least `python3 -m pytest -q` and `python3 -m pytest -q docs/unified_layout`. Record commands, environment and pass/fail/skip counts. A skipped AIR or browser test is reported as skipped, never as passing. Keep AIR evidence levels separate: module construction, AIR verification, pass execution, backend lowering, hardware execution. Regenerate generated artifacts with their commands; never hand-edit `docs/explorer.html`.
6. **Record.** Update the TODO's checklist and notes, `STATUS.md` (milestones only) and `DECISIONS.md`. State whether completion criteria were met. Do not rewrite `DESIGN_RECORD.md` or archived evidence silently; corrections are dated notes.
7. **Commit only if asked** (AGENTS.md): one logical change, a small title and short bullets. Push only if asked.
8. **Stop.** Do not start another milestone, add benchmark workloads, model costs, or build search or autotuning.

## Completion report template

- Selected stage and current commit
- Summary of actual changes and reuse
- API examples and documented semantics
- Tests run and skipped (with reasons and environment)
- Artifacts: paths and regeneration commands
- Remaining limitations, proposed decisions and blockers
- Completion criteria met / not met
- Suggested next task, awaiting explicit selection
