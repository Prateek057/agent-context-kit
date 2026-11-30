<!-- generated-by: modernprint <version> | commit: <sha> | date: <YYYY-MM-DD> | sampled: <n> files (sample: <level>) | status: draft, review before relying on it -->

# Modernization: <repo name>

| Phase | Status | Date | Approved by |
|---|---|---|---|
| 0 doctor | done / pending | | |
| 1 discovery | draft / approved | | |
| 2 dry run | not started | | |
| 3 slices | see 08-migration-plan.md | | |

Goals selected: <list> (consider, not selected: <list>)

| Document | What to review |
|---|---|
| [00-inventory.md](00-inventory.md) | versions and frameworks are right |
| [01-capabilities.md](01-capabilities.md) | business capabilities and processes are complete |
| [02-requirements.md](02-requirements.md) | every REQ is true; confirm `(needs confirmation)` items |
| [contracts/rules.yaml](contracts/rules.yaml) | values match the business |
| [03-architecture-current.md](03-architecture-current.md) / [04-architecture-target.md](04-architecture-target.md) | context and container diagrams are right; target fits the goals; boundaries to keep (AR-IDs) |
| [architecture/ArchitectureRulesTest.java](architecture/ArchitectureRulesTest.java) (only with `--arch-rules`) | packages and AR rules match 04; applied in slice 0 |
| [adr/](adr/) | decisions to accept or reject |
| [05-contracts-capture.md](05-contracts-capture.md) / [06-test-baseline.md](06-test-baseline.md) | what gets frozen before changes |
| [07-risks.md](07-risks.md) / [08-migration-plan.md](08-migration-plan.md) | slice order and size |
| [09-open-questions.md](09-open-questions.md) | answer these first |
| [10-tech-debt.md](10-tech-debt.md) | debt items are true, impact and effort make sense |
| [11-priorities.md](11-priorities.md) | scores and pilot candidates (set with the team) |
| [review-session.md](review-session.md) | agenda for the review meeting |
| [12-learnings.md](12-learnings.md) | engagement learnings; shareable, no client code |
