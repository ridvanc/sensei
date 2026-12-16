#!/usr/bin/env python3
"""Replay past commits through the context router and score it.

For each recent non-merge commit that changed code, the commit subject is the task.
The router runs on the parent commit (a detached worktree, so the repo is untouched)
and its selection is compared with the code files the commit really changed:

  recall  share of the changed files the selection named (files, deps, tests, references)
  share   selected bytes / all code bytes: an upper bound of what reading the selection costs
          against reading the code at large; not a token count

Usage: python3 scripts/context_replay.py <repo> [--commits 30] [--map project.md]
  --map   use this project map at every replayed commit (to measure what a map adds)
Read-only for <repo> apart from a temporary worktree that is removed at the end.
"""

import json
import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "hooks"))
import gate  # noqa: E402


def main(argv):
    repo = os.path.abspath(argv[1]) if len(argv) > 1 else os.getcwd()
    n = int(argv[argv.index("--commits") + 1]) if "--commits" in argv else 30
    map_text = None
    if "--map" in argv:
        with open(argv[argv.index("--map") + 1], encoding="utf-8") as f:
            map_text = f.read()
    log = gate.git(repo, "log", "--no-merges", "--format=%H%x1f%s", "-n", str(n * 4)).splitlines()
    tmp = tempfile.mkdtemp(prefix="ctx-replay-")
    wt = os.path.join(tmp, "wt")
    rows = []
    try:
        gate.git(repo, "worktree", "add", "-q", "--detach", wt, "HEAD", check=True)
        for line in log:
            if len(rows) >= n:
                break
            sha, _, subject = line.partition("\x1f")
            changed = [p for p in gate.git(repo, "diff", "--name-only", sha + "^", sha).splitlines()
                       if os.path.splitext(p)[1].lower() in gate.CODE_EXT
                       and gate.kind_of(p) != "test" and not gate.NOISE_DIR.search(p)]
            if not changed or len(changed) > 15:
                continue
            gate.git(wt, "checkout", "-q", "--force", "--detach", sha + "^", check=True)
            if map_text is not None:
                os.makedirs(os.path.join(wt, ".sensei"), exist_ok=True)
                with open(os.path.join(wt, gate.MAP_FILE), "w", encoding="utf-8") as f:
                    f.write(map_text)
            files = set(gate.code_files(wt))
            changed = [p for p in changed if p in files]  # new files cannot be found, only modeled
            if not changed:
                continue
            sel = gate.select_context(wt, subject)
            picked = ([p for p, _ in sel["files"]] + [d for d, _ in sel["deps"]] + sel["tests"]
                      + [p for _, p, _ in sel["references"]])
            total = sum(gate.file_size(wt, p) for p in files) or 1
            hit = [p for p in changed if p in picked]
            rows.append({"commit": sha[:7], "task": subject[:70], "changed": len(changed),
                         "picked": len(picked), "recall": round(len(hit) / len(changed), 2),
                         "share": round(sum(gate.file_size(wt, p) for p in picked) / total, 4)})
    finally:
        gate.git(repo, "worktree", "remove", "--force", wt)
        shutil.rmtree(tmp, ignore_errors=True)
    if not rows:
        print(json.dumps({"commits": 0}))
        return 0

    def avg(k):
        return round(sum(r[k] for r in rows) / len(rows), 3)

    print(json.dumps({
        "commits": len(rows),
        "mean_recall": avg("recall"),
        "any_hit": round(sum(1 for r in rows if r["recall"] > 0) / len(rows), 2),
        "mean_picked_files": avg("picked"),
        "mean_selected_share": avg("share"),
        "rows": rows,
    }, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
