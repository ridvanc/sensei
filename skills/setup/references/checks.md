# Checkup checks

Apply only the sections for files that exist. Kinds: Broken, Risk, Drift, Waste.

## CLAUDE.md and AGENTS.md

- **Drift**: commands that do not exist (check `package.json` scripts, `*.csproj`/`*.sln`, `Makefile`, `justfile`). Paths, folders and class names that are gone.
- **Broken**: `@path` imports that do not resolve.
- **Waste**: generic advice the model already follows ("write clean code", "use meaningful names", "follow SOLID").
- **Waste**: the root file is over ~300 lines, or holds long procedures needed only for some tasks. Move them into a skill (loaded on demand) or into a nested CLAUDE.md for that folder.
- **Waste**: the same content appears in CLAUDE.md and AGENTS.md, or in root and nested files. Keep one source of truth.
- **Drift**: the two files contradict each other (different test command, different conventions).
- Rules a tool could enforce ("always run prettier", "never edit generated files") belong in a hook, a linter or CI. Report them as **Waste** with that fix.
- **Missing essentials** (report as Drift): build, test and lint commands; a short architecture map; gotchas and non-obvious decisions.
- **Risk**: secrets, tokens, internal URLs carrying credentials.
- **Risk**: `CLAUDE.local.md` committed to git. It is meant to stay personal; add it to `.gitignore`.

## .claude/settings.json and settings.local.json

- **Broken**: invalid JSON. Comments and trailing commas are not allowed.
- Known top-level keys include `permissions`, `env`, `hooks`, `model`, `statusLine`, `enabledPlugins`, `outputStyle`, `apiKeyHelper`, `enableAllProjectMcpServers`, `enabledMcpjsonServers`, `disabledMcpjsonServers`, `cleanupPeriodDays`, `includeCoAuthoredBy`. Report other keys as unverified: they may be ignored.
- `permissions` takes `allow`, `deny`, `ask`, `defaultMode` and `additionalDirectories`.
- Rule syntax is `Tool` or `Tool(specifier)`, with tool names capitalized: `Bash`, `Read`, `Edit`, `Write`, `WebFetch`, `mcp__server__tool`.
  - **Broken**: lowercase tool names, or a missing parenthesis.
  - **Broken**: `Bash(npm run test)` matches only that exact command. For a prefix, use `Bash(npm run test:*)`.
  - `WebFetch(domain:example.com)` takes a domain, not a URL.
- **Risk**: `Bash`, `Bash(*)` or a broad `Write` in `allow` of the committed `settings.json`.
- **Risk**: `"defaultMode": "bypassPermissions"` in a committed file.
- **Risk**: no `deny` rules for secrets. Suggest `Read(./.env)`, `Read(./.env.*)`, `Read(./secrets/**)`.
- A rule in both `allow` and `deny`: `deny` wins. Report it as **Drift**, since it is confusing.
- **Risk**: `env` values that look like secrets in a committed file.
- **Risk**: `settings.local.json` committed to git. It is meant to stay personal.

## Hooks

Hooks live in the `hooks` key of a settings file, or in a plugin's `hooks/hooks.json`.

- Structure: `{ "<Event>": [ { "matcher": "...", "hooks": [ { "type": "command", "command": "...", "timeout": 60 } ] } ] }`.
  - **Broken**: the inner `hooks` array is missing, or `command` sits directly under the event.
- Events documented as of December 2026: `SessionStart`, `Setup`, `UserPromptSubmit`, `UserPromptExpansion`, `PreSkillShellCommand`, `PreToolUse`, `PermissionRequest`, `PermissionDenied`, `PostToolUse`, `PostToolUseFailure`, `PostToolBatch`, `Notification`, `MessageDisplay`, `SubagentStart`, `SubagentStop`, `TaskCreated`, `TaskCompleted`, `Stop`, `StopFailure`, `Interrupt`, `TeammateIdle`, `InstructionsLoaded`, `ConfigChange`, `CwdChanged`, `DirectoryAdded`, `FileChanged`, `WorktreeCreate`, `WorktreeRemove`, `PreCompact`, `PostCompact`, `PreModelSwitch`, `PostModelSwitch`, `Elicitation`, `ElicitationResult`, `SessionEnd`. Report an event outside this list as unverified, never as broken: the list grows.
- `matcher` applies to tool events. It matches tool names (`Edit|Write`, `Bash`, `mcp__.*`) and is case-sensitive. **Broken**: a lowercase `edit`.
- **Broken**: a blocking guard that uses `exit 1`. Only `exit 2` blocks in `PreToolUse` (stderr goes to Claude), or exit 0 with `hookSpecificOutput.permissionDecision: "deny"`. `Stop` and `SubagentStop` block with `{"decision": "block", "reason": "..."}`; a Stop hook that blocks without checking `stop_hook_active` can loop.
- Hook `timeout` is in seconds; the default for command hooks is 600.
- **Broken**: a relative script path. Hooks run with an unpredictable working directory. Use `"$CLAUDE_PROJECT_DIR"/path` in project settings and `${CLAUDE_PLUGIN_ROOT}` in plugins, and quote paths that may contain spaces.
- **Broken**: a missing script, or one that is not executable when called directly. `bash -n` fails.
- **Waste**: slow work on every `PostToolUse`, such as a full test suite. Narrow the matcher, scope it to changed files, or move it to `Stop`.
- **Waste**: large stdout from `SessionStart` or `UserPromptSubmit`. That output enters the context on every session or prompt.
- **Risk**: hooks that download and execute code (`curl ... | sh`), or send code or prompts to external hosts.

## Skills (.claude/skills/<name>/SKILL.md)

- **Broken**: no frontmatter; `name` missing or not matching the folder; `name` not lowercase-with-hyphens; `description` missing.
- **Broken (never triggers)**: a vague description ("helps with code"). It must say what the skill does and when to use it ("Use when…").
- **Waste**: a description so broad it triggers on unrelated work.
- **Broken**: files referenced in the body do not exist.
- **Waste**: a body over ~500 lines. Split it into `references/` files loaded on demand.
- **Risk**: a skill with side effects (deploy, release, migrations, sending messages) without `disable-model-invocation: true`, so the model can start it unasked.

## Commands (.claude/commands/**/*.md)

- **Drift**: `$ARGUMENTS`, `$1` or `$2` used in the body but not reflected in `argument-hint`, or the reverse.
- **Waste**: a command that duplicates a skill. Prefer one; skills can be invoked as slash commands too.

## Subagents (.claude/agents/*.md)

- **Broken**: `name` or `description` missing.
- **Waste**: a description that does not say when to delegate to the agent, so it is never chosen.
- **Risk**: `tools` broader than the job (a reviewer with `Edit` or `Write`). Omitting `tools` grants all tools.
- **Broken**: `model` not one of `sonnet`, `opus`, `haiku`, `inherit`, or a full model id.

## .mcp.json

- **Broken**: invalid JSON, or no `mcpServers` root key.
- **Broken**: a stdio server whose `command` is not on PATH (`command -v`).
- **Broken**: an `http` or `sse` server without `url`.
- **Risk**: inline secrets in `env` or `headers`. Use `${VAR}` expansion and set the variable outside the repo.
- **Waste**: duplicate servers, or servers no workflow uses. Every server's tools cost context.

## Git hygiene

- `.gitignore` should list `.claude/settings.local.json` and `CLAUDE.local.md`.
