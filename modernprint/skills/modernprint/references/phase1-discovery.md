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

Do not read everything. For each capability read the entry point, the service it calls, and the tests. Stop
when you can describe the process. Record how many entry points you read out of how many exist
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

- Current: modules, layers, frameworks with versions, data stores, integrations, deployment. Link to
  `00-inventory.md` for the numbers.
- Target: only what the selected goals change. One ADR proposal per decision, for example: Boot 3 and Spring
  Security 6 approach, EJB transaction mapping, springfox → springdoc, Kotlin interop rules, module boundaries.
  ADR status is `proposed`.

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
