<!-- generated-by: modernprint <version> | commit: <sha> | date: <YYYY-MM-DD> | sampled: <n> files (sample: <level>) | arch-detail: <big-picture|overview> | status: draft, review before relying on it -->

# Architecture: current

Big picture first: who uses the system, what it talks to, and what runs where. No classes, no methods.
Numbers: see [00-inventory.md](00-inventory.md).

## System context

```mermaid
flowchart LR
  user(["<user role>"]) -->|"<what they do>"| sys["<system name>"]
  sys -->|"<protocol>"| ext1["<external system>"]
  ext2["<upstream system>"] -->|"<protocol>"| sys
```

| Actor or external system | Direction | Protocol | Evidence |
|---|---|---|---|
| <name> | inbound / outbound | <HTTP, JMS, file, DB link> | <file link> (observed n/m) |

## Containers (deployable units and data stores)

```mermaid
flowchart LR
  subgraph sys["<system name>"]
    app["<app or module, framework + version>"]
    db[("<DB, version>")]
  end
  app --> db
```

| Container | Technology | Runs as | Owns data | Evidence |
|---|---|---|---|---|
| <name> | <framework, version, linked to the build file> | <WAR on app server / fat JAR / image> | <tables or schema> | (observed n/m) |

## Known constraints

<shared tables, session state, JNDI, file system, batch windows, licences> (observed n/m)

<!-- Section below: only with --arch-detail overview. Delete it for big-picture. -->
## Overview of the implementation (arch-detail: overview)

Still no classes or methods: modules, layers and one main flow.

| Module or package group | Layer | Capability (01) | Depends on | Evidence |
|---|---|---|---|---|
| <com.acme.orders> | web / service / data | <capability> | <modules> | (observed n/m) |

Package cycles from `inventory.json` `package_cycles`: <list, or "none">

```mermaid
sequenceDiagram
  participant U as <user>
  participant W as <web layer>
  participant S as <service>
  participant D as <DB>
  U->>W: <main process, from 01>
  W->>S: <step>
  S->>D: <state change>
```
