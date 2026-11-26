# Antigravity playbook: working on a large legacy Java codebase

Hands-on patterns for using Antigravity (the IDE, the Antigravity 2.0 desktop app, and the `agy` CLI) with this kit
on a large Spring Boot application or monolith. It covers setup, modes, context, headless runs, task patterns,
anti-patterns, confidentiality and how to log learnings.

> [!NOTE]
> Features listed here are the ones confirmed by the Antigravity docs bundled with the app and by `agy --help` at
> the time of writing. Names and defaults change between versions. Check `agy --help`, `/help` inside the CLI,
> and https://antigravity.google/docs before relying on a detail.

## 1. Setup

1. **Install the kit** for Antigravity: `./install.sh install --target antigravity`. It links each tool into
   `~/.gemini/config/plugins/<tool>`. Restart the app. `agy plugin list` shows installed plugins.
2. **Open the service as its own workspace or project.** One repository (or one module of a monorepo) per
   workspace keeps searches and context focused. Add a second directory only when a task needs it
   (`agy --add-dir <path>`).
3. **Work on a clone or a branch you can throw away.** Phase 0–2 write only under `modernization/`, but the agent
   can still run commands. A clean `git status` makes every change visible.
4. **Rules.** Antigravity loads `AGENTS.md`, `GEMINI.md` and `.agents/rules/*.md`, walking up from the file you
   work on to the repository root. Keep `AGENTS.md` short: a routing table (which file to read for which task)
   plus the few rules that must always apply. Rules with `trigger: always_on` are always loaded; others are loaded
   when relevant, so keep `always_on` rules few.
5. **Skills.** Workspace skills live in `.agents/skills/<name>/SKILL.md`. Only the name and description are loaded
   until a skill is used, so many skills cost little until they are needed. Run `blueprint` first, then
   `modernprint`.
6. **Settings to check before the first session** (Antigravity 2.0 settings, global or per project):
   tool execution policy (`request-review` or `strict` while you learn the codebase), terminal sandbox,
   non-workspace file access (`ask` or `deny`), internet access policy, command allowlist and denylist, and
   artifact review mode (`asks-for-review` so plans and documents stop for your review).

## 2. Modes: plan, accept-edits, auto

The CLI sets the mode with `--mode plan|accept-edits|auto`. The IDE agent has a planning mode in which you review
and refine the plan before execution.

| Mode | What it does | Use it for |
|---|---|---|
| `plan` | the agent proposes a plan and waits for you before changing files | every new task on unfamiliar code; all of modernprint Phase 1 and 2; anything that touches several modules |
| `accept-edits` | file edits are approved automatically; other tools still follow your permission settings | executing a plan you already reviewed, on a branch, for example writing the `modernization/` drafts or characterization tests for one slice |
| `auto` | the agent proceeds with less confirmation; check the CLI reference for exactly what it approves in your version | short, well-bounded tasks on a scratch clone; not for first contact with a client codebase |

Slash commands for the same purpose:
- `/grill-me <task>`: the agent interviews you one design question at a time. Use it before Phase 1, with the
  tech lead in the room, to settle goals, scope, modules and what must not change.
- `/plan <task>`: the agent writes a plan to review before any edit. Use it before every Phase 3 slice.
  `/plan /grill-me <task>` interviews first, then drafts the plan.

Rule of thumb: start in `plan`, read the plan, then switch. Never use a mode with more autonomy than the review
you are willing to do afterwards.

## 3. Review artifacts before proceeding

- Plans, task lists and generated documents appear as artifacts. Read them before you approve the next step;
  comment on the artifact instead of re-explaining in chat.
- For modernprint, the review points are fixed: `02-requirements.md`, `contracts/rules.yaml`,
  `08-migration-plan.md`, `10-tech-debt.md`, `11-priorities.md` and `09-open-questions.md` after Phase 1; the
  patches after Phase 2; the gate results after each Phase 3 slice.
- Check evidence labels while reading. A requirement without a `file:symbol` source or a `(needs confirmation)`
  label is not ready, however plausible it sounds.

## 4. Subagents for parallel module discovery

On a large repository, run Phase 1 per module (`/modernprint --module <path>`):

1. Run the inventory once at the root and pick the modules the goals, hotspots and package cycles point to.
2. Where the host offers subagents (Antigravity 2.0 shows them in the Subagents pane), give each subagent one
   module, the same templates and its own output folder (`modernization/modules/<module>/`).
3. The main session merges the results into one `modernization/README.md` index and one set of 02, 07, 09, 10
   and 11, with module tags and unique REQ-IDs.
4. Keep each subagent's task narrow ("discovery for module X, write only to folder Y"), and check that your
   permission settings and deny rules also cover subagents in your version before running several at once.

## 5. Keep context small

**Why `AGENTS.md` stays small here.** Antigravity loads a standalone `AGENTS.md` on every turn. The kit keeps it
as a router: build and test commands, the few rules that must always apply, and one line per artifact pointing to
stage documents and skills that load on demand. This is the same layering Antigravity recommends (workspace rules,
skills, turn prompt), applied strictly. In our measurement, routing used 25% fewer input tokens per session at the
same correctness.

- **Route, do not dump.** Point the agent at files (`@` mentions in the app, paths in the prompt, routes in
  `AGENTS.md`) instead of pasting large excerpts or whole design documents.
- **One task per session.** Start a fresh conversation per task (one module, one capability, one slice). Decisions
  belong in files (ADRs, `rules.yaml`, the modernization documents), so a new session can pick them up.
- **Compact long sessions.** If a session must run long, use `/compact` after a milestone (if your version lists
  it in `/help`) and re-state the current task and the files that matter.
- **Course-correct early.** When a turn drifts, stop it instead of waiting. CLI: press Esc, then `/rewind` to an
  earlier prompt. App: click Stop, then Revert on an earlier prompt. Then restate the scope and the negative
  constraints.
- **Resume deliberately.** `agy --continue` resumes the latest conversation and `agy --conversation <id>` a
  specific one. Prefer a fresh session over resuming a long one that drifted.
- **Graph for what is, kit for what should be (optional).** If the team builds a
  [graphify](https://github.com/safishamsi/graphify) graph (`graphify update .`, code-only, no LLM), ask it
  structure and impact questions (`graphify affected <class>`, `graphify path <a> <b>`, `graphify explain <class>`)
  instead of reading many files, then read only the cited `file:line`. The graph can be stale; the kit's documents
  decide. Route to it with one line in `AGENTS.md`, or use the always-on rule from
  `graphify install --platform antigravity` (`.agents/rules/graphify.md`, about 250 tokens every session), not both.
  Our pilot (petclinic, n=1, bytes into context, quality not scored): `graphify affected Vet` 2.6 KB vs grep plus
  reading 21 KB vs all sources 85 KB. That is not a savings claim; measure on your repo. Rules:
  [`_shared/graph-input.md`](../_shared/graph-input.md).

## 6. Headless runs (`agy -p`)

`agy -p "<prompt>"` (or `--print`) runs one prompt non-interactively and prints the result. Useful flags:
`--mode`, `--sandbox` (terminal restrictions), `--output-format json|stream-json`, `--json-schema` (structured
final output), `--print-timeout`, `--model`, `--effort`.

```bash
# read-only question about one module: plan mode, sandboxed terminal, result as JSON
agy -p "Read modernization/inventory.json and the billing module. List its entry points and propose REQ areas. Do not change files." \
    --mode plan --sandbox --output-format json > billing-entry-points.json
```

- Use headless runs for repeatable, well-specified steps (inventory, one module's discovery, a report). Review
  the output in an interactive session or as a diff.
- `--dangerously-skip-permissions` approves every tool request without asking. Use it only on a scratch clone
  with no credentials, no access to client systems and nothing you cannot delete. Never on the client's main
  working copy, never with production configuration present.
- Log the exact command and prompt in `12-learnings.md`, so the run can be repeated.

## 7. Task patterns that work

| Pattern | How | Output |
|---|---|---|
| Explain a module | plan mode; "explain module X: entry points, main services, data, integrations; cite files" | notes for 03-architecture-current.md |
| Trace a business process | start at one entry point (route, listener, job); follow it to state changes and side effects | a process in 01-capabilities.md |
| Extract REQs with evidence | one capability at a time; each REQ cites `file:symbol` and tests, or is marked `(needs confirmation)` | 02-requirements.md, rules.yaml |
| Characterization tests first | before any refactoring, freeze current behaviour (approval or snapshot tests) for the slice; commit separately | tests that pass on the old code |
| Recipe-first refactoring | OpenRewrite dry run, review the patch, apply; the agent fixes only the residue | small, reviewable diffs |
| Review in a fresh session | a new session with only the diff, the slice's REQs and the gates; ask it to find what breaks a REQ | review comments |
| Tech debt walk-through | start from the inventory code signals; read the files behind the top hotspots and cycles | 10-tech-debt.md items with evidence |

### Copy-paste prompts: goal, scope, constraints, verification

Each prompt has the four parts Antigravity recommends. Replace the `<...>` parts.

```text
Phase 1 (discovery)
Goal: run /modernprint --phase 1 --goal auto on this repository.
Scope: whole repo, or --module <path>. Read code, build files, docs and tests.
Constraints: write only under modernization/. Do not install tools without asking. Label every REQ and rule
with file:symbol or (needs confirmation). No new values in rules.yaml that the code does not contain.
Verification: list REQs (observed vs needs confirmation), rules, slices and open questions; run
`git status` and show that only modernization/ changed.

Phase 2 (dry run)
Goal: run /modernprint --phase 2 for the slices in 08-migration-plan.md.
Scope: OpenRewrite dryRun per slice, the reports the goals need, the baseline.
Constraints: never rewrite:run. No tracked file changes. Check every recipe ID with rewrite:discover first.
Verification: one patch per slice in modernization/patches/, baseline numbers in 06, `git diff` empty.

Phase 3 (one slice)
Goal: /plan, then migrate slice <S-id> from 08-migration-plan.md.
Scope: only files the slice lists; local branch modernize/<S-id>.
Constraints: characterization tests first, committed separately. Do not edit or delete existing tests or
assertions. No changes outside the slice scope.
Verification: run <build and test command>, coverage and PIT on touched packages, contract diff; report each
gate as pass/fail and revert if any fails.

Explain a module
Goal: explain module <X>: entry points, main services, data, integrations.
Scope: <path>; modernization/inventory.json.
Constraints: read only; cite file:symbol for every statement; mark guesses (inferred).
Verification: list the 3 statements you are least sure of, with the file to check.
```

## 8. Anti-patterns

- **Letting the agent edit tests until they pass.** Existing tests and their assertions are the behaviour
  contract. modernprint gate 1 forbids test edits without an ADR; check the diff of `src/test` on every slice.
- **Giant prompts.** Pasting a wiki page and the whole module into one prompt. Route to files and split the task.
- **Trusting summaries without evidence labels.** A fluent summary of a module is not evidence. Ask for
  `file:symbol` citations and `(observed n/m)` or `(inferred)` labels, and spot-check a few.
- **Skipping human sign-off.** Requirements, rules, ADRs and the pilot choice are decided by people. Agents draft.
- **Long drifting sessions.** When the agent starts repeating itself or forgetting constraints, start fresh.
- **Broad autonomy on first contact.** `auto` or skipped permissions on a codebase nobody has mapped yet.

## 9. Data and confidentiality checklist

Before sending any client code to a hosted model:

- [ ] The client's policy allows AI tools on this code, and which models and regions are allowed. Get it in writing.
- [ ] The model and account in use match that policy (`agy models` lists models; check the app's model setting).
- [ ] Secrets are not in the workspace: no `.env` files, keystores, production configs or credential files.
      Use permission grants or deny rules for paths that must not be read.
- [ ] Internet access and non-workspace file access are set to `ask` or `deny` unless a task needs them.
- [ ] MCP servers and plugins in use are known and approved (`agy mcp`, `agy plugin list`).
- [ ] Generated documents are stored where the client wants them (in the repo, not in personal notes).
- [ ] `12-learnings.md` contains no client code, names of customers, hostnames or secrets.

## 10. Logging learnings (12-learnings.md)

Two levels, two places:
- **Repo-level corrections** (a build flag, a convention the agent keeps getting wrong): run `/learn` right after
  the fix. Antigravity drafts a rule or skill proposal. Review it before saving, and keep `AGENTS.md` a router.
- **Engagement-level learnings** (what worked, what misled, time spent): `12-learnings.md`, as below. This one is
  shareable after review.

Add one entry per working session, right after it, while details are fresh:

- the task and scope, the mode and tool (IDE agent, Antigravity 2.0, `agy`, `agy -p`), the skill used;
- what helped and what misled, and how the problem was noticed;
- the corrections a person made, and the REQs confirmed or corrected;
- the time spent, self-reported. These are observations, not measurements; do not turn them into savings claims.

Every few sessions, update the summary at the top of `12-learnings.md`: which task types worked, which did not,
and what changed in the way of working (prompts, rules, `AGENTS.md`, templates). That summary is the part that
transfers to the client's broader AI-assisted engineering program.
