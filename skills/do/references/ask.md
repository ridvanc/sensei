# Ask

The user wants an answer: how something works, why it is there, who changed it, whether a complaint is right, what could be done. Change no file. Read only what the answer needs.

## Answer

1. **The answer first**, in one or two sentences: yes or no, the reason, the rule. Then what supports it.
2. **Evidence**: the behavior as the user of the screen meets it, then `file:line` for the developer. Say what the answer rests on: code only, or seen in the running app (read-only on real records).
3. **History**, whenever the question is why, who, since when, or "it used to be different": give all of it at once, so nobody has to ask three times.
   - commit, author, date: `git log -S '<text>' -- <path>` or `git blame -L <from>,<to> <file>`, on the latest fetched default branch;
   - the pull request: the first merge that brought the commit in, `git log --merges --ancestry-path --reverse --format='%h %ad %s' <commit>..<default branch> | head -1`, as a link when the remote's address allows one;
   - whether it was on purpose: the commit message, a test that asserts it. No reason written anywhere: say that, do not guess one.

## When they ask what could be done

Also when they paste a request from the business and ask what you make of it. Take the wider view first (`../SKILL.md`, "The wider view"): the best option is often not one of the ways the request was worded.

- What happens today, and which part of the complaint is right.
- At most three options, the recommended one first: what the user would see, what it costs, what can break later (a renamed or deleted record, a new one nobody configured, old data).
- One question at the end: which one to build. The pick starts the matching flow in this conversation, without reading everything again.

## A text to send on

When the question comes from someone else (a business user, a customer, a colleague's message pasted in), end with a text the user can send as it is, in a quote block: two to four sentences in that person's language, what they see and what to do, no file, class or commit names.

## Close

At most fifteen lines before the text to send. No `/sensei:ship`, no coach note, no list of files read.
