# Lead

The lead saw something the team did not. The ticket was solved; the point was in the lead's head and written nowhere. Take it out of there, from what they say and from what they change after the team was done, so that next time the question is asked before the lead has to.

`GATE` below means `python3 <plugin root>/hooks/gate.py`; the plugin root is three levels above this file's directory.

## The file

`.sensei/lead.md`, committed, so every developer's Claude asks the same questions. In English, or in the team's language if `team.md` uses it.

```markdown
# What the lead sees

## How the business works
- <one fact about the business the code does not tell>. (YYYY-MM)

## Questions
- <question>? When: <kind of work>. Look: <where in this product the answer is>. From: <the case, in a few words> (YYYY-MM).
```

For example:

```markdown
## How the business works
- A disputed invoice is frozen: no reminder, no fee, no interest until the dispute is closed. (2026-11)

## Questions
- Does every amount start from what is still open, not from the invoice total? When: fees, interest, reminders, balances. Look: `paidAmount`, `disputed` on Invoice. From: late fee charged on paid invoices (2026-11).
- Does the user see the result while choosing, without pressing or going anywhere? When: editors, builders, pickers, settings. Look: Preview, Apply and Refresh buttons. From: a screen builder with a separate preview (2026-12).
```

The file is about the work, never about the person: no name, no quote, no "the lead always…". At most 20 facts and 15 questions: a longer list is read by nobody. At the limit, merge two or drop the one that no longer catches anything.

## 1. Take the remark

In the user's words, a pasted message, a meeting note, or the comments of a pull request (`gh pr view <n> --comments`). Then find the work it is about: this conversation, the pull request, or the last commits that touch what it names. Read that diff and nothing more. If you cannot tell which work it is, ask.

## 2. Why it was missed

One line, honest, the first that fits:

- **Known only to the business**: nothing in the repo or the request says it. Becomes a fact, and a question if other work can meet it too.
- **Visible, nobody looked**: a field, another screen, a report or an old record showed it. Becomes a question with its `Look`.
- **Solved in the wrong place**: the request was already a solution, or the product already had one. Becomes a question about the job, not about the code.

A remark that is something else goes where it belongs: how to work in this repo to `team.md`, how this one screen or component should look to `taste.md` (`../../craft/references/learn.md`; also when the lead built the better version: "make mine like theirs"), a plain bug that no question would have caught (a typo, a crash) to the fix flow alone.

## 3. Write it one level up

The remark is about one case; the question has to catch the next one, which will look different. Go one step up, not three:

- "Did you think of partly paid invoices in the late fee?" is too narrow: it catches only the late fee.
- "Did you think of every case?" catches nothing.
- "Does every amount start from what is still open, not from the invoice total?" is right.

It is ready when both hold: asked before the work, it would have led to this remark; and it fits at least two other places in this product that you can name.

If the list already has a question that covers the remark, it was there and still missed: sharpen that one (a wider `When`, a more exact `Look`) instead of adding a second, and tell the user.

Write the lines, then show them. The user brought the remark for this, so it needs no separate yes.

## 4. Use it now

- The work the remark is about. The remark itself says what is right ("half paid, charged on the whole"): fix it now, in this reply, with the fix flow (`../../fix/SKILL.md`), and close once for both. It only says that something is missing: say what would change and ask whether to do it now.
- One targeted search for places where the same question is open today. List at most three, with `file:line` and what goes wrong there. Do not fix them.

With a profile, add the `seen` line with `lead 1` to the journal (`../../do/references/coach.md`, "Who saw it first").

Close in at most eight lines: why it was missed, the lines written, the places found, and that `.sensei/lead.md` has to be committed for the team to get it.

## Starting from nothing

Four ways to fill an empty list. Remarks the user remembers come before all of them (steps 2 and 3). In setup start with the starter list, it takes a minute; when the user asks to learn how their lead looks at things, start with the lead's own commits. Offer the others when that finds little.

**The starter list.** Five questions a manager asked of real screens, for a product with a user interface. Show them, let the user strike what does not fit, sharpen each `Look` with a name from this repo when you know one, and write the rest with `From: starter list`:

- Can the person see on the screen that the job is finished: what is not shown, what is empty, what has to be fixed? When: builders, editors, set-up screens, lists somebody has to complete. Look: real records, their empty and wrong values.
- Does it work with fewer movements than the ones the request names? When: choosing, ordering, adding, moving. Look: drag, dialogs, extra Add or Preview buttons.
- Does every item in a list say where it is used right now? When: picking things for more than one place. Look: the place each item is assigned to.
- Is the result shown at once with a real record, and does it say what happens to the empty values? When: templates, layouts, documents, exports. Look: the most incomplete record.
- Does the screen say in one sentence what a choice causes elsewhere, before it happens? When: moving, replacing, removing, sharing between pages. Look: what else changes with the same click.

A repo without screens skips it.

**From what they changed after the team was done.** `GATE follow-ups "<name or email>"` lists the lead's commits on files somebody else had touched in the 30 days before, each with that earlier commit. That gap is the difference between finished and right. Pick at most eight whose subject sounds like changed behavior, not a rename or a version bump, and read each pair: `git show <earlier>` and `git show <lead's> -- <files>`. For each, one question: what did they see that the earlier work did not? Several commits with the same answer are the best find: that is what the team misses as a habit.

**From old reviews.** With `gh` signed in: `gh api "repos/{owner}/{repo}/pulls/comments?per_page=100&sort=created&direction=desc"` and the same for `issues/comments`, keeping only the lead's login (ask for it). Any other host: ask the user to paste a few comments or messages. Leave out naming, style and typos; keep the remarks that changed what was built.

**From the lead.** Give the user a message to send, in a quote block, in the team's language, in their own voice, that takes ten minutes to answer, by voice note too:

> We want to see the things you see before you have to tell us. Could you answer these five in a few words?
> 1. When a request comes in from the business, what do you ask or check first?
> 2. What do we miss most often? Two or three real examples.
> 3. Which numbers or statuses have to agree everywhere, and where do they usually drift apart?
> 4. When our part is done, who works with the result next, and what do they need?
> 5. What went wrong with a customer once that must never happen again?

From commits, reviews or the lead's answer: turn it into at most eight lines as in step 3, the ones that would have caught most first, show them with the case behind each, and write the ones the user picks: you read intentions out of a diff here, and the user knows which are right.
