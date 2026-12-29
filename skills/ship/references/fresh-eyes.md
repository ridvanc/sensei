# Fresh eyes

One look by an agent that did not do the work. You know why every choice was made, so you defend it; it does not, so it can object. Its worth is what it does not know: keep your reasons out of the prompt.

## Give it

- **The request**, in the user's own words, with the corrections they made on the way and any message of a customer or colleague they pasted. Not your summary: a summary already holds your reading of it. No request in this conversation: use what the user typed after the command and say the rest is unknown.
- **Who uses it**, in one line, if the request or the brief says so.
- **The result**: the paths of screenshots that already exist, and the staged diff as a command it can run, with this work's code files. Not the brief, a plan or anything else under `.sensei/`: your reasons are written there.

Leave out the plan, the options you weighed, why you chose this one, what you already see as weak, the suggestions of step 2, and any file to compare with: finding that is its job.

## Prompt

One general-purpose agent, on this session's model, not in the background: the commit waits for it. Fill the brackets, change nothing else:

```
Someone asked for the work below and it has just been finished by somebody else. Look at it as an outsider: you owe the choices made nothing.

Request, word for word: <request>
Who uses it: <one line, or "unknown">
Result: <screenshot paths>; `git diff --cached <base> -- <files>` in <repo path>

1. What was the person really after? Does this get them there, or only do what the words said?
2. Does the logic hold in real life? Forget the code for a moment and walk one ordinary case and two awkward ones through it, with real values, the way the business would meet them (half done, taken back, done twice, empty, on the last day, by the wrong person). Where does it give an answer the person would call wrong or unfair, miss a step, or decide something nobody decided?
3. Is there a clearly simpler way, or something in this product that already does it? Search the repo once for it.
4. Where does someone who meets this for the first time get stuck or misread it?

Read-only: change no file, run no build and no tests, open at most six files. No scores, no praise, nothing on naming, style or test coverage.

Answer in <the user's language>, at most three notes, the one that matters most first (wrong logic before looks), one sentence of at most 30 words each: what is wrong for whom, where (screen or file:line), what you would do instead. Only notes you would bother a busy colleague with. If there are none, answer "Nothing to add": that is a good result.
```

## Use what comes back

Check each note against the code or the screen before you pass it on. In your reply each note is one line of two short sentences, in this form, with nothing of yours added (no proof, no second alternative, no summary of the notes before or after them); the user asks when they want more:

> `<where>`: <what goes wrong, for whom>. <What to do instead, or the question to decide.>
> `Checkout.tsx:12`: a returning customer types the whole address again. Fill in the last one used.


- Something the user asked for is missing, or it is plainly broken: a defect, fix it as in step 2 and rerun what the fix touched.
- A rule nobody decided: not yours to decide either. Put it in the close as a question, with the case and what happens in it today ("The only approver is on leave: the request waits for ever. Should a deputy get it?"). With `pr`, `push` or `publish`, ask it before anything leaves the machine.
- It would throw the work away or change its direction (an existing screen already does this, the real need is another one): commit, then stop and ask before anything leaves the machine, also when `pr` or `push` was given. With `publish` in the config ask before the hand over, without a commit. One question: go on, or change it first.
- Anything else: a line in the close, not built.
- Drop a note only when it is wrong on the facts or the user already decided that point here. "We had a reason" is not a ground to drop it: pass it on with the reason in a few words.

One round. Never send the fixed work back for another look.
