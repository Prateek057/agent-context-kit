<!-- generated-by: modernprint <version> | commit: <sha> | date: <YYYY-MM-DD> | sampled: <n> files (sample: <level>) | status: draft, review before relying on it -->

# Priorities

Candidates come from 08-migration-plan.md (slices), 10-tech-debt.md (TD items) and 07-risks.md. Scores are set
with the team in a review session, not by the agent alone. The agent proposes scores with a one-line reason each.

## Scoring

Each criterion is scored 1 (low) to 5 (high).

| Criterion | 5 means | Source |
|---|---|---|
| Business value (V) | unblocks a business need or a deadline the client named | product owner, 01-capabilities.md |
| Risk reduction (R) | removes a security, support or outage risk | 07-risks.md, CVE / EOL reports |
| Effort (E) | large; 1 = days, 5 = months | 08 / 10 effort labels (inferred) |
| Dependency or enabler (D) | other items cannot start without it | slice order, package cycles |
| Confidence (C) | evidence is observed and tested; 1 = mostly inferred | evidence labels in 02 and 10 |

Formula (a heuristic to order the discussion, not a measurement):

```
priority = (V + R + D) * C / E
```

A high score means "discuss first". Ties and surprises are settled by the team; record the reason in the table.

## Matrix

| ID | Item | V | R | E | D | C | Score | Reason / notes |
|---|---|---|---|---|---|---|---|---|
| S1 / TD-001 | | | | | | | | |

## Pilot candidates

A pilot candidate has high value, a bounded scope (one module or capability), a measurable result, a cheap
rollback, and is representative of the wider estate, so that what is learned transfers.

### Pilot 1: <name>

- Items: <slice IDs / TD IDs>
- Rationale: <why this one; which criteria it meets and which it does not>
- Scope: <modules, packages, REQs in scope>
- Success criteria: <gates 1–5 pass; for example: coverage on scope from x to y, CVEs closed, build time, no
  contract diff; each with how it is measured>
- Rollback: <how>
- Open questions: <Q-IDs>

### Pilot 2: <name>

<same fields>

### Pilot 3 (optional): <name>

<same fields>
