# PR description

Write it once, ready to send or paste, in the language of the repo's recent pull requests or commits. Fill "What and why" from the request and the diff, "Risk" from the callers of what changed, and "How to test" from the commands that ran:

```markdown
## What and why
## How
## Risk and blast radius
## How to test
## Screenshots
<before and after, needed if UI changed>
```

Keep it short: a reviewer reads it in under a minute. If UI changed, list the screenshots in `.sensei/look/<screen>/` (one per state), and ask the user to drag the images into the PR; without them, say which screens to open.
