# Phase 3: Reconcile

Run this after all approved tools have written their output.

1. Re-run the contextprint audit. Fix every `conventions` finding the tools caused:
   - restated contract value: replace it with a link to the contract;
   - value conflict: do not pick a side; move it to `## Open questions` in the generated skill;
   - not routed: add the missing line under `## Conventions` in AGENTS.md (only if AGENTS.md exists).
2. Overlap: if the same rule appears in two generated skills (for example error handling in `patterns` and
   `test-patterns`), keep it in the skill of the domain it belongs to and link from the other.
3. Run `plan.py` again. Every row you ran should now be `ok` or `review`.

Do not edit requirements, ADRs, specs or contracts in this phase. Problems there become open questions.
