<!-- generated-by: modernprint <version> | commit: <sha> | date: <YYYY-MM-DD> | sampled: <n> files | status: draft, review before relying on it -->

# Architecture: current

Numbers: see [00-inventory.md](00-inventory.md).

- Modules and layers: <list, with the main packages>
- Frameworks: <framework and version, each linked to the build file>
- Data: <stores, migration tool, schema source>
- Integrations: <inbound / outbound, protocol>
- Deployment: <how it runs today>

```mermaid
flowchart LR
  client --> web["web layer"] --> svc["services"] --> db[("DB")]
```

Known constraints: <shared tables, session state, JNDI, file system> (observed n/m)
