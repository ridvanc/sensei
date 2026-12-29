---
name: craft
description: Screen pipeline for user-facing work. Use when building a new screen, page or UI feature, changing an existing one, or when asked to polish, redesign or compare screens.
user-invocable: false
---

# Craft

A new screen should come out "used", not just "working". Quality is set by the brief, held by the project's existing patterns, and checked by looking at the result the way its user will.

Talk to the user in their language. The files below are in `references/`, next to this file.

No line-ending checks. Never two files whose names differ only in case. Run nothing while building; at the end, the work's tests and any throwaway render chained with the typecheck by `&&`, one shell call; never `commands.test_fast` or the full suite. A fix reruns what failed plus the test of any file it touched. A render that fails on its fake data is dropped, not fixed. Real records are read-only: screens save by themselves, so try an edit on faked data or a test record the user named.

## Modes

| Mode | When | Read |
|---|---|---|
| new | a new screen, page or user-facing feature | `brief.md`, then the build order below |
| change | adding to or changing an existing screen | nothing extra: the build order below |
| redesign | the user dislikes an existing screen | `redesign.md` |
| polish | it works but feels rough | `polish.md` |
| compare | "why is theirs better than mine" | `compare.md` |
| learn | "make mine as easy as this screen", "use what X did on the orders page", a teammate's screen | `learn.md` |

`craft-checklist.md` is the scoring bar for redesign, polish and compare. `.sensei/taste.md` of the repo the screen lives in, if it exists, raises it: read it once, with the files listed under its `## Extends`.

## Stop before building

No file is edited before the user has picked, in two cases:

- **redesign**: always. Read the screen, then show two or three directions (`redesign.md`, step 4) with your recommendation, and end the reply there.
- **new**, only when the request itself leaves the place or the approach open ("where could this go", "suggest something", "how would you do it"): put the options in the same batch as the questions, each with what it costs. A screen the user named ("add a settings page for…") is not open, even when the repo has gaps: announce craft new and go on with the brief and its guesses.

When another screen or an existing feature could solve it, that is one of the directions. "You are free to add filters" is room inside a direction, not a pick. Go straight to building only when the user described the design themselves or said "just do it".

## Build order (new and change)

Do the work, then look at the screen once. No checklist passes, no scoring rounds, no state specs unless the user asks for them.

1. **Understand**: the wider view first (`../do/SKILL.md`, "The wider view"): the announcement with its **Not said** line, before any file is written; settled while you read, answered in the close. Then, for a new screen only, at most four questions in one batch, with your guesses filled in. A change asks nothing it can infer from the repo.
2. **Walk it**: for a new screen, a redesign, or anything the user operates (a form, an editor, a picker, a builder). Go through the job once as its user and list every gesture from opening the screen to being done: click, drag, wait, look somewhere else, remember. Strike each one that serves only the software: a button to see the result, a second place to look, a choice the data already answers, a save nobody needs. What is left is the screen to build. The difference between a screen that works and one people like is usually here, not in the styling.
   A struck step the request itself named ("and a Preview button") is a solution somebody picked, not the need: build the shorter way when it does everything the named step did at about the same size, and say so in one line of the close. When it costs clearly more, build what was asked and offer the shorter way with its cost.
3. **Reference**: build with the components, tokens and words of `.sensei/ui.md` and the neighbouring screens; do not invent a new style.
4. **Build**: structure first, then the states that matter here (empty, loading, error, many), copy last.
5. **Look once**: see the real parent screen and read what the user would see. When the app already answers and is signed in (`run` in `.sensei/config.json`), open the screen there once, read-only. Otherwise a throwaway test with faked data, or `node <plugin root>/scripts/look.mjs` when `.sensei/look/` is set up. Start no server for a look; a sign-in it needs is asked for in the first reply, without waiting for it. Fix what is broken; keep anything else as a suggestion for the close. One render run. If it fails on the fake data rather than on the screen, do not chase it: delete the throwaway render and say "screen not seen" in the close.
6. **Hold it to the bar** (new and redesign, only if `.sensei/taste.md` exists): in the same look, with no extra run, go once through the principles and the patterns whose `When` fits, and fix the misses.
7. **Fresh eyes**: in one message the final test call with `run_in_background: true`, then the agent `sensei:fresh-eyes` for one outside look (`../eyes/references/fresh-eyes.md`). Its notes go in the close.

### Too much on screen

When the request is that a screen is crowded, or that its alerts, banners or notes should be grouped, the goal is the resting state: what the screen shows when it opens and the user does nothing.

- Resting state: one summary line, with a title, the count and a short tag for each kind ("Needs attention (4) · Invalid · Rejected 2 · Pending"). The whole group opens and closes from that line.
- Anything that blocks the user's next step (invalid fields, an error) opens the group by itself, also when it appears later.
- One item gets the same layout as many.
- At most one item's details open at a time; every existing action stays reachable from its row.
- When other screens show the same kind of list, build it once in the shared components folder and use it here.
- The open and close rules are logic: give them one small test of a pure function. The layout gets no test.
- Before done, render the real parent screen once (its existing test, a throwaway render, or the app), in the same test command as the logic test: a page with only the new piece misses errors in the parent.

## Close

One line with what the screen shows now and what it was seen with (a real record, faked data, not seen), the **Wider view** (at most three lines), the notes of the fresh eyes, or up to three suggestions of your own when they had none, then point to `/sensei:ship` or `/sensei:ship pr`. At most fifteen lines and about 200 words in all, every point said once; no list of new strings or changed files.
