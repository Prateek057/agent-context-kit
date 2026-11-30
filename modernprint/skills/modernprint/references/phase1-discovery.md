# Phase 1: discovery without losing business intent

The goal is a reviewable record of what the system does today, before anything changes. Keep two things apart:
**what the business needs** (requirements, rules) and **how the code does it today** (architecture, inventory).
A migration may change the second and must keep the first.

## Where to look, in this order

1. Existing documents: `AGENTS.md`, `REQUIREMENTS.md`, `docs/`, ADRs, `contracts/`, OpenAPI files, READMEs.
   Existing IDs win; do not renumber them.
2. Tests: test names and assertions are the best evidence of intended behaviour. A behaviour asserted in a test
   is `(observed)`. A behaviour seen only in code is `(observed in code, untested)`.
3. Entry points from `inventory.json`: `sources.routes`, listeners (`kafka_listener`, `jms_listener`,
   `rabbit_listener`, `ejb_mdb`), `scheduled`, Struts actions, JAX-RS resources, CLI mains.
4. Domain model: `sources.entities`, enums with states, DB migrations (constraints and defaults are rules).
5. Configuration: `application*.properties|yml` values that change behaviour (limits, feature flags, cron).
   Link to the file; do not copy secrets.

## Sampling on large repos

Do not read everything. How much you read per capability depends on `--sample` (default `standard`: the entry
point, the service it calls, and the tests; stop when you can describe the process); the other levels are in
[sampling.md](sampling.md). Record how many entry points you read out of how many exist
(`observed n/m`). Capabilities you did not read are listed in `09-open-questions.md` as "not analysed".

## Capabilities and processes (01-capabilities.md)

- A capability is a business noun-verb group (for example "Order cancellation"), not a package name.
- A process is entry point → steps → state changes → side effects. Name the transaction boundary and any
  external call (HTTP, queue, file, mail).
- Link each capability to its REQ-IDs.

## Requirements (02-requirements.md)

Format, one per line or short block:

```
REQ-ORD-003  Shipped orders cannot be cancelled.
  source: src/main/java/.../OrderService.java:cancel   tests: OrderServiceTest.cancelsOpenOrder (partial)
  evidence: (observed in code, untested)   capability: Order cancellation
```

- Use `REQ-<AREA>-<NNN>`, or the repo's existing scheme.
- Write behaviour, not implementation ("must reject", not "throws IllegalStateException"). The error mapping goes
  into `rules.yaml`.
- Label every REQ: `(observed)` tested, `(observed in code, untested)`, `(inferred)`, `(needs confirmation)`.
- Dead or suspicious code becomes an open question, not a requirement.

## Business rules (contracts/rules.yaml)

```yaml
# generated-by: modernprint <version> | commit: <sha> | date: <date> | status: draft
rules:
  - id: RULE-ORD-001
    req: REQ-ORD-003
    kind: state-transition        # validation | limit | state-transition | calculation | error-mapping | schedule
    when: "order.status == SHIPPED"
    then: "reject cancel"
    error: "IllegalStateException -> HTTP 500 (today)"   # as the code behaves, even if it looks wrong
    source: "src/main/java/com/acme/orders/OrderService.java#L11"
    evidence: observed-in-code
```

- Copy values exactly as the code has them. If code and docs disagree, record both and add an open question.
- If the repo already has `contracts/`, add to it in its own format and link from the REQ instead.

## Architecture (03 current, 04 target, adr/)

**Big picture first.** The default, `--arch-detail big-picture`, covers C4 levels 1–2 only:
- system context: users, external systems, protocols;
- containers: deployable units, data stores, queues, with framework versions;
- known constraints.

No packages, classes or methods. Architecture talks with sponsors and tech leads happen at this level.

- Current (03): a context diagram and a container diagram in Mermaid, each with a table. Every arrow and
  container cites evidence: build files, `application.*`, deployment descriptors, client classes, `@JmsListener`,
  `@FeignClient`, JDBC URLs. Link to `00-inventory.md` for numbers.
- Target (04): the same container diagram with changed and new elements marked; the change table; "Boundaries
  to keep" (AR-IDs) as plain-language rules. Only what the selected goals change. Mark a container `changed`
  or `new` only if a row in the change table, backed by an ADR, says so. A version bump nobody decided (for
  example a database server upgrade the goals do not need) goes to open questions, not into the diagram.
- One ADR proposal per decision, for example: Boot 3 and Spring Security 6 approach, EJB transaction mapping,
  springfox → springdoc, Kotlin interop rules, module boundaries. ADR status is `proposed`.

**`--arch-detail overview`** (opt-in): adds the "Overview of the implementation" sections:
- module or package groups with their layer, capability and dependencies;
- package cycles from `inventory.json`;
- one sequence diagram for the main process from 01;
- in 04, the modules and layers each slice touches.

Still no class-level diagrams. Use it when the team needs to plan slices, not for the first architecture talk.
Without the flag, delete those sections from the templates.

**`--arch-rules`** (opt-in): also write `<out>/architecture/ArchitectureRulesTest.java` and `archunit.properties` from the templates, with
the base package, layer packages and AR-IDs from 04 filled in. Rules stay at module and layer level:
- current rules use `freeze(...)`, so today's violations are recorded and only new ones fail;
- target rules carry `@ArchIgnore` and name the slice that enables them.

Phase 1 never copies the file into `src/test`, and never adds the ArchUnit dependency. Both happen in slice 0
(see phase2-recipes). If `inventory.json` shows JUnit 4, say `archunit-junit4` in the header comment.

## Contracts capture (05) and test baseline (06)

- List which external contracts must be frozen before Phase 3 (OpenAPI, DB schema, message formats, file
  formats) and the exact command or method to capture each one.
- For each REQ: which tests cover it today, which characterization test to add, and which slice needs it first.
- Note the current test stack (JUnit 4/5, Mockito, Testcontainers) from `test_signals`. A JUnit 4 → 5 change is
  its own slice and is never mixed with production changes.

## Plan (08), risks (07), open questions (09)

- Slices follow the order in goals.md. Each has ID, goal, scope (modules/packages), recipes, REQs in scope,
  gates, rollback, and an effort label (`S/M/L`, inferred).
- Risks: likelihood and impact (low/medium/high), with a mitigation and owner `TBD`.
- Every `(inferred)` or `(needs confirmation)` item appears in 09 with a concrete question for a human.

## Technical debt (10-tech-debt.md)

- Start from the inventory code signals: `sources.hotspots` (commits in 12 months with lines), `largest_files`,
  `package_cycles`, and `debt_signals` (TODO/FIXME/HACK, `@Deprecated`, `@SuppressWarnings`, `System.out` and
  `printStackTrace`, field vs constructor injection). They are pointers to read, not findings on their own.
- Check `sources.git_history` first. A shallow clone or only a few commits in 12 months means churn cannot rank
  hotspots; ask for a full clone or rely on size and debt markers, and say so in the document.
- Read the files behind the top signals before writing an item. A hotspot that is large, often changed and
  poorly tested is a strong candidate; a large generated file is not.
- Add Phase 2 evidence when it exists: `jdeps` (JDK internals, module edges), `jdeprscan`, OSV-Scanner,
  dependency update reports. Without them, write `not checked yet` instead of guessing versions or CVEs.
- Every item has an ID (`TD-NNN`), evidence with a label, impact, effort `S/M/L (inferred)` and links to REQ,
  RISK or slice IDs. Describe the code, never who wrote it; do not use git authors.

## Priorities (11-priorities.md)

- Score slices and debt items on business value, risk reduction, effort, dependency/enabler and confidence. The
  formula orders the discussion; it is a heuristic, not a measurement. The team sets the final scores.
- Pilot candidates (2–3) are high value, bounded in scope (one module or capability), measurable (gates and
  success criteria known up front), reversible (cheap rollback) and representative of the rest of the estate.
- Each pilot candidate lists rationale, scope, success criteria with how they are measured, and rollback.

## Review session (review-session.md) and learnings (12-learnings.md)

- Generate the review agenda from 09, 07 and 10: at most about 10 blocking questions, the top risks and debt
  items, the priority matrix. Record the answers back into the documents, not only in meeting notes.
- 12-learnings.md is a log for the client's AI-assisted engineering program, kept apart from the modernization
  documents: per session the task, agent mode and tool, what helped, what misled, human corrections, time
  (self-reported), REQs confirmed or corrected. No client code or secrets, so it can be shared after review.

## Large repositories

- Run Phase 1 per module: `--module <path>` (inventory with `--root <module>`), writing to
  `<out>/modules/<module>/`. Start with the modules that the hotspots, cycles and goals point to.
- Where the host supports subagents, give each one a module and the same templates, and keep its output to
  that module's folder. The main session merges: one `<out>/README.md` index, one `02-requirements.md` with
  unique REQ-IDs per area, one 07/09/10/11 with module tags.
- Sample per the sample level (default `standard`), do not read everything. Record observed n/m per module
  (entry points read of entry points found), and list unread modules or capabilities as "not analysed" in 09.

## Graph facts (optional, `--graph`)

Applies only when a graphify output exists (`./graphify-out` or `--graph <dir>`); rules in
[graph-input.md](graph-input.md). Without a graph, skip this section; nothing else changes.

- `inventory.py --graph` adds a `graph` block: package dependencies (EXTRACTED vs INFERRED edge counts),
  package cycles from EXTRACTED edges only, hubs (classes with the most distinct inbound files), coverage gaps
  from the graph's Corpus Check, and freshness. Test nodes are excluded.
- The graph says what is, at the commit it was built. Copy the provenance suffix into every document that uses
  it. If it is stale, say so next to the numbers, or ask the user to run `graphify update .` first.
- 03-architecture-current: package dependencies and cycles are evidence for containers and boundaries. Hubs
  show coupling, not importance or business value.
- 08-migration-plan: per slice, `graphify affected <entry class>` lists the impacted files; cite them as
  `(observed, graph @ <sha>)`. Read the cited `source_file:Lnn` before a claim becomes a requirement or rule.
- Communities are inferred clusters. Report their count at most; slices stay package/domain based.
