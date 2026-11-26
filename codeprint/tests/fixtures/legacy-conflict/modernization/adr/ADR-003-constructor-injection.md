# ADR-003: Constructor injection for new code

Status: accepted

## Decision
New and changed classes take dependencies through the constructor (`final` fields). Field injection with
`@Autowired` is not extended. Reference example: `src/main/java/com/example/shop/PaymentService.java`.
