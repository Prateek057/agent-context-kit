# ADR-002: Constructor injection

Status: accepted

## Decision
Dependencies are injected through the constructor, with `final` fields. No field injection.
Reference example: `src/main/java/com/example/orders/OrderController.java`.
