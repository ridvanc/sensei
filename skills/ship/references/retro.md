# Retro

A few lines after the commit that make the next piece of work better. No new reading, no rediscovery: the facts come from the script and from this conversation.

## 1. Facts

Run `GATE retro` (add `--base <sha>` if this work spans more than the last commit). It prints JSON:

- `size`: small | medium | large, from the diff;
- `changed`: files and lines;
- `verified`: the commit trailer (`build,test,review`, `skipped`, or `ungated`);
- `gate_events`: how often the gates fired during this work (`edit_red`, `stop_block`, `commit_block`, `unverified`);
- `tokens`: model usage since the work started, with the cache hit rate;
- `clean`: true when the commit is verified and no gate had to stop or mark anything;
- `context`: whether the work started from `GATE context`, how many files it selected, how many reads fell outside the selection, and re-reads of the same file;
- `project_map`: `ok`, `stale` (with the missing references and unmapped folders) or `missing`.

If it prints `{"retro": "off"}`, skip the retro.

## 2. Say it

**Clean and small**: one line, nothing else.

> Retro: clean. <files> files, <lines> lines, verified, ~<tokens>k tokens.

**Otherwise**: at most three lines.

1. What went well: one concrete thing from this work.
2. Where time or tokens were lost: tie it to a fact (a gate that fired twice on the same test, a review mark missing, rediscovering the test command, a large token count for a small diff).
3. One change for next time.

If that change can become a guard, propose it concretely, and apply it only on the user's yes:

| Lost because… | Guard |
|---|---|
| The same mistake the scan or a check could catch | a lint rule, an extra `checks` entry, or an architecture test |
| A repo fact was looked up again | one line in CLAUDE.md |
| A screen missed the quality bar the same way twice | a principle in `.sensei/taste.md` (append at the end) |
| A manual step was repeated | a hook or a script |
| Most reads fell outside the context selection | a `## Vocabulary` line or a better pattern reference in `.sensei/project.md` |
| `project_map` is `stale` | fix the listed lines in `.sensei/project.md` (never a full rebuild) |

If coach mode is not `off` and a coach signal from `../../do/references/coach.md` clearly applies, it replaces line 3. One note at most.

## 3. Log

Append the journal line with the same script:

```
GATE retro --log "<the one change, or 'clean'>" --type <fix|feature|screen|change|refactor>
```

It writes `date | repo | type | size | verified | tokens | lesson | ctx` to `~/.claude/sensei/journal.md` (`ctx` or `noctx`: whether the work started from a context selection) and resets the gate counters for the next piece of work.
