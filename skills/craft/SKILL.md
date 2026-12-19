---
name: craft
description: Screen pipeline for user-facing work. Use when building a new screen, page or UI feature, changing an existing one, or when asked to polish, redesign or compare screens.
user-invocable: false
---

# Craft

A new screen should come out "used", not just "working". Quality is set by the brief, held by the project's existing patterns, and checked by looking at the result the way its user will.

Talk to the user in their language. The files below are in `references/`, next to this file.

## Modes

| Mode | When | Read |
|---|---|---|
| new | a new screen, page or user-facing feature | `brief.md`, then build, then `polish.md` (one round) |
| change | adding to or changing an existing screen | `brief.md` in change mode, then build, then `polish.md` on the change only |
| redesign | the user dislikes an existing screen | `redesign.md` |
| polish | it works but feels rough | `polish.md` |
| compare | "why is theirs better than mine" | `compare.md` |
| learn | "make mine as easy as this screen", "use what X did on the orders page", a teammate's screen | `learn.md` |

`craft-checklist.md` is the scoring bar for all modes. `.sensei/taste.md`, if it exists, raises it: read it with `GATE taste` (it includes the repos listed under `## Extends`). `GATE` means `python3 <plugin root>/hooks/gate.py`.

## Build order (new and change)

`LOOK` means `node <plugin root>/scripts/look.mjs`; the plugin root is two levels above this skill's directory. Write the path out in every command: a shell variable for it makes Claude Code stop and ask permission.

1. **Understand**: the brief asks at most four questions in one batch, with your guesses filled in: who uses it, what question they open it with, what success looks like, constraints. Ask only what you cannot infer from the repo. Its output: the brief, an acceptance list and a state list.
2. **Reference**: read `.sensei/ui.md` and look at the golden screen in `.sensei/ref/`. Build with those components, tokens and words; do not invent a new style. From `GATE taste`, list the patterns whose `When` fits this screen: each one becomes an item of the acceptance list, built with its `How`. Without `ui.md`, find the equivalents yourself and suggest `/sensei:setup ui` once.
3. **Build**: structure first, then every state (default, empty, loading, error, partial, many rows, no permission), copy last. Then `GATE patterns`: add each missing pattern whose `When` fits.
4. **Look** (script, no model tokens): write `.sensei/look/<screen>.json` with one entry per state, faking the API with `page.route` (format in the script's header), and run `LOOK .sensei/look/<screen>.json`. Fix every console error, page error, horizontal overflow and critical axe finding it reports before going on. Check words with page text, not screenshots. If Playwright or the dev server is not available, say so and reason through the states from the code instead.
5. **Critique**: medium and large screens only. Start the `critic` agent with at most 6 screenshots from `.sensei/look/<screen>/`, the brief, `references/craft-checklist.md`, the output of `GATE taste` saved to `.sensei/look/<screen>/taste.md`, and the golden screen if they exist. It never sees code.
6. **Polish**: if the score is under the bar (`taste.md`, default 80%), fix the top three gaps, rerun the look script for the changed states only (`--only empty,error`), and ask the critic again with only those screenshots. Two rounds at most; then report what is still below the bar.
7. **Proof** (new screens only, and not when `.sensei/config.json` has `"gates": {"verifier": false}`): copy `templates/state-spec.ts` (at the plugin root) next to the project's e2e tests, fill in the states, and run it. It stays in the repo; `/sensei:ship` lists it in the PR.

Changes to an existing screen skip step 7: its existing tests cover it. Small ones skip step 5 too: look at the changed state, polish once.

### Too much on screen

When the request is that a screen is crowded, or that its alerts, banners or notes should be grouped, the goal is the resting state: what the screen shows when it opens and the user does nothing.

- Resting state: one summary line, with a title, the count and a short tag for each kind ("Needs attention (4) · Invalid · Rejected 2 · Pending"). The whole group opens and closes from that line.
- Anything that blocks the user's next step (invalid fields, an error) opens the group by itself, also when it appears later.
- One item gets the same layout as many.
- At most one item's details open at a time; every existing action stays reachable from its row.
- When other screens show the same kind of list, build it once in the shared components folder and use it here.
- The open and close rules are logic: give them one small test of a pure function. The layout gets no test.
- Before done, render the real parent screen once (its existing test, a throwaway render, or the app): a page with only the new piece misses errors in the parent.

Done means: the score is at or above the bar, every state was seen, no console errors, no critical axe findings, and for a new screen the state spec is green.

## Close

One line with the score, the states seen and what remains, then point to `/sensei:ship`, which adds the screenshots from `.sensei/look/` to the PR description.
