# Optional: Spec Kit bridge

Spec Kit is a forward, spec-driven workflow. Our documents do the brownfield extraction. Spec Kit can then
drive one slice at a time. Use it only if the user asks.

## Install into the target repo (after consent)

```bash
uvx --from git+https://github.com/github/spec-kit.git@v1.4.4 specify init --here --integration agy --script sh
```

Use `--integration claude`, `gemini` or `codex` for other hosts. This writes `.specify/` and the
`speckit-*` skills into the repo. Do not install community extensions; they are not vetted.

## Mapping

| Spec Kit step | Feed it from | Keep in sync |
|---|---|---|
| constitution | `AGENTS.md`, accepted ADRs, the hard rules in modernprint's SKILL.md (no test weakening, gates) | link, do not copy |
| specify | one slice from `08-migration-plan.md` plus its REQs from `02-requirements.md` | FR-### ↔ REQ-ID: write the REQ-ID in each FR line |
| clarify | `09-open-questions.md` items for the slice | answers go back into 09 and the REQ |
| plan | `04-architecture-target.md`, the slice ADR, recipe IDs from goals.md | the ADR stays the decision record |
| tasks | the Phase 3 loop (characterize, recipes, residue, gates) | |
| analyze / checklist | gates from phase3-migration.md | |
| implement | Phase 3 for that slice | gate results recorded in 08 |

The REQ-IDs and `contracts/rules.yaml` stay the source of truth. If Spec Kit output contradicts them, the
contradiction is an open question, not an edit to the contract.
