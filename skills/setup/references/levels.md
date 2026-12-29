# Tracks and levels

Seven tracks. Each level is defined by observable evidence, not by knowledge claims. A developer is at the highest level whose evidence they can show.

L0 = not yet doing L1.

## A. Context engineering
Giving the agent the right knowledge at the right cost.

- **L1 Uses**: writes clear task prompts with goal, constraints and done-criteria; points the agent at relevant files instead of pasting.
- **L2 Configures**: repo has an accurate, concise CLAUDE.md (commands, architecture map, conventions, gotchas) that they keep up to date.
- **L3 Builds**: layers context deliberately: nested CLAUDE.md per area, skills with references loaded on demand, memory used for durable facts.
- **L4 Standardizes**: team-wide context conventions; reviews context files like code; measures where agents waste effort.

## B. Verification
Making agent output provably correct.

- **L1 Uses**: reviews every AI diff before accepting; runs tests after AI changes.
- **L2 Configures**: asks the agent to write or run tests as the done-criterion; single-command test loop the agent can run itself.
- **L3 Builds**: hooks or CI that block bad changes (format, types, tests, forbidden patterns); test-first workflow with the agent.
- **L4 Standardizes**: team review policy for AI-written code; tracks escaped defects from AI changes.

## C. Delegation
Sizing and splitting work so agents can run with it.

- **L1 Uses**: hands the agent well-bounded single tasks.
- **L2 Configures**: uses plan mode or a written plan before large changes; breaks features into agent-sized steps.
- **L3 Builds**: runs subagents or parallel sessions/worktrees on independent work; designs custom subagents.
- **L4 Standardizes**: team playbook for what to delegate, how to brief, and how to merge parallel work.

## D. Extending
Turning repeated work into tooling.

- **L1 Uses**: uses existing slash commands, skills and plugins.
- **L2 Configures**: project `.claude/settings.json` with permissions; installs and configures MCP servers.
- **L3 Builds**: has written at least one skill, hook, subagent or MCP server that runs in a real repo.
- **L4 Standardizes**: ships a team plugin or shared skills; maintains them with evals or usage feedback.

## E. AI product building
Putting models inside the product.

- **L1 Uses**: has called an LLM API from code (prompt in, text out).
- **L2 Configures**: structured outputs, tool use, streaming, prompt caching; handles errors and cost.
- **L3 Builds**: shipped an agent, RAG or multi-step AI feature to real users.
- **L4 Standardizes**: eval suite gating prompt and model changes; monitors quality, cost and latency in production.

## F. Craft
Turning work that does the job into work people enjoy using.

- **L1 Uses**: aims for "used", not just "works"; looks at the result as its user would before calling it done.
- **L2 Configures**: briefs describe the user's job, the question they bring and a quality bar or example, not only the data.
- **L3 Builds**: every user-facing change gets a critique and polish round; the project keeps a taste file of principles.
- **L4 Standardizes**: the team shares a quality bar; reviews check craft, not only correctness.

## G. Judgment
Seeing what a piece of work is for and what it leaves out, before someone else has to point it out.

- **L1 Uses**: solves the request as worded; the open cases come up in review or after release.
- **L2 Configures**: names the open cases (half done, taken back, records that already exist, the wrong person) before building, and gets them answered by the business.
- **L3 Builds**: questions the request itself: finds the real need, the right place to solve it and what else has to change with it. The lead rarely adds anything.
- **L4 Standardizes**: writes the questions others work from, and sees in their work what they missed.

Evidence: the `seen` lines in `~/.claude/sensei/journal.md`, and how often the lead still changes finished work (`gate.py follow-ups`).
