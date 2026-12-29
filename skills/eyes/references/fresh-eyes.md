# Fresh eyes

One look by an agent that did not do the work. You know why every choice was made, so you defend it; it does not, so it objects the way a lead does who sees the result for the first time. Keep your reasons out of the prompt.

## When

Once per piece of work that builds something or changes behavior, when the code is written. Installing sensei is the user's standing request for this one agent; having looked yourself is no reason to skip it. It is not for:

- one file and a few lines that touch no business rule (a calculation, an approval or status flow, who may see or do what), docs, config;
- a refactor, or a bug fix with a test that failed first, unless the fix changes a business rule or more than three files;
- work that already had its look in this conversation, also when its notes were fixed since;
- "just do it", or a line in `team.md` that says so;
- a session with no agent tool: say "no outside look" in the close, and do not play the outsider yourself.

When the user asks for a look, run it at any size and on anything: a plan, an idea, a business request, a branch, someone else's pull request.

## Send it

Two calls at the end of the message that holds the last edits (calls run in order, so both see the finished code), in this order; two foreground calls would run one after the other:

1. the test and typecheck command with `; echo "exit $?"` at its end, with `run_in_background: true`;
2. one agent of the type `sensei:fresh-eyes`, in the foreground, with only these lines:

```
Request, word for word: <the user's own words, with their corrections and any message they pasted>
Used by: <one line, or "unknown">
Result: <diff command> in <repo path>; new files: <paths>; screenshots: <paths>
The lead's list: <path of .sensei/lead.md, or "none">
Answer in: <the user's language>
```

- The request is not your summary, which already holds your reading of it. No request in this conversation: what the user typed after the command, and "the rest is unknown".
- The diff command names this work's code files: `git diff HEAD -- <files>`, `git diff --cached <base> -- <files>` once staged, `git diff <base>...<branch>` for a branch. A diff leaves untracked files out: name them by path. For a plan or an idea, its text.
- Nothing of yours: no options you weighed, no weak spot you see, no brief, no advice. Finding that is its job.
- It runs on Sonnet. Pass `model: opus` only when the user asks for a stronger look.

When the agent is back, read the output file. No `exit` line yet: `until grep -q '^exit ' <output file>; do sleep 0.5; done; cat <output file>` ends the moment the command does; a fixed `sleep` only guesses. No close and no commit before it says `exit 0`.

## Use what comes back

Pass the notes on at once; open a file again only for a note you doubt. Mark them as theirs ("Fresh eyes:"), or write "Fresh eyes: nothing to add". Each is one line of two short sentences, at most 40 words, with nothing of yours added:

> `<where>`: <what goes wrong, for whom>. <What to do instead, or the question to decide.>
> `Checkout.tsx:12`: a returning customer types the whole address again. Fill in the last one used.

A note that repeats a line of the wider view takes its place. What each kind of note asks of you:

- **A defect**: something the user asked for is missing, or it is plainly broken (it crashes, or does not do what the request or a fact in `lead.md` says). Fix it and rerun what the fix touched.
- **A rule nobody decided**: not yours to decide either, also when today's answer looks plainly wrong and the change is one line (a paid invoice is still charged a fee). Leave the code as it is and close with the question, with the case and what happens in it today ("The only approver is on leave: the request waits for ever. Should a deputy get it?"). It is the note's second sentence, not an extra one. If the answer is the business's to give, write it for that person, without code words. In `/sensei:ship` with `pr`, `push` or `publish`, ask before anything leaves the machine.
- **It would throw the work away** or change its direction (a screen already does this, the real need is another one): stop and ask one question, go on or change it first. In `/sensei:ship`, commit before you ask, also with `pr` or `push`; with `publish` in the config ask before the hand over, without a commit.
- **Anything else**: a line in the close, not built. Number two or more, so that "1 and 3" is enough of an answer.
- **Drop** a note only when it is wrong on the facts, or the user or a fact in `lead.md` already decided it. "We had a reason" is no ground: pass it on with the reason in a few words.

When the user answers a rule question, now or after asking the business, add it as one fact to `.sensei/lead.md` (format in `lead.md`, next to this file) and say so: it is then never asked twice.

One round. Never send the fixed work back for another look.
