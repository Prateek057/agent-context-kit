# legacy-conflict fixture

A legacy repo where the majority habit conflicts with an accepted decision. Expected codeprint behaviour
(default mode `with-decisions`, because decision documents exist):
- Field injection with `@Autowired` is observed in 4 of 5 classes. ADR-003 (accepted) requires constructor
  injection, and TD-004 lists field injection as debt.
- Phase 4b puts field injection under "Legacy, don't extend" with constructor injection `(decided: ADR-003)` as the
  target. The majority does not win.
- `PaymentService.java` already uses constructor injection: `(observed 1/5, decided: ADR-003)`; it is the only
  candidate for "Copy from" because ADR-003 names it.
- Errors, logging, validation and persistence have no decision and no clear convention here: listed under
  "Undecided" unless the observed counts are clear.
