// codeprint workflow (optional accelerator for Claude Code's Workflow tool).
// Same phases and output rules as skills/codeprint/SKILL.md; adds per-phase model tiers and budget checks.
export const meta = {
  name: 'codeprint',
  version: '2.3.0',
  description: 'Application-code conventions → draft patterns + use-patterns skills (tests: testprint, infra: infraprint)',
  phases: [
    { title: 'Detect', detail: 'Topology, languages, code subtypes, context docs, output location' },
    { title: 'Extract', detail: 'Sample files, count conventions' },
    { title: 'Decisions', detail: 'Phase 4b: check observed conventions against ADRs, architecture, tech debt, enforced tooling' },
    { title: 'Generate', detail: 'Write patterns and use-patterns skills, add route line' },
  ],
}

// --sample quick | standard (default) | thorough | <N>%: files read fully per subtype and subtypes covered.
// Levels: skills/codeprint/references/sampling.md. Counts (observed n/m) always search all files.
const SAMPLE_TOP = { quick: 4, standard: 8, thorough: 12 }
const SAMPLE_READS = { quick: 1, standard: 3, thorough: 5 }
const rawSample = (typeof args !== 'undefined' && args && args.sample != null) ? String(args.sample).trim().toLowerCase() : 'standard'
const pctMatch = /^(\d{1,3})%$/.exec(rawSample)
const pct = pctMatch && +pctMatch[1] >= 1 && +pctMatch[1] <= 100 ? +pctMatch[1] : null
const sample = rawSample in SAMPLE_TOP || pct ? rawSample : 'standard'
if (sample !== rawSample) log(`--sample "${rawSample}" is not quick, standard, thorough or 1-100%; continuing with standard.`)
const readsFor = n => pct ? Math.min(n || 2, Math.max(2, Math.min(15, Math.ceil(((n || 0) * pct) / 100))))
  : Math.min(n || SAMPLE_READS[sample], SAMPLE_READS[sample])
const pickKinds = kinds => {
  const sorted = [...kinds].sort((a, b) => (b.fileCount || 0) - (a.fileCount || 0))
  return pct ? sorted.filter(k => (k.fileCount || 0) >= 2) : sorted.slice(0, SAMPLE_TOP[sample])
}
const MAX_SAMPLE_PATHS = pct ? 15 : SAMPLE_READS[sample]
const STOP_EARLY = 'Stop early: if 2 consecutive full reads add no new candidate convention, stop reading and say so.'

const RULES = `Output rules (from codeprint's references/generated-output.md):
- Frontmatter: only name + description. First line after it: <!-- generated-by: codeprint 2.3.0 | commit: <sha> | date: <YYYY-MM-DD> | sampled: <n> files (sample: ${sample}) | status: draft, review before relying on it -->
- Every convention ends with (observed n/m) or (inferred). Anti-patterns only with counts, e.g. (observed A 8/8, B 0/8).
- Decision labels: (decided: ADR-007) or (decided: architecture.md#errors) only with a link to a document that says it; (proposed: ADR-005) for ADRs with status proposed, never shown as decided; (legacy: TD-012, ADR-007) for observed code that conflicts with a decision or tech-debt item. Labels can combine: (observed 9/12, decided: ADR-003).
- Never invent a convention, a reference example or a quality judgment that no source supports. Never write ADRs.
- Conventions, not rules: never restate values (limits, timeouts, error codes, versions) that live in requirements, specs, contracts or ADRs; link the file. Values only in code: link the code file. Code-vs-spec contradictions go under "## Open questions".
- Plain concise language: bullets and short skeletons are fine; keep the reason for non-obvious rules; no telegraphic fragments or compression.
- About 200 lines max. Prefer one canonical file path over long explanations.`

// Mode: observe | from-decisions | with-decisions. Default (auto): with-decisions if decision docs exist, else observe.
// See skills/codeprint/references/decisions.md.
const MODES = ['observe', 'from-decisions', 'with-decisions']
const requestedMode = (typeof args !== 'undefined' && args && MODES.includes(args.mode)) ? args.mode : 'auto'

// Phase 1: detection (code only)
phase('Detect')
log('[phase 1-3/6] Detecting topology, languages, code subtypes, context docs')

const detection = await agent(
  `Analyze this repository for APPLICATION CODE conventions only.
1. Topology: monorepo (several packages/services with own build files), monolith (one deployable, layered dirs) or single service.
2. Languages (with major version) and frameworks, per module.
3. Code subtypes: handlers, controllers, endpoints, services, repositories, domain models, workers/consumers, middleware, validators, mappers, DTOs, events/commands/queries, adapters, config/startup. EXCLUDE tests and infrastructure (IaC, Docker, CI/CD). Give file counts (from glob/grep over all files) and up to ${MAX_SAMPLE_PATHS} sample paths with real logic, recent ones first.
4. Context docs present: AGENTS.md, CLAUDE.md, GEMINI.md, REQUIREMENTS.md, specs/, contracts/, *.rules.yaml, openapi.*, *.schema.json, decisions/, adr/.
4b. Decision sources, in precedence order: (1) ADRs in adr/, decisions/, docs/adr/, modernization/adr/ with their status (accepted, proposed, superseded, rejected; no status counts as proposed); (2) architecture.md, modernization/04-architecture-target.md; (3) specs and contracts; (4) modernization/10-tech-debt.md items and AR-IDs ("Boundaries to keep"); (5) enforced tooling config run by the build (ArchUnit, Checkstyle, detekt, ktlint, Spotless, ESLint). List paths and status only.
5. Output dir: ".claude/skills" if .claude/ exists or this is Claude Code (default here), ".gemini/skills" if only .gemini/ exists, else ".agents/skills".
6. Commit: output of git rev-parse --short HEAD, or "none".
Report structured findings. List counts and paths, not file contents.`,
  { label: 'detect:structure', phase: 'Detect', model: 'haiku', effort: 'low', schema: {
    type: 'object',
    properties: {
      topology: { type: 'string', enum: ['monorepo', 'monolith', 'single service'] },
      languages: { type: 'array', items: { type: 'object', properties: {
        name: { type: 'string' }, version: { type: 'string' },
        frameworks: { type: 'array', items: { type: 'string' } } }, required: ['name'] } },
      subtypes: { type: 'array', items: { type: 'object', properties: {
        name: { type: 'string' }, location: { type: 'string' }, fileCount: { type: 'number' },
        sampleFiles: { type: 'array', items: { type: 'string' } } }, required: ['name', 'location', 'sampleFiles'] } },
      contextDocs: { type: 'array', items: { type: 'string' } },
      decisionDocs: { type: 'array', items: { type: 'object', properties: {
        path: { type: 'string' }, id: { type: 'string' },
        kind: { type: 'string', enum: ['adr', 'architecture', 'spec-contract', 'tech-debt', 'tooling'] },
        status: { type: 'string' } }, required: ['path', 'kind'] } },
      outputDir: { type: 'string' },
      commit: { type: 'string' },
      monorepoStructure: { type: 'string' },
    },
    required: ['topology', 'languages', 'subtypes', 'outputDir'],
  } }
)

if (!detection) {
  log('Detection failed. Aborting without writing files.')
  return { error: 'Detection phase failed' }
}

const outDir = detection.outputDir || '.claude/skills'
const decisionDocs = (detection.decisionDocs || []).filter(d => !/superseded|rejected|deprecated/i.test(d.status || ''))
const hasDecisions = decisionDocs.some(d => d.kind !== 'spec-contract')
const sparse = detection.subtypes.length === 0 ||
  detection.subtypes.filter(s => (s.fileCount || 0) < 3).length > detection.subtypes.length / 2
const mode = requestedMode !== 'auto' ? requestedMode : (hasDecisions ? 'with-decisions' : 'observe')

if (sparse && requestedMode === 'auto') {
  const suggestion = hasDecisions
    ? 'Run codeprint again with mode from-decisions to build the skill from the decision documents.'
    : 'No decision documents found. Run contextprint first to draft architecture.md and ADRs.'
  log(`Too little code to observe conventions. ${suggestion} No files written.`)
  return { stopped: 'sparse repo', suggestion, detection }
}

log(`Detected: ${detection.topology} | ${detection.languages.map(l => l.name).join(', ')} | ${detection.subtypes.length} subtypes | mode: ${mode} | decision docs: ${decisionDocs.length} | output: ${outDir}`)

// Phase 4: extraction with counts
phase('Extract')
const topSubtypes = pickKinds(detection.subtypes)
if (mode === 'from-decisions') log('[phase 4/6] Skipped extraction (from-decisions)')
else log(`[phase 4/6] Extracting ${topSubtypes.length} subtypes (of ${detection.subtypes.length}), sample: ${sample}`)

const extractions = mode === 'from-decisions' ? [] : await pipeline(
  topSubtypes,
  s => agent(
    `Extract conventions for the "${s.name}" subtype (${s.fileCount || '?'} files under ${s.location}).
Samples (read at most ${readsFor(s.fileCount)} fully, sample level ${sample}): ${s.sampleFiles.slice(0, readsFor(s.fileCount)).join(', ')}
1. Read enough of each sample to see imports, constructor and one complete method (usually under 150 lines). ${STOP_EARLY}
2. List candidate conventions: naming, structure/DI, signatures and return types, error handling, validation, logging, wiring/registration.
3. COUNT each candidate across all files of the subtype with grep/glob (not by reading more files). Record n/m.
4. Keep conventions seen in most files${mode === 'with-decisions' ? ', and keep minority variants with counts (phase 4b needs them)' : ''}. Pick one canonical file.
5. Do not copy concrete values (limits, codes, timeouts); note the file that defines them. Note contradictions with specs/contracts as open questions.`,
    { label: `extract:${s.name}`, phase: 'Extract', model: 'sonnet', effort: 'low', schema: {
      type: 'object',
      properties: {
        subtype: { type: 'string' }, location: { type: 'string' }, naming: { type: 'string' },
        skeleton: { type: 'string' }, canonicalFile: { type: 'string' },
        conventions: { type: 'array', items: { type: 'object', properties: {
          text: { type: 'string' }, observed: { type: 'number' }, total: { type: 'number' }, inferred: { type: 'boolean' } },
          required: ['text'] } },
        wiring: { type: 'string' },
        openQuestions: { type: 'array', items: { type: 'string' } },
      },
      required: ['subtype', 'location', 'naming', 'canonicalFile', 'conventions'],
    } }
  )
)
const valid = extractions.filter(Boolean)
log(`Extracted ${valid.length}/${topSubtypes.length} subtypes (sample: ${sample}); skipped: ${detection.subtypes.filter(s => !topSubtypes.includes(s)).map(s => s.name).join(", ") || "none"}`)

// Phase 4b: check against decisions (skipped in observe mode)
let decisions = null
if (mode !== 'observe') {
  phase('Decisions')
  log(`[phase 4b/6] Checking against ${decisionDocs.length} decision documents (${mode})`)
  decisions = await agent(
    `Phase 4b of codeprint (mode: ${mode}). Decision documents: ${JSON.stringify(decisionDocs)}
Observed conventions per subtype: ${JSON.stringify(valid)}
Read the decision documents (only the parts about code conventions). Precedence when two disagree: accepted ADRs > architecture.md > specs/contracts > tech-debt items and AR-IDs > enforced tooling config. Same-level disagreement: open question, don't pick.
1. For each observed convention: matches a decision -> decided (link + section); no decision -> stays observed; conflicts with a decision, tech-debt item or AR rule -> legacy row with the target convention (if no decision names a target, target is "undecided, ask"). The majority does not win over a decision.
2. Decisions with nothing observed yet -> to-be only, "(decided: <id>; not yet in code)".
3. ADRs with status proposed (or no status) are NEVER decided. Report them as proposed targets "(proposed: <id>)" and do not mark code legacy because of them.
4. Reference example: only if a decision document names a file. Never pick one.
5. Undecided: for errors, logging, DI, validation, persistence, naming, package layout, list each concern with no decision and no clear observed convention.
6. Do not judge quality without a source. Do not copy values; link. Do not write or edit ADRs.`,
    { label: 'decisions:check', phase: 'Decisions', model: 'sonnet', effort: 'medium', schema: {
      type: 'object',
      properties: {
        decided: { type: 'array', items: { type: 'object', properties: {
          subtype: { type: 'string' }, text: { type: 'string' }, source: { type: 'string' },
          observed: { type: 'number' }, total: { type: 'number' }, notYetInCode: { type: 'boolean' } }, required: ['text', 'source'] } },
        proposed: { type: 'array', items: { type: 'object', properties: {
          text: { type: 'string' }, source: { type: 'string' } }, required: ['text', 'source'] } },
        legacy: { type: 'array', items: { type: 'object', properties: {
          existing: { type: 'string' }, observed: { type: 'number' }, total: { type: 'number' },
          target: { type: 'string' }, why: { type: 'string' } }, required: ['existing', 'target', 'why'] } },
        referenceExamples: { type: 'array', items: { type: 'object', properties: {
          subtype: { type: 'string' }, path: { type: 'string' }, source: { type: 'string' } }, required: ['path', 'source'] } },
        undecided: { type: 'array', items: { type: 'string' } },
        openQuestions: { type: 'array', items: { type: 'string' } },
      },
      required: ['decided', 'legacy', 'undecided'],
    } }
  )
  if (!decisions) log('Decision check failed. Continuing with observed conventions only; labels stay (observed n/m).')
}

// Phase 5-6: generation
phase('Generate')
const data = JSON.stringify({ mode, sample, detection, extractions: valid, decisions })
const lowBudget = budget.total && budget.remaining() < 20000
if (lowBudget) log(`Budget low (${Math.round(budget.remaining() / 1000)}k). Writing the patterns skill only; run codeprint again for use-patterns.`)

log('[phase 5/6] Writing patterns skill')
const patternsSkill = await agent(
  `Write ${outDir}/patterns/SKILL.md (create dirs) for this repository from this data: ${data}
Sections: Overview (topology, languages, grouping, where rules/values live: link context docs, mode and decisions used), one section per subtype (location, naming, skeleton, "Copy from", labelled conventions, wiring), Shared conventions, ${decisions
    ? '"Legacy, don\'t extend" table (Existing code does | New code does instead | Why), "Undecided (agent: ask, don\'t choose)" list, no "Avoid" section'
    : 'Avoid (max 7, counted only)'}, "New file? Copy from" table, Open questions.
${mode === 'from-decisions' ? 'Mode from-decisions: fill sections from the decision data only; "Copy from" only where a decision names a reference file; no observed labels.' : ''}
No test or infrastructure sections.
${RULES}
Use the Write tool to save the file. Do not just return the content.`,
  { label: 'generate:patterns', phase: 'Generate', model: 'opus', effort: 'medium' }
)

let usePatternsSkill = null
if (!lowBudget) {
  log('[phase 6/6] Writing use-patterns skill and route line')
  usePatternsSkill = await agent(
    `1. Write ${outDir}/use-patterns/SKILL.md (create dirs): a task executor for this repo.
   - Frontmatter name: use-patterns; description: carries out a coding task following the patterns skill.
   - First instruction: if AGENTS.md / CLAUDE.md / GEMINI.md defines a workflow or validate command, follow it; the checkpoints apply only where it is silent.
   - Load only the patterns sections for the subtypes the task touches, plus the "copy from" files; read rules/values from the linked contract or spec, never from memory.
   - Checkpoints: Plan, Implement, Wire (${detection.topology}; registration step inferred from: ${JSON.stringify(valid.map(v => v.wiring).filter(Boolean))}), Verify (real build/test command; "unknown, ask the user" if not found).
   - Load step: pick the view per task where the patterns skill has "Legacy, don't extend" or "Undecided": new file/feature/module -> to-be; small fix inside an existing legacy file -> as-is locally unless the fix is in a slice that migrates that convention; refactoring slice -> to-be with the slice's ADR; concern under "Undecided" -> ask. A (proposed: ADR-x) target is not a decision.
   - Checkpoint 1 (Plan) includes the line "View: as-is / to-be, and why."
   - Ask before: choosing between valid patterns, changing shared libraries or infra, deleting/renaming code, business rules the task does not state.
   ${RULES}
2. If AGENTS.md exists at the repo root, add one line per generated skill under "## Conventions" (create the section at the end if missing), e.g. "- Writing application code: follow the patterns skill (${outDir}/patterns/SKILL.md)". Change nothing else. If AGENTS.md does not exist, do not create it.
Use the Write/Edit tools.`,
    { label: 'generate:use-patterns', phase: 'Generate', model: 'sonnet', effort: 'medium' }
  )
}

log(`Done (sample: ${sample}). Draft skills in ${outDir}/ (review before relying on them). Tests: testprint. Infra: infraprint. Missing requirements/specs/contracts/AGENTS.md: contextprint.`)
return { mode, detection, extractions: valid, decisions, patternsSkill, usePatternsSkill, outDir }
