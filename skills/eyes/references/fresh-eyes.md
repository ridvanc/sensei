# Fresh eyes

One look by an agent that did not do the work. You know why every choice was made, so you defend it; it does not, so it can object the way a lead does who sees the result for the first time. Its worth is what it does not know: keep your reasons out of the prompt.

## When

Once per piece of work, when the code is written, in the same message as the final test and typecheck call, so it costs little waiting. Bug fixes, refactors and medium changes included. Installing sensei is the user's standing request for this one agent. Having looked yourself is no reason to skip it.

Skip it for:

- one file and a few lines that touch no business rule (a calculation, an approval or status flow, who may see or do what), fix's short path, docs, config;
- work that already had its look in this conversation, also when its notes were fixed since;
- "just do it", or a line in `team.md` that says so;
- a session with no agent tool: say "no outside look" in the close, and do not play the outsider yourself.

When the user asks for a look, run it at any size and on anything: a plan, an idea, a business request, a branch, someone else's pull request.

## Give it

- **The request**, in the user's own words, with the corrections they made on the way and any message of a customer or colleague they pasted. Not your summary: a summary already holds your reading of it. No request in this conversation: use what the user typed after the command and say the rest is unknown.
- **Who uses it**, in one line, if the request or the brief says so.
- **The result**: the paths of screenshots that already exist, and the diff as a command it can run, with this work's code files: `git diff HEAD -- <files>`, `git diff --cached <base> -- <files>` once staged, `git diff <base>...<branch>` for a branch. Git leaves untracked files out of a diff: name new ones by path. For a plan or an idea, its text.
- **The lead's list**: the path of `.sensei/lead.md`, if it exists. Nothing else under `.sensei/`, no brief and no plan: your reasons are written there.

Leave out the options you weighed, why you chose this one, what you already see as weak, your own suggestions, and any file to compare with: finding that is its job.

## Prompt

One general-purpose agent, on this session's model, not in the background: the close waits for it. Fill the brackets, change nothing else. For a plan or an idea, replace "has just been finished by somebody else" with "is about to be built":

```
Someone asked for the work below and it has just been finished by somebody else. Look at it the way the most experienced person on this product would: they know the business, they did not do this work, and they ask "why did nobody see this?". You owe the choices made nothing.

Request, word for word: <request>
Who uses it: <one line, or "unknown">
Result: <screenshot paths>; `<diff command>` in <repo path>; new files: <paths>
The lead's list: <path of lead.md, or "none">

1. What was the person really after? Follow them one step before this work and one step after it: does it get them to the end of their job, or only do what the words said?
2. Does the logic hold in real life? Forget the code for a moment and walk one ordinary case and two awkward ones through it, with real values, the way the business would meet them (half done, taken back, done twice, empty, on the last day, by the wrong person). Where does it give an answer the person would call wrong or unfair, miss a step, or decide something nobody decided?
3. Is this the right place to solve it? Search the repo for who else uses the same data or rule (another screen, a report, an export, an integration, records that already exist) and for something that already does this. What now disagrees, what was forgotten, what would have been simpler?
4. For each question on the lead's list whose "When" fits: what is the honest answer here?
5. Only for a screen: do the job on it once, gesture by gesture, from opening it to being done. Which click, wait, look somewhere else or thing to remember could vanish because the screen shows the result by itself or already knows the answer? Where does a newcomer get stuck?

Read-only: change no file, run no build and no tests, open at most eight files. No scores, no praise, nothing on naming, style or test coverage.

Answer in <the user's language>, at most three notes, first the one that would cost most if nobody noticed (wrong direction or wrong logic, then work the user should not have to do, looks last), one sentence of at most 30 words each: what is wrong for whom, where (screen or file:line), what you would do instead. Only notes you would bother a busy colleague with. If there are none, answer "Nothing to add": that is a good result.
```

## Use what comes back

Check each note against the code or the screen before you pass it on. In your reply each note is one line of two short sentences, in this form, with nothing of yours added (no proof, no second alternative, no summary of the notes before or after them); the user asks when they want more:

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
