<!-- generated-by: modernprint <version> | commit: <sha> | date: <YYYY-MM-DD> | sampled: <n> files (sample: <level>) | status: draft, review before relying on it -->

# Migration plan

Order follows references/goals.md. Every slice builds and passes the gates on its own.

| Slice | Goal | Scope | Recipes / method | REQs in scope | Gates | Rollback | Effort | Status |
|---|---|---|---|---|---|---|---|---|
| S0 | baseline | build | add JaCoCo, PIT, characterization tests | all | 2 | revert | S (inferred) | proposed |
| S1 | | | | | 1-5 | revert branch | | proposed |

Dry-run results (Phase 2): files changed, residue, patch link per slice.

Graph impact (only with `--graph`): per slice, files from `graphify affected <entry class>`, labelled `(observed, graph @ <sha>, fresh|stale)`.
