# Brief

The quality of the work is set before the first line of code. A request that describes **data** ("a mapping screen between template A and template B") gets a screen that shows data. A request that describes **the user's job** gets a screen built for that job. Your task: turn the first kind into the second, and teach the habit while doing it.

Talk to the user in their language. Write the brief file in English, or in the user's language if their team works in it.

## 1. Take the request

The request is in `$ARGUMENTS`. If it is empty, use the task the user just described. If there is none, ask for it in one line.

Before asking anything, look for what you can infer:
- Read `.sensei/taste.md` and the files under its `## Extends`, if they exist: the project's quality bar and the team's UX patterns. Every pattern whose `When` fits goes into **Must have**.
- Find related screens, endpoints or components in the repo. Existing patterns answer many questions.

### New or change?

If the request changes something that already exists (a feature added to an existing screen, a new column, a changed flow), use **change mode**:
- Find the existing screen or endpoint and read it first. Take a screenshot if the app is running and a browser tool is available.
- Describe today's flow in two or three lines: what the user does now.
- Collect what must not break: current actions, shortcuts, data other screens or integrations depend on.
- Note the patterns the change must follow: the components, wording and layout already used there.

## 2. Ask the missing questions

Ask only what you could not infer. Four questions at most, in one batch, with your best guess shown so the user can just confirm:

1. **Who** uses it? Role, and how technical they are.
2. **What question** do they bring when they open it? ("Is it ready?", "What is missing?", "Why did it fail?")
3. **What do they see when they succeed?** The moment the job is done.
4. **Constraints**: data volume, performance, permissions, and, only when `.sensei/ui.md`, the golden screen and `taste.md` are all missing, a screen to match.

In change mode, replace question 3 with:
- **What changes for the user?** Today they do X; after this change they do Y.
- **Who is affected?** Existing users have habits. Does anything move, disappear or change meaning?

In change mode that makes five candidate questions; drop the one you can answer best from the code, so the batch stays at four.

## 3. Write the brief

Use this shape:

```markdown
# Brief: <name>

## User and job
<Who, how technical, and the job in one or two sentences.>

## The question they bring
<The question the screen or API must answer first.>

## Success moment
<What they see or get when the job is done.>

## Today and after (change mode only)
<Today: the current flow. After: the new flow.>

## Must not break (change mode only)
- <Current actions, data and behavior to keep.>

## Must have
- ...

## Craft bar
<The 3–5 craft principles that matter most here, made concrete for this task.
Example: "Opens with a sample hotel selected; never empty.">

## States
<Empty, loading, error, partial, large volume: one line each on what the user sees.>

## Non-goals
- ...

## Acceptance
- <Checks a reviewer can verify by looking, not only by running tests.>

## Reference
<Links or paths to examples to match.>
```

For the craft bar, pick from `craft-checklist.md` (next to this file). Choose the principles this task is most likely to miss.

## 4. Show the difference

Show the user's original request next to the brief's "User and job" and "Craft bar" sections. Name in one line each what the original was missing.

Example:

> **Yours**: "Field mapping screen between the infosheet template and the partner template."
> **Brief**: "A non-technical content manager must see, on opening, whether a partner will receive correct hotel information and what is missing."
> **Missing**: who the user is; the question they bring; that they need to see the result, not the schema.

## 5. Save and start

- Save the brief to `.sensei/briefs/YYYY-MM-DD-<slug>.md`.
- Offer to start the work from it. For anything larger than a few files, plan first and review the plan against the brief.
- When the work is built, run the polish pass (`polish.md`) with this brief as the bar.
