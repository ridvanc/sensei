#!/usr/bin/env python3
"""Run sensei's eval suite with `claude plugin eval` and record the result in evals/RESULTS.md.

    python3 scripts/eval.py                   # whole suite, one run per case
    python3 scripts/eval.py --tag speed       # only the speed cases
    python3 scripts/eval.py --runs 3 --model claude-sonnet-5-5

Any other option is passed to `claude plugin eval`. A development tool: sensei's skills never call it,
so it adds nothing to the time of a /sensei:do or /sensei:ship.

RESULTS.md keeps the latest run per case and one history line per run, so a change that makes sensei
slower (more turns, more seconds) or worse (lower score) shows up next to the commit that caused it.
Edit and Write are granted (the speed cases change files); Bash is not, so no sandbox is needed.
"""

import datetime
import json
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESULTS = os.path.join(ROOT, "evals", "RESULTS.md")
HISTORY = "## History"


def version():
    with open(os.path.join(ROOT, ".claude-plugin", "plugin.json"), encoding="utf-8") as f:
        return json.load(f).get("version", "?")


def commit():
    p = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT,
                       stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    return p.stdout.decode().strip() or "?"


def option(args, name, default):
    return args[args.index(name) + 1] if name in args and args.index(name) + 1 < len(args) else default


def mean(values):
    values = [v for v in values if isinstance(v, (int, float))]
    return sum(values) / len(values) if values else 0


def old_history():
    try:
        with open(RESULTS, encoding="utf-8") as f:
            text = f.read()
    except OSError:
        return []
    if HISTORY not in text:
        return []
    return [line for line in text.split(HISTORY, 1)[1].splitlines() if line.startswith("| 2")]


def main(args):
    out = os.path.join(tempfile.mkdtemp(prefix="sensei-eval-"), "result.json")
    cmd = ["claude", "plugin", "eval", ROOT, "--scaffold", "--trust-plugin", "--no-publish",
           "--allow-tools", "Write", "Edit", "--json", out]
    if "--runs" not in args:
        cmd += ["--runs", "1"]
    if "--ablation" not in args:
        cmd += ["--ablation", "none"]  # the no-plugin arm doubles the cost; ask for it when you need Δ
    if "--judge-model" not in args:
        cmd += ["--judge-model", "sonnet"]  # haiku, the default, failed replies that plainly passed
    if "--threshold" not in args:
        cmd += ["--threshold", "0"]  # the score goes to RESULTS.md; this script decides nothing
    code = subprocess.run(cmd + args).returncode
    try:
        with open(out, encoding="utf-8") as f:
            res = json.load(f)
    except (OSError, ValueError):
        print("no result written (exit %d): RESULTS.md not changed" % code, file=sys.stderr)
        return code or 1
    if res.get("partial"):
        print("partial run (%s): RESULTS.md not changed" % res.get("partialReason"), file=sys.stderr)
        return 2

    if "hit your" in json.dumps([r.get("error") for c in res.get("cases", [])
                                 for r in (c.get("arms") or {}).get("with") or []]):
        print("usage limit reached during the run: RESULTS.md not changed", file=sys.stderr)
        return 2

    rows, all_runs = [], []
    for case in res.get("cases", []):
        runs = (case.get("arms") or {}).get("with") or []
        all_runs += runs
        failed = sorted({g.get("name", "?") for r in runs for g in r.get("graders") or []
                         if g.get("scored", True) and not g.get("passed")})
        errors = sorted({r["error"][:60] for r in runs if r.get("error")})
        rows.append("| %s | %.2f | %.1f / %d | %.0f s | $%.2f | %s |" % (
            case.get("name"), (case.get("aggregates") or {}).get("score", 0),
            mean([r.get("turns") for r in runs]), case.get("maxTurns", 0),
            mean([r.get("durationSeconds") for r in runs]),
            sum(r.get("costUsd") or 0 for r in runs),
            (", ".join(failed + errors) or "–").replace("|", "/")))

    agg = res.get("aggregates") or {}
    # with threshold 0 the command itself counts every case as passed
    passed = sum((c.get("aggregates") or {}).get("score", 0) >= 1 for c in res.get("cases", []))
    tags = option(args, "--tag", "all")
    model = option(args, "--model", "default")
    stamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    line = "| %s | %s | %s | %s | %s | %s | %s/%s | %.2f | %.1f | %.0f s | $%.2f |" % (
        stamp, version(), commit(), res.get("claudeVersion", "?"), model, tags,
        passed, agg.get("casesTotal", 0), agg.get("overallScore", 0),
        mean([r.get("turns") for r in all_runs]), mean([r.get("durationSeconds") for r in all_runs]),
        res.get("costUsd") or 0)

    text = "\n".join([
        "# Eval results",
        "",
        "Written by `python3 scripts/eval.py`. Turns and seconds are the mean per run; a case at its turn",
        "cap or a rising seconds column means sensei got slower.",
        "",
        "## Latest (%s, %s, tags: %s, model: %s)" % (stamp, version(), tags, model),
        "",
        "| Case | Score | Turns / cap | Time | Cost | Failed |",
        "|---|---|---|---|---|---|",
        *rows,
        "",
        HISTORY,
        "",
        "| Date | sensei | Commit | Claude Code | Model | Tags | Passed | Score | Turns | Time | Cost |",
        "|---|---|---|---|---|---|---|---|---|---|---|",
        *old_history(),
        line,
        "",
    ])
    with open(RESULTS, "w", encoding="utf-8") as f:
        f.write(text)
    print("\n".join(rows) + "\nwrote " + os.path.relpath(RESULTS, os.getcwd()))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
