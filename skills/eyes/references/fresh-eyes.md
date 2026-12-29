# Fresh eyes

One look by an agent that did not do the work. You know why every choice was made, so you defend it; it does not, so it can object the way a lead does who sees the result for the first time. Its worth is what it does not know: keep your reasons out of the prompt.

## When

Once per piece of work that builds something or changes behavior, when the code is written, side by side with the final test and typecheck call ("Send it"). Installing sensei is the user's standing request for this one agent. Having looked yourself is no reason to skip it.

Skip it for:

- one file and a few lines that touch no business rule (a calculation, an approval or status flow, who may see or do what), docs, config;
- a bug fix with a test that failed first, unless it changes a business rule or more than three files; a refactor, whose tests already say that nothing changed;
- work that already had its look in this conversation, also when its notes were fixed since;
- "just do it", or a line in `team.md` that says so;
- a session with no agent tool: say "no outside look" in the close, and do not play the outsider yourself.

When the user asks for a look, run it at any size and on anything: a plan, an idea, a business request, a branch, someone else's pull request.

## Send it

Two calls in one message, in this order:

1. the test and typecheck command with `; echo "exit $?"` at its end, with `run_in_background: true`;
2. one agent of the type `sensei:fresh-eyes`, in the foreground.

Two foreground calls in one message run one after the other, and the user waits for both in turn. When the agent is back, read the output file. No `exit` line yet: `until grep -q '^exit ' <output file>; do sleep 0.5; done; cat <output file>` ends the moment the command does; a fixed `sleep` only guesses. No close and no commit before it says `exit 0`.

The agent knows its questions and its form, so the prompt is only these lines, with no advice of yours:

```
Request, word for word: <the user's own words, with their corrections and any message they pasted>
Used by: <one line, or "unknown">
Result: <diff command> in <repo path>; new files: <paths>; screenshots: <paths>
The lead's list: <path of .sensei/lead.md, or "none">
Answer in: <the user's language>
```

- The request is not your summary: a summary already holds your reading of it. No request in this conversation: what the user typed after the command, and "the rest is unknown".
- The diff command names this work's code files: `git diff HEAD -- <files>`, `git diff --cached <base> -- <files>` once staged, `git diff <base>...<branch>` for a branch. Git leaves untracked files out of a diff: name new ones by path. For a plan or an idea, its text.
- The agent runs on Sonnet, whatever model the session uses. Pass `model: opus` in the call only when the user asks for a stronger look.
- Your reasons stay out: the options you weighed, what you already see as weak, a file to compare with, the brief. Finding that is its job.

## Use what comes back

Pass the notes on at once. Open a file again only for a note that you know nothing about or doubt, and fix only what is a defect below. A note that repeats a line of the wider view takes its place: every point is said once. In your reply each note is one line of two short sentences, at most 40 words, in this form, with nothing of yours added (no proof, no second alternative, no summary of the notes before or after them); the user asks when they want more:

> `<where>`: <what goes wrong, for whom>. <What to do instead, or the question to decide.>
> `Checkout.tsx:12`: a returning customer types the whole address again. Fill in the last one used.

Mark them as theirs ("Fresh eyes:"), and write "Fresh eyes: nothing to add" when there were none.

- Something the user asked for is missing, or it is plainly broken (it crashes, or it does not do what the request or a fact in `lead.md` says): a defect. Fix it and rerun what the fix touched.
- A rule nobody decided: not yours to decide either, also when today's answer looks plainly wrong and the change is one line (a paid invoice is still charged a fee). The request did not say it, so leave the code as it is and put it in the close as a question, with the case and what happens in it today ("The only approver is on leave: the request waits for ever. Should a deputy get it?"). In `/sensei:ship` with `pr`, `push` or `publish`, ask it before anything leaves the machine. If the answer is the business's to give, write the question so the user can send it on as it is: that person's language, no code words. It takes the place of the note's second sentence, it does not come on top of it.
- It would throw the work away or change its direction (an existing screen already does this, the real need is another one): stop and ask one question, go on or change it first. In `/sensei:ship`, commit before you ask, also when `pr` or `push` was given; with `publish` in the config ask before the hand over, without a commit.
- Anything else: a line in the close, not built. With two or more such lines number them, so that "1 and 3" is enough of an answer to have them built.
- Drop a note only when it is wrong on the facts, or the user or a fact in `lead.md` already decided that point. "We had a reason" is not a ground to drop it: pass it on with the reason in a few words.

**Keep the answer.** When the user answers a rule question, now or after asking the business, add it as one fact to `.sensei/lead.md` (format in `lead.md`, next to this file) and say so in a few words. The same question is then never asked twice, and the next piece of work starts knowing it.

One round. Never send the fixed work back for another look.
