---
name: brief
description: Turn a short task request into a strong brief before any code is written, by asking who the user is, what question they bring, and what done looks like for them. Works for new features and for changes to existing screens. Use when the user runs /sensei:brief, or is about to start a user-facing feature or a change to an existing one (a screen, a flow, an API others consume) from a one-line request that describes data or mechanics rather than the user's job.
argument-hint: "<what you want to build>"
---

# Brief

The quality of the work is set before the first line of code. A request that describes **data** ("a mapping screen between template A and template B") gets a screen that shows data. A request that describes **the user's job** gets a screen built for that job. Your task: turn the first kind into the second, and teach the habit while doing it.

Talk to the user in their language. Write the brief file in English, or in the user's language if their team works in it.

## 1. Take the request

The request is in `$ARGUMENTS`. If it is empty, use the task the user just described. If there is none, ask for it in one line.

Before asking anything, look for what you can infer:
- Read `.sensei/taste.md` if it exists: the project's quality bar.
- Find related screens, endpoints or components in the repo. Existing patterns answer many questions.

### New or change?

If the request changes something that already exists (a feature added to an existing screen, a new column, a changed flow), use **change mode**:
- Find the existing screen or endpoint and read it first. Take a screenshot if the app is running and a browser tool is available.
- Describe today's flow in two or three lines: what the user does now.
- Collect what must not break: current actions, shortcuts, data other screens or integrations depend on.
- Note the patterns the change must follow: the components, wording and layout already used there.

## 2. Ask the missing questions

Ask only what you could not infer. Five questions at most, in one batch, with your best guess shown so the user can just confirm:

1. **Who** uses it? Role, and how technical they are.
2. **What question** do they bring when they open it? ("Is it ready?", "What is missing?", "Why did it fail?")
3. **What do they see when they succeed?** The moment the job is done.
4. **Quality bar**: a screen, product or example to match, inside or outside the product.
5. **Constraints**: data volume, performance, components that must be reused, permissions.

In change mode, replace questions 3 and 4 with:
- **What changes for the user?** Today they do X; after this change they do Y.
- **Who is affected?** Existing users have habits. Does anything move, disappear or change meaning?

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

For the craft bar, pick from `../polish/references/craft-checklist.md` (relative to this skill's directory). Choose the principles this task is most likely to miss.

## 4. Show the difference

Show the user's original request next to the brief's "User and job" and "Craft bar" sections. Name in one line each what the original was missing.

Example:

> **Yours**: "Field mapping screen between the infosheet template and the partner template."
> **Brief**: "A non-technical content manager must see, on opening, whether a partner will receive correct hotel information and what is missing."
> **Missing**: who the user is; the question they bring; that they need to see the result, not the schema.

## 5. Save and start

- Save the brief to `.sensei/briefs/YYYY-MM-DD-<slug>.md`.
- Offer to start the work from it. For anything larger than a few files, plan first and review the plan against the brief.
- When the work is done, suggest `/sensei:polish` with this brief as the bar.
