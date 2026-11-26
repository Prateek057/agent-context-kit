# Phase 1: procedure, output set and approval

Read this when Phase 1 starts (the default phase). It is the order of work; how to write each document (where to
look, sampling, labels, architecture levels, debt, priorities) is in [phase1-discovery.md](phase1-discovery.md).
Phase 1 makes no code changes and writes only under `<out>`.

1. **Context layer first.** If the `blueprint` skill is installed, run its plan step and let the user choose what
   to run (contextprint audit, codeprint, testprint, infraprint). Reuse what exists; do not duplicate it. If
   blueprint is missing, read `AGENTS.md`, `REQUIREMENTS.md`, `docs/`, ADRs and contracts directly.
2. **Capabilities and processes.** From the inventory routes, listeners, scheduled jobs and entities, group the
   code into business capabilities. For each capability trace one or more processes:
   entry point → steps → state changes → side effects (DB, messages, external calls).
3. **Requirements.** Write REQ-IDs. If `REQUIREMENTS.md` exists, reuse its IDs and add only missing ones (mark
   them new). Each REQ cites source (`file:symbol`), the tests that cover it, and an evidence label.
4. **Business rules.** Put validations, limits, state transitions, calculations and error mappings into
   `<out>/contracts/rules.yaml`, with a link to the REQ and the source line. Copy the value as the code has it;
   do not round or paraphrase.
5. **Architecture.** Big picture first, at the level `--arch-detail` sets (default: system context and
   containers as Mermaid diagrams, no classes). Write current and target architecture for the selected goals,
   with the "boundaries to keep" (AR-IDs), and one ADR proposal per real decision (`<out>/adr/`). With
   `--arch-rules`, also draft `<out>/architecture/ArchitectureRulesTest.java` and `archunit.properties` from the templates.
   If the inventory has a `graph` block, use its package dependencies and cycles as evidence for containers and
   boundaries (what is), labelled per the graph reference; the target stays what should be.
6. **Contracts capture plan.** How to freeze external behaviour before migrating: OpenAPI from the running app
   (springdoc or springfox), DB schema from migrations (Flyway/Liquibase) or SchemaSpy, message schemas.
7. **Test baseline.** Coverage per REQ, gaps, the characterization tests to add first (ApprovalTests or
   snapshot-style for endpoints and batch outputs), and a PIT baseline on the packages that each slice touches.
8. **Risks, migration plan, open questions.** Slices are small and independently shippable. Each slice lists
   goal, scope, recipe IDs from [goals.md](goals.md), gates, rollback. With a graph, add
   the impact of each slice (`graphify affected <entry class>`), cited with the graph commit. Slices stay
   package/domain based; graph communities are never slices.
9. **Technical debt and priorities.** From the inventory code signals (hotspots, largest files, package cycles,
   debt signals) and the files behind them, write `10-tech-debt.md` (TD-IDs with evidence, impact, effort). Score
   slices and TD items in `11-priorities.md` (a heuristic, set with the team) and propose 2–3 pilot candidates.
10. **Review and learnings.** Generate `review-session.md` (60–90 min agenda from 09, 07, 10). Start
    `12-learnings.md` for the engagement log: self-reported, no client code, shareable after review.
11. **Route.** If `AGENTS.md` exists, add one line under `## Conventions` pointing to `<out>/README.md`. Never
    create `AGENTS.md`.

Large repositories: run Phase 1 per module with `--module`, one subagent per module where the host supports it,
then merge into one index. See [Large repositories](phase1-discovery.md#large-repositories) in the discovery reference.

Templates for every document: [templates/](templates/). The output set:

```
<out>/README.md  00-inventory.md  01-capabilities.md  02-requirements.md  03-architecture-current.md
<out>/04-architecture-target.md  05-contracts-capture.md  06-test-baseline.md  07-risks.md
<out>/08-migration-plan.md  09-open-questions.md  10-tech-debt.md  11-priorities.md  12-learnings.md
<out>/review-session.md  adr/ADR-NNN-*.md  contracts/rules.yaml  inventory.json
<out>/architecture/ArchitectureRulesTest.java  archunit.properties   (only with --arch-rules)
```

Then ask the user to review `02-requirements.md`, `contracts/rules.yaml`, `08-migration-plan.md`,
`10-tech-debt.md`, `11-priorities.md` and `09-open-questions.md` (the review session covers them). Phase 1 is
approved when the user says so; record it in `<out>/README.md`.
