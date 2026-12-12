# AI-readiness rubric

Eight dimensions, each scored 0–3. Total out of 24. Score what is in the repo, not what is intended. Each score needs evidence (a file path or a missing file).

## 1. Agent context
Does an agent get an accurate map of the repo without rediscovering it?
- 0: no CLAUDE.md / AGENTS.md
- 1: exists but generic, stale, or mostly boilerplate; or over ~300 lines of noise
- 2: accurate commands, architecture map, conventions
- 3: plus gotchas and non-obvious decisions; nested files for big areas; commands verified to exist

Check: commands named in the file exist (scripts, project files). Stale commands score 1 at most.

## 2. One-command loop
Can an agent build, test and lint with one documented command each?
- 0: no clear way; manual setup steps
- 1: works but undocumented, or needs secrets or services to even build
- 2: documented build, test, lint commands that work locally
- 3: plus a fast path: single test, single project or package, watch mode

.NET: `dotnet build`, `dotnet test --filter`. Node: `npm test -- <pattern>`, `vitest run <file>`.

## 3. Test oracle
Can an agent prove its change is correct?
- 0: no tests where the logic lives
- 1: tests exist but are slow, flaky, or assert little (snapshot-only, no asserts)
- 2: meaningful tests on core logic; fast unit layer
- 3: plus integration tests on key boundaries; tests readable as specs

## 4. Navigability
Can a feature be found by name and changed in one place?
- 0: god files (>1500 lines), no structure, mixed concerns
- 1: some structure, inconsistent naming, cross-layer leaks
- 2: clear module or feature boundaries; names match the domain
- 3: plus consistent patterns an agent can copy (one way to add an endpoint, a component, a query)

## 5. Enforced conventions
Are conventions checked by tools, not just written?
- 0: none
- 1: formatter or linter config present but not enforced
- 2: enforced in CI or build; strict types on
- 3: plus custom rules for project-specific patterns

.NET: `.editorconfig`, `<Nullable>enable</Nullable>`, analyzers, `TreatWarningsAsErrors`. TS/React: `strict: true`, ESLint with react-hooks, Prettier.

## 6. Guardrails
What stops a bad agent change before it lands?
- 0: nothing
- 1: CI exists but does not run tests on PRs
- 2: CI runs build and tests on PRs; secrets kept out of the repo
- 3: plus agent-side guardrails: `.claude/settings.json` permissions, hooks that run checks, protected paths

## 7. Agent tooling
Are recurring workflows packaged for agents?
- 0: none
- 1: ad-hoc prompts kept somewhere
- 2: at least one project skill, command, subagent or MCP config in use
- 3: tooling covers the team's recurring workflows (migrations, release, new feature scaffolding)

## 8. Decision memory
Are the "why"s written down?
- 0: none; README setup is wrong or missing
- 1: README setup accurate
- 2: ADRs, or design notes for major decisions
- 3: plus a glossary of domain terms; decisions linked from code or CLAUDE.md
