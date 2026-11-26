---
name: modernprint
description: Plans and drives modernization of Java and Kotlin repositories and services (JDK upgrade, Spring Boot 2 to 3 and jakarta, dependency and CVE updates, Java to Kotlin, Kotlin upgrade, legacy framework swap such as EJB/Struts/JSF, monolith decomposition, cloud-native readiness) without losing business intent. Phase 0 vets and installs tools, Phase 1 (default) writes draft discovery and plan documents with requirement IDs, business rules and a slice plan, Phase 2 produces OpenRewrite dry-run patches, Phase 3 migrates one approved slice behind test gates. Use when asked to modernize, upgrade, migrate or assess a legacy Java/Kotlin codebase.
---

# modernprint

Modernize a Java/Kotlin repository in small, verified slices. The business behaviour must survive the migration:
every requirement is traced to its source code and to a test before any code changes.

`SKILL_DIR` = the directory containing this file. Generated documents follow
[references/generated-output.md](references/generated-output.md): provenance line, `(observed n/m)` or `(inferred)`
labels, links to contracts instead of copied values, about 200 lines per file.

## Scope

This version supports Java and Kotlin (JVM) repositories only. Other languages will be added later. If
the inventory finds no Maven or Gradle build and no Java or Kotlin sources, stop after Phase 0. Tell the user
that modernprint does not support this stack yet, and suggest blueprint/contextprint for the context layer.

## Arguments

| Argument | Values | Default |
|---|---|---|
| `--phase` | `0` doctor, `1` discovery, `2` dry-run, `3` migrate | `1` (runs Phase 0 checks first) |
| `--goal` | `auto` or a comma list of `jdk, boot3, deps, kotlin-convert, kotlin-upgrade, framework-swap, decompose, cloud-native` | `auto` |
| `--module` | a sub-path, for multi-module repos | repo root |
| `--slice` | an approved slice ID from `08-migration-plan.md` (Phase 3 only) | none; Phase 3 refuses without it |
| `--target-java` | 17, 21, … | 21 |
| `--arch-detail` | `big-picture` (system context + containers) or `overview` (adds modules, layers, one main flow; no classes) | `big-picture` |
| `--arch-rules` | flag: also draft ArchUnit boundary rules in `<out>/architecture/` | off |
| `--out` | output folder | `modernization/` |
| `--graph` | a graphify output dir, or `none` (optional code knowledge graph, see [references/graph-input.md](references/graph-input.md)) | auto-detect `./graphify-out` |

`auto` selects goals the inventory marks `yes`. Goals marked `consider` are listed for the user; they never run
unless the user names them. `kotlin-convert` and `decompose` are always opt-in.

## Hard rules

1. Phases run in order. Phase 2 needs Phase 1 documents; Phase 3 needs approved Phase 1 documents, a Phase 2
   baseline and a slice the user approved by ID. If a prerequisite is missing, stop and say which.
2. Phases 0–2 never change source, build or test files. They write only under `--out`.
3. Never install a tool without asking. Never install `optional-manual` tools.
4. Do not invent business rules. Every requirement and rule cites a file and symbol, or is labelled
   `(needs confirmation)` and listed in open questions.
5. Do not edit or delete existing tests to make a migration pass. A test change needs an ADR that says why.
6. Prefer deterministic recipes (OpenRewrite) over hand edits. Hand edits or LLM edits fix only what recipes leave.

## Phase 0: doctor (always runs first, read-only unless the user agrees to installs)

1. `python3 "$SKILL_DIR/scripts/inventory.py" --root . --out <out>/inventory.json`, then the same with
   `--format md --out <out>/00-inventory.md`. Pass `--graph <dir|none>` through; when a graph is found the
   inventory gains a `graph` block (package dependencies, cycles, hubs, freshness). Without one, nothing changes.
2. Show the goals table (yes / consider / no, with reasons). Ask the user to confirm or change the goal list.
3. `python3 "$SKILL_DIR/scripts/doctor.py" --root . --goals <list> --target-java <n>`. Show the table.
4. For each missing `required` or `adopt` tool, ask once (one question listing all of them). Install only the
   approved ones with `doctor.py --install <tool,...>`. Tools that need a version choice (JDKs) are installed
   by the user or by you after they pick the exact version from `sdk list java`.
5. Tool choices and reasons: [references/toolchain.md](references/toolchain.md). If the user asks for a tool
   marked avoid there, say why it is marked and continue only if they insist.

## Phase 1: discovery and draft plan (default; no code changes)

Read [references/phase1-discovery.md](references/phase1-discovery.md) before starting.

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
   goal, scope, recipe IDs from [references/goals.md](references/goals.md), gates, rollback. With a graph, add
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
then merge into one index. See "Large repositories" in the discovery reference.

Templates for every document: [references/templates/](references/templates/). The output set:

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

## Phase 2: dry run (no code changes)

Follow [references/phase2-recipes.md](references/phase2-recipes.md). For each slice in the plan:
run OpenRewrite `dryRun` with the slice's recipes, save the patch to `<out>/patches/<slice>.patch`, and record
files touched and what the recipes did not cover. Also run the dependency report, OSV-Scanner and `jdeprscan`
where the goals need them. Update `08-migration-plan.md` with real numbers and `07-risks.md` with findings.
Capture the baseline: build, all tests, coverage, PIT on slice packages, OpenAPI and schema snapshots.

## Phase 3: migrate one slice (guarded)

Follow [references/phase3-migration.md](references/phase3-migration.md). Phase 3 in this version runs only when
the user names an approved slice ID. Steps: a clean branch, then characterization tests for the slice,
committed separately. Then apply the recipes, fix what is left, and run the gates. Do not start the next slice
without the user.

Gates (every one must pass, otherwise revert the slice and report):
1. No existing test was edited or deleted, unless an ADR in `<out>/adr/` allows it. Recipe-made import and
   namespace rewrites (for example `javax` → `jakarta`) are allowed; assertions and test data never change.
2. The build and all tests pass, including the new characterization tests.
3. Line coverage did not drop. The PIT mutation score on touched packages did not drop.
4. The OpenAPI and DB schema diff is empty, or every change is listed in the slice ADR.
5. Every REQ in the slice's scope maps to at least one passing test.

## Optional: Spec Kit bridge

If the user wants a spec-driven flow per slice, see [references/speckit-bridge.md](references/speckit-bridge.md).
Spec Kit is optional and installed only on request.

## Final message

List the files written, the goals selected, missing tools, the number of REQs (observed vs needs confirmation),
rules, slices, TD items, pilot candidates and open questions. Say clearly that every document is a draft for
review. Make no claims about time or token savings.
