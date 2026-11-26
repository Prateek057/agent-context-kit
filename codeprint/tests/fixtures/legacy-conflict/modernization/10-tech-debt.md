# Tech debt

| ID | Item | Where | Target |
|---|---|---|---|
| TD-004 | Field injection with `@Autowired` makes classes hard to test and hides dependencies | most services and controllers | constructor injection (ADR-003) |
