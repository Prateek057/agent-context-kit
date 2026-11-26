# Decisions: modes, sources and phase 4b

## Purpose
A convention is either **decided** (a decision document says so) or **observed** (counted in code). The patterns
skill shows which is which. When they conflict, the decision wins for new code and the observed habit is labelled
legacy. Nothing is invented to fill gaps.

## Modes

| Mode | When | Source of conventions |
|---|---|---|
| `observe` | no decision documents found, enough code per subtype | code counts (phases 1–4) |
| `from-decisions` | greenfield (sparse repo), or the user asks | decision documents and named reference examples |
| `with-decisions` | default whenever decision documents exist | code counts, then checked against decisions in phase 4b |

Default (no `--mode` given): `with-decisions` if any decision source below exists, else `observe`. If the repo is
sparse (see below) and decision documents exist, suggest `from-decisions`. Without decision documents the output is
the same as codeprint 2.0.

## Sources and precedence

Check these in phase 1 and record what you found. A higher source wins when two disagree.

1. Accepted ADRs (`adr/`, `decisions/`, `docs/adr/`, `modernization/adr/`, status accepted).
2. `architecture.md` (and `modernization/04-architecture-target.md` once Phase 1 is approved).
3. Specs and contracts: link only, never copy values.
4. Tech-debt items (`modernization/10-tech-debt.md`) and "Boundaries to keep" (AR-IDs). These only mark code as
   legacy; they don't define a convention by themselves.
5. Enforced tooling config (ArchUnit rules, Checkstyle, detekt, ktlint, Spotless, ESLint and similar). It counts as
   decided because the build enforces it. Config that exists but is not run by the build is only a hint.

Status rules:
- An ADR with status `proposed` is never decided. Show it as a proposed target: `(proposed: ADR-005)`.
- Superseded, rejected or deprecated ADRs are ignored. If an ADR has no status, treat it as proposed and add an
  open question.
- If two sources at the same level disagree, do not pick one. Add an open question.

## Sparse-repo check (phase 1)

Count application-code files per subtype. If most subtypes have fewer than about 3 files, report "too little code
to observe conventions". Then:
- decision documents exist: suggest `--mode from-decisions`;
- no decision documents: suggest running contextprint first to draft architecture and ADRs.

Do not silently produce a thin observed skill. Continue only if the user confirms or passed a mode.

## Phase 4b: check against decisions

Runs after extraction (phase 4) in `with-decisions` mode. For each observed convention:

| Case | Output |
|---|---|
| Matches a decision | `(observed 9/12, decided: ADR-003)`. The other files are listed as legacy variants. |
| No decision covers it | stays `(observed n/m)` |
| Conflicts with a decision, tech-debt item or AR rule | moves to **Legacy, don't extend**, with the target convention next to it |
| Decision exists, nothing observed yet | to-be only: `(decided: ADR-x; not yet in code)` |
| Only a proposed ADR covers it | keep the observed label; add the target as `(proposed: ADR-x)`. Do not mark the code legacy. |

The majority does not win automatically. When the majority conflicts with a decision, it is labelled legacy.

A tech-debt item alone marks code as legacy, but if no decision names the replacement, write the target as
"undecided, ask" instead of choosing one.

## from-decisions (greenfield)

Fill the same sections as `output-format.md` from decision documents, with `(decided: ...)` labels.
- **Reference example.** If an ADR names a reference file, it becomes "Copy from". Otherwise there is none; never
  pick one yourself.
- **Later runs.** Once code exists, `with-decisions` reports drift, e.g. "ADR-004 says problem+json; 2/6 handlers
  return a custom error object".

## Undecided list

In `from-decisions` and `with-decisions`, check these concerns for each relevant subtype:

- errors
- logging
- DI (dependency injection, wiring)
- validation
- persistence
- naming
- package layout

For each concern with no decision and no clear observed convention, write one line under
`## Undecided (agent: ask, don't choose)`. This tells the agent to ask instead of improvising, and gives the team a
list of decisions to make. In `with-decisions`, a concern with a clear observed convention and no decision stays
observed; it is not undecided.

## Rules

- codeprint never writes ADRs and never edits decision documents. Missing decisions go to "Undecided" and open
  questions.
- No quality judgment without a source. codeprint does not decide that a pattern is bad; a decision document, a
  tech-debt item or enforced tooling must say so.
- `decided` always links the document (and section, if there is one) that actually states it.
- No values copied from decision documents; link them (`generated-output.md` §5).
- No changes to code or config.
