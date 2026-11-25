# Phase 3: migrate one approved slice (guarded)

Status in this version: documented and guarded. Run it only when the user names an approved slice ID from
`08-migration-plan.md`, and `<out>/README.md` records Phase 1 as approved and a Phase 2 baseline exists.

## Preconditions (check, then stop if any fails)

- The worktree is clean (`git status --porcelain` is empty).
- The slice exists, is approved, and its predecessors are done.
- The baseline in `06-test-baseline.md` matches the current commit, or is refreshed now.
- The JDK for the slice's target is installed.

## Loop for one slice

1. `git switch -c modernize/<slice-id>`.
2. **Characterization first.** Add the tests listed for the slice's REQs in `06-test-baseline.md`, against the
   old code. They must pass before any migration change. Commit: `test(<slice>): characterize REQ-…`.
3. **Deterministic change.** Run the slice's OpenRewrite recipes with `run` (not `dryRun`). Commit:
   `refactor(<slice>): apply <recipe ids>`.
4. **Residue.** Fix what the recipes left, to the smallest diff that compiles and passes. Do not reformat
   unrelated code. Commit: `fix(<slice>): …`.
5. **Gates.** Run all of them. If one fails, try at most two targeted fixes. Then stop, revert to the
   characterization commit, and report what failed.
6. **Record.** Update `08-migration-plan.md` (slice status, commits, gate results) and `06-test-baseline.md`
   (new baseline). Then ask the user before starting the next slice.

## Gates

| # | Gate | How to check |
|---|---|---|
| 1 | Existing tests unchanged | `git diff <base>..HEAD --stat -- '*Test*' '*/test/*'` shows only added files, or changes covered by an ADR. Mechanical changes made by a recipe are allowed when the recipe's commit contains only them: namespace and import rewrites (`javax` → `jakarta`), and test-framework migration (JUnit 4 → 5) in a slice that is just that recipe. Assertions, test data and test names must not change. Check with `git diff <characterization-commit>..<recipe-commit> -- '*/test/*'`: every changed line must be an import, a package or an annotation that the recipe rewrote |
| 2 | Build and tests pass | full build, including the characterization tests; the number of passing tests does not go down |
| 3 | Coverage and mutation | line coverage ≥ baseline; PIT score on touched packages ≥ baseline |
| 4 | Contracts | OpenAPI and schema snapshots diff clean, or every change is listed in the slice ADR |
| 5 | Traceability | every REQ in scope is linked to at least one passing test in `02-requirements.md` |

## Never

- Delete, skip (`@Disabled`, `@Ignore`) or loosen assertions in tests to pass a gate.
- Mix a framework upgrade with a behaviour change in one slice.
- Push, merge or deploy. Phase 3 ends with a local branch and a report.
