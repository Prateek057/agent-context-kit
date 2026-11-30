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

`--phase`, `--goal`, `--module`, `--slice`, `--target-java`, `--arch-detail`, `--arch-rules`, `--out`, `--graph`,
`--sample`. Values, defaults and how `--goal auto` picks goals: read [references/arguments.md](references/arguments.md)
whenever the user passes a flag or asks what one does.

## Hard rules

1. Phases run in order. Phase 2 needs Phase 1 documents; Phase 3 needs approved Phase 1 documents, a Phase 2
   baseline and a slice the user approved by ID. If a prerequisite is missing, stop and say which.
2. Phases 0–2 never change source, build or test files. They write only under `--out`.
3. Never install a tool without asking. Never install `optional-manual` tools.
4. Do not invent business rules. Every requirement and rule cites a file and symbol, or is labelled
   `(needs confirmation)` and listed in open questions.
5. Do not edit or delete existing tests to make a migration pass. A test change needs an ADR that says why.
6. Prefer deterministic recipes (OpenRewrite) over hand edits. Hand edits or LLM edits fix only what recipes leave.

## Phases

Run them in order. Before each phase, read its reference; it holds the steps.

| Phase | What it does | Read first |
|---|---|---|
| 0 doctor | inventory, goals table, tool check; always runs first, read-only unless the user agrees to installs | [references/phase0-doctor.md](references/phase0-doctor.md) |
| 1 discovery (default) | draft documents under `--out` (REQs, rules, architecture, plan, debt, priorities); no code changes | [references/phase1-procedure.md](references/phase1-procedure.md) (steps, output set, approval), then [references/phase1-discovery.md](references/phase1-discovery.md) (how to write each document) |
| 2 dry run | OpenRewrite dry-run patches per slice, reports, test and contract baseline; no code changes | [references/phase2-recipes.md](references/phase2-recipes.md) |
| 3 migrate | one slice the user approved by ID, behind gates, on a local branch; never the next slice without the user | [references/phase3-migration.md](references/phase3-migration.md) (preconditions, loop, gates) |

Other references, read when needed:
- [references/goals.md](references/goals.md): signals, recipes and risks per goal, and the slice order. Read when
  confirming goals or writing slices.
- [references/toolchain.md](references/toolchain.md): vetted tools (adopt, optional, avoid). Read when a tool is
  missing or the user asks for one.
- [references/graph-input.md](references/graph-input.md): rules for an optional graphify graph. Read only when
  `./graphify-out` exists or `--graph` is passed.
- [references/templates/](references/templates/): one template per Phase 1 document. Read the one you are writing.

## Optional: Spec Kit bridge

If the user wants a spec-driven flow per slice, see [references/speckit-bridge.md](references/speckit-bridge.md).
Spec Kit is optional and installed only on request.

## Final message

List the files written, the goals selected, missing tools, the number of REQs (observed vs needs confirmation),
rules, slices, TD items, pilot candidates and open questions. Say clearly that every document is a draft for
review. Make no claims about time or token savings.
