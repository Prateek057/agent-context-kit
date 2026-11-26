# ADR-001: Error responses as problem+json

Status: accepted

## Decision
HTTP errors are returned as `application/problem+json` through one global exception handler. Controllers do not
build error bodies themselves.
