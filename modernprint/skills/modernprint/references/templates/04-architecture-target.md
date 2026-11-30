<!-- generated-by: modernprint <version> | commit: <sha> | date: <YYYY-MM-DD> | sampled: <n> files (sample: <level>) | arch-detail: <big-picture|overview> | status: draft, review before relying on it -->

# Architecture: target for <goals>

Big picture only: what changes at system and container level. Everything else stays as in
[03-architecture-current.md](03-architecture-current.md). Each change links to the ADR that proposes it.

## Containers: target

Draw the same diagram as in 03 and mark what changes. Changed: `:::changed`. New: `:::new`.

```mermaid
flowchart LR
  subgraph sys["<system name>"]
    app["<app, target framework + version>"]:::changed
    db[("<DB, version>")]
  end
  app --> db
  classDef changed stroke-dasharray: 5 5
  classDef new stroke-width: 3px
```

## What changes

| Area | Current | Target | Goal | ADR |
|---|---|---|---|---|
| JDK | | | jdk | ADR-001 |

Unchanged on purpose: <list> (so that business behaviour is not touched).

## Boundaries to keep

Rules the target must hold. With `--arch-rules` they become ArchUnit drafts in
`architecture/ArchitectureRulesTest.java`.

| ID | Rule | Today | Enforced from |
|---|---|---|---|
| AR-01 | <web layer does not access data layer directly> | holds / <n> violations (observed) | slice 0 (frozen) / slice <id> |
| AR-02 | <no package cycles between top-level modules> | <n> cycles from `package_cycles` | frozen, then shrinking |

<!-- Section below: only with --arch-detail overview. Delete it for big-picture. -->
## Overview of the implementation changes (arch-detail: overview)

The modules and layers that each slice touches. Still no classes.

| Slice (08) | Modules touched | Layer | Boundary rules affected |
|---|---|---|---|
| <S1> | <modules> | <layer> | <AR-ids> |
