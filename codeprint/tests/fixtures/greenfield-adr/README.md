# greenfield-adr fixture

A new service with decisions but almost no code. Expected codeprint behaviour:
- Phase 1 reports "too little code to observe conventions" and suggests `--mode from-decisions`.
- In `from-decisions`: errors and DI come from ADR-001 and ADR-002 as `(decided: ...)`; ADR-002 names
  `OrderController.java` as the reference example, so it becomes "Copy from".
- ADR-003 (logging) is `proposed`: shown as `(proposed: ADR-003)`, never as decided.
- Logging, validation, persistence, naming and package layout are listed under "Undecided".
