#!/usr/bin/env python3
"""sensei gates.

One script, many entry points:

  Claude Code hooks (JSON on stdin):
    session-start   SessionStart: profile summary, quality bar, active task card
    check-edit      PostToolUse Edit|Write|MultiEdit|NotebookEdit: fast per-file check
    stop            Stop: run the fast tests if files changed since the last green run
    subagent-stop   SubagentStop: the same for a subagent, often in its own worktree
    pre-bash        PreToolUse Bash: commit gate when the command is `git commit`
    post-bash       PostToolUse Bash: files the command changed count as this session's edits
    prompt          UserPromptSubmit: a request with more than one step starts with a plan
    pre-edit        PreToolUse Edit|Write|MultiEdit|NotebookEdit: keep out of another session's files
    session-end     SessionEnd: the session's files are free again

  git hooks (installed by /sensei:setup):
    git-pre-commit
    git-prepare-msg <msg-file> [source]

  Helpers used by the skills:
    detect              guess build/test/lint commands for config.json
    install-git-hooks   install the git hooks (--append to add to existing ones, --remove to take them out)
    mark-review         record that the staged diff was reviewed
    expect-red          the reproduction test is red on purpose (fix flow), for this tree only
    fp [reason]         mark the latest gate block as a false positive
    test-validity       new tests must fail on the base commit and pass now (--base <ref>)
    metrics [--days N]  work, verified rate, escaped bugs (gated/ungated), tokens per work
    report [--days N]   dogfood report: commits by trailer, blocks, skips, false positives
    status              gate state and 30-day trailer counts
    dashboard           status, report and metrics with coach mode, journal and git status, in one call
    focus               Claude Code's focus view, no code in the transcript (--install / --remove)
    retro               facts for the retro at the end of /sensei:ship (--ref <commit>); --log appends to the journal once
    map                 draft project map (--write: .sensei/project.md if missing; --check: stale?)
    context "<task>"    which files to read for a task: matches, direct deps, tests, pattern refs
    taste               the quality bar: principles, UX patterns, examples (with Extends)
    patterns [--staged | <files>]  changed files that miss a UX pattern's Check
    learn-from <author> [--since 6.months]  a developer's most touched files by kind
    run [test|<key>]    run a configured command; a green test is recorded for the commit gate
    rule "<rule>"       add a team rule to .sensei/team.md (--by <name>, --file <team.md>)
    origin <file>:<line>[-<line>]  the commits that wrote these lines, and whether a gate saw them
    defect "<symptom>" (--at <file>:<line> | --introduced <sha>)  record an escaped bug in defects.md
    mine                this session's uncommitted files, other sessions' files, and files no edit explains
    claim <file>... | --all  take files over from another session (only on the user's word)
    statusline          Claude Code status line (stdin: its JSON); --install [--combine] / --remove in ~/.claude/settings.json

Gates are off unless the repo has .sensei/config.json. Green is silent.
Python 3.8+, standard library only.
"""

import contextlib
import datetime
import difflib
import fnmatch
import hashlib
import inspect
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time

SKIP_ENV = "SENSEI_SKIP"
TRAILER = "Sensei-Verified"
MAX_LINES = 20
MAX_BLOCKS = 2
CONTEXT_CHARS = 1600
TAG = "# sensei-gate"
LOCK_WAIT = 15          # seconds a hook waits for the state lock before going on without it
EDIT_BUDGET = 80        # seconds all checks of one edit may take: the PostToolUse hook stops at 90
HOOK_LIMITS = {"test_fast": 900, "test_files": 900, "check": 90}  # seconds, from hooks.json
EVENTS_MAX_BYTES = 1000000
REVIEW_KEEP_DAYS = 30
SLOW_TEST = 150         # seconds: a fast test slower than this gets a test_files hint

DEFAULT_IGNORE = [
    "*.md", "*.mdx", "*.txt", "*.rst", "docs/**", "LICENSE*", ".sensei/**",
    "*.png", "*.jpg", "*.jpeg", "*.gif", "*.svg", "*.ico", "*.webp",
]

ENV_BROKEN = re.compile(
    r"ECONNREFUSED|Connection refused|could not connect to server|"
    r"No connection could be made|Cannot connect to the Docker daemon|"
    r"getaddrinfo ENOTFOUND|Name or service not known|"
    r"A network-related or instance-specific error|"
    r"database \"[^\"]+\" does not exist|command not found|"
    r"error MSB302[17]\b|being used by another process|The file is locked by|EBUSY: resource busy",
    re.I,
)


# ---------------------------------------------------------------- basics

def git(root, *args, env=None, check=False):
    # Optional locks off: a gate must never take index.lock away from the user's own git.
    env = {**(env or os.environ), "GIT_OPTIONAL_LOCKS": "0"}
    p = subprocess.run(
        ["git", *args], cwd=root, env=env,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    )
    out = p.stdout.decode("utf-8", "replace")
    if check and p.returncode != 0:
        raise RuntimeError(p.stderr.decode("utf-8", "replace").strip())
    return out if p.returncode == 0 else ""


_ROOTS = {}


def find_root(cwd):
    if any(os.environ.get(k) for k in ("GIT_DIR", "GIT_WORK_TREE", "GIT_CEILING_DIRECTORIES")):
        return None
    start = os.path.abspath(cwd)
    real = os.path.realpath(start)
    if os.name == "nt" and os.path.normcase(real) != os.path.normcase(start):
        return None
    d = real
    while True:
        if os.path.basename(d) == ".git":
            return None
        dot = os.path.join(d, ".git")
        if os.path.isdir(dot):
            if os.path.isfile(os.path.join(dot, "HEAD")):
                return d.replace("\\", "/") if os.name == "nt" else d
            return None
        if os.path.isfile(dot):
            try:
                with open(dot, encoding="utf-8") as f:
                    ok = f.read(8) == "gitdir: "
            except OSError:
                ok = False
            return (d.replace("\\", "/") if os.name == "nt" else d) if ok else None
        parent = os.path.dirname(d)
        if parent == d:
            return ""
        d = parent


def repo_root(cwd):
    cwd = cwd or "."
    key = os.path.abspath(cwd)
    if key in _ROOTS:
        return _ROOTS[key]
    top = find_root(cwd)
    if top is None:
        top = git(cwd, "rev-parse", "--show-toplevel").strip()
    top = top or None
    _ROOTS[key] = top
    return top


def config_root(root):
    if os.path.isfile(os.path.join(root, ".sensei", "config.json")):
        return root
    main = main_root(root)
    if main and os.path.normcase(main) != os.path.normcase(root) \
            and os.path.isfile(os.path.join(main, ".sensei", "config.json")):
        return main
    return root


def in_linked_worktree(root):
    main = main_root(root)
    return bool(main) and os.path.normcase(os.path.realpath(main)) != os.path.normcase(os.path.realpath(root))


CONFIG_KEYS = ("commands", "checks", "shared_paths", "review_threshold_lines", "ignore", "allow_debug",
               "token_paths", "timeouts", "gates", "retro", "publish", "consistency", "$schema")
GATE_NAMES = ("edit", "stop", "agent", "commit", "sessions", "plan", "repeat", "verifier")
CHOICES = {"retro": ("on", "off"), "consistency": ("off", "warn", "block")}


def config_path(root):
    return os.path.join(config_root(root), ".sensei", "config.json")


def read_config(root):
    """(config, problems). config is None when there is no usable file, and the gates are off.
    Problems say what was wrong; the parts that were right keep working."""
    path = config_path(root)
    if not os.path.isfile(path):
        return None, []
    try:
        with open(path, encoding="utf-8-sig") as f:  # -sig: a BOM from a Windows editor is fine
            raw = json.load(f)
    except ValueError as e:
        return None, ["not valid JSON (%s): gates are OFF until it parses" % e]
    except OSError as e:
        return None, ["unreadable (%s): gates are OFF" % e]
    if not isinstance(raw, dict):
        return None, ["not a JSON object: gates are OFF"]
    return clean_config(raw)


def _number(v):
    if isinstance(v, bool):
        return None
    try:
        n = float(v)
    except (TypeError, ValueError):
        return None
    return n if n >= 0 else None


def clean_config(raw):
    """Drop what a gate cannot use, and say so, instead of crashing or silently ignoring it."""
    cfg, problems = {}, []
    for key, value in raw.items():
        if key in CONFIG_KEYS:
            cfg[key] = value
            continue
        near = difflib.get_close_matches(key, CONFIG_KEYS, n=1)
        problems.append("unknown key `%s`%s: ignored" % (key, " (did you mean `%s`?)" % near[0] if near else ""))

    if "commands" in cfg:
        cmds, good = cfg["commands"], {}
        if not isinstance(cmds, dict):
            problems.append("`commands` must be an object: ignored")
            cmds = {}
        for name, spec in cmds.items():
            run_, cwd = (spec.get("run"), spec.get("cwd", "")) if isinstance(spec, dict) else (spec, "")
            if isinstance(run_, str) and run_.strip() and isinstance(cwd, str):
                good[name] = spec
            else:
                problems.append("`commands.%s` must be a command string or {\"run\": ..., \"cwd\": ...}: ignored"
                                % name)
        cfg["commands"] = good

    if "checks" in cfg:
        checks, good = cfg["checks"], []
        if not isinstance(checks, list):
            problems.append("`checks` must be a list: ignored")
            checks = []
        for i, chk in enumerate(checks):
            glob = chk.get("glob") if isinstance(chk, dict) else None
            ok = (isinstance(chk, dict) and isinstance(chk.get("run"), str) and chk["run"].strip()
                  and isinstance(chk.get("cwd", ""), str)
                  and (isinstance(glob, str) and glob.strip()
                       or isinstance(glob, list) and glob and all(isinstance(g, str) for g in glob)))
            if ok:
                good.append(chk)
            else:
                problems.append("`checks[%d]` needs a \"glob\" and a \"run\" string: ignored" % i)
        cfg["checks"] = good

    for key in ("shared_paths", "ignore", "allow_debug", "token_paths"):
        if key not in cfg:
            continue
        v = cfg[key]
        if isinstance(v, str):
            cfg[key] = [v]
        elif not isinstance(v, list) or not all(isinstance(x, str) for x in v):
            problems.append("`%s` must be a list of globs: ignored" % key)
            del cfg[key]

    if "review_threshold_lines" in cfg:
        n = _number(cfg["review_threshold_lines"])
        if n is None:
            problems.append("`review_threshold_lines` must be a whole number: using 150")
            del cfg["review_threshold_lines"]
        else:
            cfg["review_threshold_lines"] = int(n)

    if "timeouts" in cfg:
        touts, good = cfg["timeouts"], {}
        if not isinstance(touts, dict):
            problems.append("`timeouts` must be an object of seconds: ignored")
            touts = {}
        for name, v in touts.items():
            n = _number(v)
            if not n:
                problems.append("`timeouts.%s` must be a number of seconds: ignored" % name)
                continue
            good[name] = int(n)
            limit = HOOK_LIMITS.get(name)
            if limit and n > limit - 60:
                problems.append("`timeouts.%s` is %ds but its hook stops at %ds: keep it under %ds%s"
                                % (name, n, limit, limit - 60,
                                   ", or set `commands.test_files`" if name == "test_fast" else ""))
        cfg["timeouts"] = good

    if "gates" in cfg:
        gates, good = cfg["gates"], {}
        if not isinstance(gates, dict):
            problems.append("`gates` must be an object like {\"stop\": true}: ignored")
            gates = {}
        for name, v in gates.items():
            if name not in GATE_NAMES:
                problems.append("unknown gate `gates.%s` (gates: %s): ignored" % (name, ", ".join(GATE_NAMES)))
            elif not isinstance(v, bool):
                problems.append("`gates.%s` must be true or false: ignored" % name)
            else:
                good[name] = v
        cfg["gates"] = good

    for key, allowed in CHOICES.items():
        if key in cfg and str(cfg[key]).lower() not in allowed:
            problems.append("`%s` must be one of %s: ignored" % (key, ", ".join(allowed)))
            del cfg[key]
    if "publish" in cfg and not isinstance(cfg["publish"], str):
        problems.append("`publish` must be a string: ignored")
        del cfg["publish"]
    return cfg, problems


def load_config(root):
    return read_config(root)[0]


def state_dir(root):
    d = os.path.join(root, ".sensei", "state")
    os.makedirs(d, exist_ok=True)
    return d


def load_state(root):
    try:
        with open(os.path.join(state_dir(root), "gate.json"), encoding="utf-8") as f:
            st = json.load(f)
    except (OSError, ValueError):
        return {}
    return st if isinstance(st, dict) else {}


def save_state(root, st):
    path = os.path.join(state_dir(root), "gate.json")
    tmp = "%s.%d.tmp" % (path, os.getpid())  # one temp file per process: hooks run in parallel
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(st, f, indent=1)
        for attempt in range(6):
            try:
                os.replace(tmp, path)
                return
            except PermissionError:  # Windows: another hook has the file open for a moment
                if attempt == 5:
                    raise
                time.sleep(0.05 * (attempt + 1))
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def _try_lock(f):
    try:
        if os.name == "nt":
            import msvcrt
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        return True
    except OSError:
        return False


def _unlock(f):
    try:
        if os.name == "nt":
            import msvcrt
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl
            fcntl.flock(f.fileno(), fcntl.LOCK_UN)
    except OSError:
        pass


@contextlib.contextmanager
def state_lock(root):
    """One writer at a time: Claude Code runs a hook per tool call, often several at once.
    Never held while a command runs. After LOCK_WAIT seconds a hook goes on without it."""
    try:
        f = open(os.path.join(state_dir(root), "gate.lock"), "a+")
    except OSError:
        yield
        return
    with f:
        deadline = time.time() + LOCK_WAIT
        locked = _try_lock(f)
        while not locked and time.time() < deadline:
            time.sleep(0.02)
            locked = _try_lock(f)
        try:
            yield
        finally:
            if locked:
                _unlock(f)


@contextlib.contextmanager
def updating_state(root):
    """Read, change and write gate.json as one step. Nothing is written if the body raises."""
    with state_lock(root):
        st = load_state(root)
        yield st
        save_state(root, st)


def green_trees(rec):
    rec = rec or {}
    return [t for t in [rec.get("tree")] + list(rec.get("trees") or []) if t]


def is_green(st, tree):
    """Was this exact tree green, for the fast test or (with test_files) the new tests?"""
    return bool(tree) and tree in green_trees(st.get("green"))


def main_root(root):
    """The main worktree: the event log is shared by all worktrees of a repo."""
    common = git(root, "rev-parse", "--path-format=absolute", "--git-common-dir").strip()
    if common and os.path.basename(common) == ".git":
        return os.path.dirname(common)
    return root


def log_event(root, event, detail="", kinds=None):
    """Append to .sensei/state/events.jsonl in the main worktree. Never raises."""
    try:
        d = state_dir(main_root(root))
        rec = {"ts": int(time.time()), "event": event, "branch": git(root, "rev-parse", "--abbrev-ref", "HEAD").strip()}
        if kinds:
            rec["kinds"] = kinds
        if detail:
            rec["detail"] = clip(detail, 300)
        path = os.path.join(d, "events.jsonl")
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        if os.path.getsize(path) > EVENTS_MAX_BYTES:
            rotate_events(path)
    except Exception:  # the log must never break a gate
        pass


def rotate_events(path):
    """Keep the newer half of a grown event log; reports look back days, not years."""
    with open(path, encoding="utf-8") as f:
        lines = f.readlines()
    tmp = "%s.%d.tmp" % (path, os.getpid())
    with open(tmp, "w", encoding="utf-8") as f:
        f.writelines(lines[len(lines) // 2:])
    os.replace(tmp, path)


def bump(st, event, root=None, detail="", kinds=None):
    """Count gate events for the current task (the retro reads them) and log them."""
    ev = st.setdefault("events", {})
    ev[event] = ev.get(event, 0) + 1
    if root:
        log_event(root, event, detail, kinds)


def read_stdin_json():
    try:
        data = sys.stdin.read()
        return json.loads(data) if data.strip() else {}
    except ValueError:
        return {}


def skipping():
    return os.environ.get(SKIP_ENV, "") not in ("", "0")


def tail(text, n=MAX_LINES):
    lines = [l.rstrip() for l in text.strip().splitlines() if l.strip()]
    if len(lines) > n:
        lines = ["..."] + lines[-n:]
    return "\n".join(lines)


def short(text, limit):
    """One line for a person: cut at a word, marked with an ellipsis."""
    text = " ".join(str(text).split())
    if len(text) <= limit:
        return text
    cut = text[:limit - 1]
    sp = cut.rfind(" ")
    return (cut[:sp] if sp > limit // 2 else cut).rstrip(" ,.;:-") + "…"


def clip(text, limit):
    """Cut at a line boundary, never inside a character."""
    if len(text) <= limit:
        return text
    cut = text[:limit]
    nl = cut.rfind("\n")
    return cut[:nl] if nl > 0 else cut


def matches(rel, patterns):
    rel = rel.replace(os.sep, "/")
    base = rel.rsplit("/", 1)[-1]
    for p in patterns or []:
        p = p.strip()
        if not p:
            continue
        if fnmatch.fnmatch(rel, p) or ("/" not in p and fnmatch.fnmatch(base, p)):
            return True
        if p.endswith("/**") and (rel + "/").startswith(p[:-2]):
            return True
    return False


def command_spec(spec):
    """A command is a string or {"run": "...", "cwd": "sub/dir"}."""
    if isinstance(spec, dict):
        return spec.get("run") or "", spec.get("cwd") or ""
    return (spec or ""), ""


def quote_arg(s):
    """Quote a path for the shell the command runs in: cmd.exe on Windows, sh elsewhere."""
    if os.name == "nt":
        return subprocess.list2cmdline([s])
    return shlex.quote(s)


def run(root, spec, timeout, file=None):
    """Run a configured command. Returns (status, output) with status green|red|env."""
    cmd, sub = command_spec(spec)
    if file is not None:
        # {file} is relative to where the command runs.
        rel = os.path.relpath(os.path.join(root, file), os.path.join(root, sub)) if sub else file
        cmd = cmd.replace("{file}", quote_arg(rel.replace(os.sep, "/")))
    if not os.path.isdir(os.path.join(root, sub)):
        return "env", "the command's cwd `%s` does not exist (.sensei/config.json)" % sub
    try:
        p = subprocess.run(
            cmd, shell=True, cwd=os.path.join(root, sub),
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            timeout=timeout, env={**os.environ, "CI": os.environ.get("CI", "1")},
        )
    except subprocess.TimeoutExpired:
        return "env", "timed out after %ds: %s" % (timeout, cmd)
    out = p.stdout.decode("utf-8", "replace")
    if p.returncode == 0:
        return "green", out
    if p.returncode in (126, 127) or ENV_BROKEN.search(out):
        return "env", out
    if not out.strip():
        out = "`%s` exited with code %d and printed nothing" % (cmd, p.returncode)
    return "red", out


# What sensei itself writes while it works must not change the tree it judges.
OWN_PATHS = [":(exclude).sensei/state", ":(exclude).sensei/now", ":(exclude).sensei/look"]


def fingerprint(root):
    """Tree hash of the working tree, untracked files included, index untouched."""
    gitdir = git(root, "rev-parse", "--absolute-git-dir").strip()
    if not gitdir:
        return ""
    fd, tmp = tempfile.mkstemp(prefix="sensei-index-")
    os.close(fd)
    try:
        idx = os.environ.get("GIT_INDEX_FILE") or os.path.join(gitdir, "index")
        idx = idx if os.path.isabs(idx) else os.path.join(root, idx)
        if os.path.exists(idx):
            shutil.copy2(idx, tmp)  # keep mtime: git's racy-clean check depends on it
        else:
            os.remove(tmp)
        env = {**os.environ, "GIT_INDEX_FILE": tmp}
        git(root, "add", "-A", "--", ".", *OWN_PATHS, env=env)
        return git(root, "write-tree", env=env).strip()
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def run_leftovers(root, before, after):
    """(paths a command changed between two fingerprints, harmless). Harmless when all of them
    are files git does not track and that are not code: the logs and reports a test run leaves."""
    if not before or not after or before == after:
        return [], True
    changed = [p for p in git(root, "diff-tree", "-r", "-z", "--name-only", "--no-renames",
                              before, after).split("\0") if p]
    listed = git(root, "ls-files", "-z", *(["--"] + changed if len(changed) <= 100 else []))
    tracked = set(p for p in listed.split("\0") if p)
    harmless = all(p not in tracked and os.path.splitext(p)[1].lower() not in CODE_EXT for p in changed)
    return changed, harmless


def after_run(root, tree):
    """The trees to count as green after a green command: the tree it ran on, plus the one
    with its leftovers when the run only left logs and reports behind. `stable` is False when
    tracked files or code changed while it ran (another edit, or a test that writes code)."""
    after = fingerprint(root)
    changed, harmless = run_leftovers(root, tree, after)
    return {"trees": [tree] + ([after] if changed and harmless else []), "stable": harmless,
            "leftovers": changed if harmless else [], "changed": [] if harmless else changed}


def fast_test(cfg):
    cmds = cfg.get("commands") or {}
    for key in ("test_fast", "test", "build"):
        if cmds.get(key):
            return key, cmds[key]
    return None, None


def timeout_for(cfg, key, default):
    return int((cfg.get("timeouts") or {}).get(key, default))


def new_tests(root, touched):
    out = []
    for rel in touched or []:
        if TEST_PATH.search(rel) and os.path.isfile(os.path.join(root, rel)):
            out.append(rel)
    return out


def test_files_command(spec, root, files):
    cmd, sub = command_spec(spec)
    base = os.path.join(root, sub) if sub else root
    rels = [os.path.relpath(os.path.join(root, f), base).replace(os.sep, "/") for f in files]
    names = sorted({os.path.splitext(os.path.basename(f))[0].split(".")[0] for f in files})
    dirs = sorted({"./" + (os.path.dirname(r) or ".") for r in rels})
    cmd = cmd.replace("{files}", " ".join(quote_arg(r) for r in rels)).replace("{names}", "|".join(names))
    cmd = cmd.replace("{dirs}", " ".join(quote_arg(d) for d in dirs))
    return {"run": cmd, "cwd": sub} if sub else cmd


def timed_run(root, spec, timeout, label="tests"):
    t0 = time.time()
    mark_running(root, label, t0)
    try:
        status, out = run(root, spec, timeout)
    finally:
        mark_running(root, None)
    return status, out, time.time() - t0


def mark_running(root, label, since=0):
    """What a gate is running right now, for the status line. One entry per process."""
    try:
        with updating_state(root) as st:
            running = st.get("running") if isinstance(st.get("running"), dict) else {}
            running = {k: v for k, v in running.items() if pid_alive(k)}
            if label:
                running[str(os.getpid())] = {"what": label, "since": int(since)}
            else:
                running.pop(str(os.getpid()), None)
            if running:
                st["running"] = running
            else:
                st.pop("running", None)
    except Exception:  # the status line must never break a gate
        pass


def note_run(st, root, key, tree, status, secs, out=""):
    """Bookkeeping for one test run: time the gates spent in this work, recent durations of
    green runs, and the red tree. A red tree that later goes green without a change is a
    flaky test, not a fix: it is counted, so a gate that blocks on noise shows up."""
    st["gate_seconds"] = round(st.get("gate_seconds", 0) + secs, 1)
    red = st.get("last_red") or {}
    if status == "green":
        times = st.setdefault("timings", {})
        times[key] = (times.get(key) or [])[-4:] + [round(secs, 1)]
        if red.get("tree") == tree and red.get("key") == key:
            bump(st, "flaky", root, red.get("detail", ""))
        st.pop("last_red", None)
    elif status == "red":
        st["last_red"] = {"tree": tree, "key": key, "detail": tail(out, 2)}


def record_green(root, key, tree, secs, scope, rec):
    """A green run for `tree`, written under the state lock. `scope` is `green` (the fast test,
    or the full test) or `tests_green` (the new tests only)."""
    post = after_run(root, tree)
    diff = staged_diff(root, True) if scope == "green" else ""
    with updating_state(root) as st:
        note_run(st, root, key, tree, "green", secs)
        rec = dict(rec, tree=tree, trees=post["trees"], ts=int(time.time()))
        if post["leftovers"]:
            rec["leftovers"] = post["leftovers"][:10]
        if post["changed"]:
            rec["changed_by_run"] = post["changed"][:10]
        st[scope] = rec
        sessions = [r for r in (st.get("sessions") or {}).values() if isinstance(r, dict)]
        if scope == "green":
            remember_files(st, "green_files", diff, ",".join(rec.get("what") or []))
            if post["stable"]:
                # The tree holds every session's changes: all of them are verified now.
                # Else a file changed while the tests ran, and the next Stop runs again.
                st["touched"] = []
                for bucket in sessions:
                    bucket.pop("touched", None)
            st.pop("unverified", None)
        for bucket in [st] + sessions:
            bucket.pop("accepted_red", None)
            bucket.pop("expected_red", None)


def record_not_green(root, key, tree, status, secs, out):
    with updating_state(root) as st:
        note_run(st, root, key, tree, status, secs, out)
        if status == "env":
            st["unverified"] = {"tree": tree, "ts": int(time.time()), "reason": tail(out, 3)}


def verify_new_tests(root, cfg, spec, files, info=None):
    """With commands.test_files: run only the test files written or changed in this work."""
    if not files:
        return "none", ""
    tree = fingerprint(root)
    st = load_state(root)
    if is_green(st, tree) or (tree and tree in green_trees(st.get("tests_green"))):
        return "green", ""
    status, out, secs = timed_run(root, test_files_command(spec, root, files), timeout_for(cfg, "test_fast", 600),
                                  "test_files")
    if info is not None:
        info.update(ran=True, secs=secs)
    if status == "green":
        record_green(root, "test_files", tree, secs, "tests_green", {"files": files})
    else:
        record_not_green(root, "test_files", tree, status, secs, out)
    return status, tail(out)


def verify(root, cfg, info=None):
    """Run the fast test unless the current tree is already green.
    Returns (status, detail); status green|red|env|none. `info` learns whether it ran, and how long."""
    key, spec = fast_test(cfg)
    if not spec:
        return "none", ""
    tree = fingerprint(root)
    if is_green(load_state(root), tree):
        return "green", ""
    status, out, secs = timed_run(root, spec, timeout_for(cfg, "test_fast", 600), key)
    if info is not None:
        info.update(ran=True, secs=secs)
    if status == "green":
        what = ["build", "test"] if key != "build" else ["build"]
        record_green(root, key, tree, secs, "green", {"what": what, "by": [key]})
    else:
        record_not_green(root, key, tree, status, secs, out)
    return status, tail(out)


# ---------------------------------------------------------------- parallel sessions
#
# Several Claude sessions can work in one checkout. Each edit is recorded with the session that
# made it, so that no session edits, is blocked by, or commits another session's uncommitted work
# by accident. A person at their own terminal has no session id: nothing changes for them.

SESSION_IDLE_HOURS = 12  # no hook event for this long: the session no longer holds its files
SESSION_KEEP = 20        # session records kept per checkout
SESSION_FILES_MAX = 1000


def current_session(inp=None):
    """The Claude session behind this call: a hook's session_id (pass the hook input), or
    CLAUDE_CODE_SESSION_ID in a command Claude runs, git hooks included. Empty for a person's
    own terminal, and for a client that sends no session id."""
    sid = inp.get("session_id") if isinstance(inp, dict) else os.environ.get("CLAUDE_CODE_SESSION_ID")
    return re.sub(r"[^\w.-]", "", str(sid or ""))[:64]


def pid_alive(pid):
    try:
        pid = int(pid)
    except (TypeError, ValueError):
        return True
    if pid <= 0:
        return True
    if os.name == "nt":
        try:
            import ctypes
            k = ctypes.windll.kernel32
            h = k.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
            if not h:
                return k.GetLastError() == 5  # access denied: the process exists
            code = ctypes.c_ulong()
            ok = k.GetExitCodeProcess(h, ctypes.byref(code))
            k.CloseHandle(h)
            return not ok or code.value == 259  # STILL_ACTIVE
        except Exception:
            return True
    try:
        os.kill(pid, 0)  # signal 0 only asks if it exists (never on Windows: there 0 is Ctrl+C)
    except ProcessLookupError:
        return False
    except OSError:
        return True
    return True


def session_alive(rec, now=None):
    if not isinstance(rec, dict) or rec.get("ended"):
        return False
    if rec.get("pid") and not pid_alive(rec["pid"]):
        return False
    return (now or time.time()) - rec.get("seen", 0) < SESSION_IDLE_HOURS * 3600


def session_rec(st, sid, inp=None):
    """This session's record, created on first use; every call counts as a sign of life."""
    sessions = st.get("sessions")
    if not isinstance(sessions, dict):
        sessions = st["sessions"] = {}
    rec = sessions.get(sid)
    if not isinstance(rec, dict):
        rec = sessions[sid] = {}
    rec["seen"] = int(time.time())
    rec.pop("ended", None)
    pid = os.environ.get("CLAUDE_PID", "")
    if pid.isdigit() and pid_alive(pid):
        rec["pid"] = int(pid)
    if (inp or {}).get("transcript_path"):
        rec["transcript"] = inp["transcript_path"]
    if len(sessions) > SESSION_KEEP:
        for old in sorted(sessions, key=lambda k: (sessions[k] or {}).get("seen", 0)):
            if len(sessions) <= SESSION_KEEP:
                break
            if old != sid:
                del sessions[old]
    return rec


def turn_state(st, sid, inp=None):
    """Where a turn's gate state lives (blocks, accepted and expected red, touched files):
    in the session's own record, or at the top for a caller without a session id."""
    return session_rec(st, sid, inp) if sid else st


def file_owners(st, now=None, me=""):
    """Repo-relative path -> id of the live session that edited it last. `me`, the session
    asking, is live whatever its record says: it is the one calling."""
    now = now or time.time()
    best = {}
    for sid, rec in (st.get("sessions") or {}).items():
        if not isinstance(rec, dict) or (sid != me and not session_alive(rec, now)):
            continue
        for rel, ts in (rec.get("files") or {}).items():
            if rel not in best or ts > best[rel][1]:
                best[rel] = (sid, ts)
    return {rel: v[0] for rel, v in best.items()}


def dirty_paths(root, paths=None):
    """Paths with uncommitted changes (modified, staged, deleted, renamed, untracked), from the
    repo root. Ignored files are never dirty."""
    out = git(root, "status", "--porcelain=v1", "-z", "--untracked-files=all", "--", *(paths or []))
    found, parts, i = set(), out.split("\0"), 0
    while i < len(parts):
        entry = parts[i]
        if len(entry) > 3:
            found.add(entry[3:])
            if entry[0] in "RC":  # a rename or copy: the old path follows
                i += 1
                if i < len(parts) and parts[i]:
                    found.add(parts[i])
        i += 1
    return found


def held(rel):
    """Files a session holds even though git does not show them: task cards are ignored by git."""
    return rel.startswith(".sensei/now/")


def others_work(root, st, sid, now=None):
    """Uncommitted files of other live sessions in this checkout: {session id: [paths]}."""
    foreign = {rel: s for rel, s in file_owners(st, now, sid).items() if s != sid}
    if not foreign:
        return {}
    dirty = dirty_paths(root)
    out = {}
    for rel, s in sorted(foreign.items()):
        if rel in dirty or (held(rel) and os.path.isfile(os.path.join(root, rel))):
            out.setdefault(s, []).append(rel)
    return out


def session_label(rec):
    """How a person tells sessions apart: the session's first request, from its transcript."""
    if not isinstance(rec, dict):
        return ""
    if rec.get("label"):
        return rec["label"]
    try:
        with open(rec.get("transcript") or "", encoding="utf-8", errors="replace") as f:
            for n, line in enumerate(f):
                if n > 400:
                    break
                try:
                    d = json.loads(line)
                except ValueError:
                    continue
                if d.get("type") != "user" or d.get("isMeta") or d.get("isSidechain"):
                    continue
                c = (d.get("message") or {}).get("content")
                if isinstance(c, list):
                    c = " ".join(b.get("text", "") for b in c if isinstance(b, dict) and b.get("type") == "text")
                if not isinstance(c, str) or not c.strip():
                    continue
                cmd = re.search(r"<command-name>\s*(.*?)\s*</command-name>", c, re.S)
                if cmd:
                    args = re.search(r"<command-args>\s*(.*?)\s*</command-args>", c, re.S)
                    c = "%s %s" % (cmd.group(1), args.group(1) if args else "")
                elif c.lstrip().startswith(("<", "Caveat:")):
                    continue
                return clip(re.sub(r"\s+", " ", c).strip(), 60)
    except OSError:
        pass
    return ""


def describe_others(st, others, limit=3):
    """'fix the login redirect' (2 files: src/auth.ts, src/login.tsx); ..."""
    parts = []
    for sid, files in list(others.items())[:limit]:
        rec = (st.get("sessions") or {}).get(sid) or {}
        name = session_label(rec) or "session " + sid[:8]
        shown = ", ".join(files[:3]) + (", +%d" % (len(files) - 3) if len(files) > 3 else "")
        parts.append("'%s' (%d file%s: %s)" % (name, len(files), "" if len(files) == 1 else "s", shown))
    return "; ".join(parts)


def task_card(root, st=None, sid=""):
    """This session's task card: the branch's card, unless another live session wrote that one;
    then a card of its own next to it. Returns (path, branch)."""
    path, branch = branch_card(root)
    if not sid:
        return path, branch
    own = path[:-3] + "@" + sid[:8] + ".md"
    if os.path.isfile(own):
        return own, branch
    st = load_state(root) if st is None else st
    owner = file_owners(st, me=sid).get(os.path.relpath(path, root).replace(os.sep, "/"))
    return (own if owner and owner != sid else path), branch


def adopt_cleared(root, st, sid, now=None):
    """/clear starts a new conversation in the same Claude process, and it carries on the same
    work: the files, unverified edits and task card of the conversation it cleared become its
    own. A process runs one conversation at a time, so the same pid names that conversation."""
    now = now or time.time()
    sessions = st.get("sessions") or {}
    me = sessions.get(sid)
    if not isinstance(me, dict) or not me.get("pid"):
        return
    card = branch_card(root)[0]
    for old, rec in list(sessions.items()):
        if old == sid or not isinstance(rec, dict) or rec.get("pid") != me["pid"]:
            continue
        if rec.get("ended") and (rec.get("end_reason") != "clear" or now - rec["ended"] > 600):
            continue
        files = me.setdefault("files", {})
        for rel, ts in (rec.get("files") or {}).items():
            files[rel] = max(ts, files.get(rel, 0))
        touched = list(me.get("touched") or [])
        touched += [t for t in rec.get("touched") or [] if t not in touched]
        if touched:
            me["touched"] = touched
        old_card, new_card = card[:-3] + "@" + old[:8] + ".md", card[:-3] + "@" + sid[:8] + ".md"
        if os.path.isfile(old_card) and not os.path.exists(new_card):
            try:
                os.replace(old_card, new_card)
                rel = os.path.relpath(old_card, root).replace(os.sep, "/")
                if rel in files:
                    files[os.path.relpath(new_card, root).replace(os.sep, "/")] = files.pop(rel)
            except OSError:
                pass
        del sessions[old]


# ---------------------------------------------------------------- session-start

def section(path, name):
    try:
        with open(path, encoding="utf-8") as f:
            lines = f.read().splitlines()
    except OSError:
        return []
    out, on = [], False
    for line in lines:
        if line.startswith("## "):
            on = line.strip() == "## " + name
            continue
        if on and line.strip():
            out.append(line)
    return out


def branch_card(root):
    branch = git(root, "rev-parse", "--abbrev-ref", "HEAD").strip() or "HEAD"
    name = re.sub(r"[^A-Za-z0-9._-]+", "__", branch) + ".md"
    return os.path.join(root, ".sensei", "now", name), branch


def audit_priorities(path):
    """Open priorities from an audit younger than 30 days."""
    try:
        with open(path, encoding="utf-8") as f:
            text = f.read()
    except OSError:
        return []
    m = re.search(r"^- Date:\s*(\d{4}-\d{2}-\d{2})", text, re.M)
    if not m:
        return []
    try:
        age = (datetime.date.today() - datetime.date.fromisoformat(m.group(1))).days
    except ValueError:
        return []
    if age > 30:
        return []
    items = section(path, "Top priorities")
    return [i for i in items if not re.search(r"\[x\]|\(resolved", i, re.I)][:3]


TEAM_FILE = os.path.join(".sensei", "team.md")
TEAM_RULES_MAX = 12
TEAM_TEMPLATE = """# Team rules

How Claude works in this repo, for everyone who uses it. One rule per line, newest last.
Add with `/sensei:do rule: <rule>`, or accept the offer after correcting Claude. Commit this file.

## Extends

## Rules
"""


def section_with_extends(path, name):
    out = []
    base = os.path.dirname(os.path.dirname(path))
    for ref in section(path, "Extends"):
        ref = ref.lstrip("- ").strip().strip("`")
        if not ref:
            continue
        target = ref if os.path.isabs(ref) else os.path.normpath(os.path.join(base, ref))
        if os.path.isdir(target):
            target = os.path.join(target, ".sensei", os.path.basename(path))
        if os.path.normcase(os.path.abspath(target)) != os.path.normcase(os.path.abspath(path)):
            out.extend(section(target, name))
    own = section(path, name)
    return [l for l in out if l not in own] + own


def team_rules(root):
    path = os.path.join(config_root(root), TEAM_FILE)
    return [l for l in section_with_extends(path, "Rules") if l.startswith("- ")]


def unshared_files(root):
    croot = config_root(root)
    names = [n for n in ("config.json", "team.md", "taste.md", "project.md")
             if os.path.isfile(os.path.join(croot, ".sensei", n))]
    if not names:
        return []
    tracked = set(git(croot, "ls-files", "--", *[".sensei/" + n for n in names]).splitlines())
    return [".sensei/" + n for n in names if ".sensei/" + n not in tracked]


def taste_patterns(croot):
    return [l for l in section_with_extends(os.path.join(croot, ".sensei", "taste.md"), "Patterns")
            if l.startswith("- ")]


def cmd_taste(args):
    root = repo_root(".")
    if not root:
        print("not a git repo", file=sys.stderr)
        return 1
    path = os.path.join(config_root(root), ".sensei", "taste.md")
    printed = False
    for name in ("Principles", "Patterns", "Examples"):
        lines = section_with_extends(path, name)
        if lines:
            print("## %s" % name)
            print("\n".join(lines))
            print()
            printed = True
    if not printed:
        print("no .sensei/taste.md: run /sensei:craft learn <a screen you like> to start one")
    return 0


CHECK_RE = re.compile(r"Check:\s*`([^`]+)`\s*~\s*`([^`]+)`")


def pattern_name(line):
    text = line[2:] if line.startswith("- ") else line
    return re.split(r"\s+(When|How|Check|Example):", text)[0].strip().rstrip(".")


def changed_paths(root, staged):
    if staged:
        out = git(root, "diff", "--cached", "--name-only", "--diff-filter=AMR")
    else:
        out = git(root, "diff", "HEAD", "--name-only", "--diff-filter=AMR") + "\n" + \
            git(root, "ls-files", "--others", "--exclude-standard")
    seen = []
    for p in out.splitlines():
        p = p.strip()
        if p and p not in seen:
            seen.append(p)
    return seen


def pattern_gaps(root, files):
    gaps, bad = [], []
    for line in taste_patterns(config_root(root)):
        m = CHECK_RE.search(line)
        if not m:
            continue
        globs = [g.strip() for g in m.group(1).split(",")]
        try:
            rx = re.compile(m.group(2))
        except re.error as e:
            bad.append("%s: bad Check regex (%s)" % (pattern_name(line), e))
            continue
        for rel in files:
            if not matches(rel, globs):
                continue
            try:
                with open(os.path.join(root, rel), encoding="utf-8", errors="replace") as f:
                    body = f.read()
            except OSError:
                continue
            if not rx.search(body):
                gaps.append((rel, pattern_name(line)))
    return gaps, bad


def cmd_patterns(args):
    root = repo_root(".")
    if not root:
        print("not a git repo", file=sys.stderr)
        return 1
    paths = [a for a in args if not a.startswith("--")]
    files = [os.path.relpath(os.path.abspath(p), root).replace(os.sep, "/") for p in paths] \
        if paths else changed_paths(root, "--staged" in args)
    gaps, bad = pattern_gaps(root, files)
    for line in bad:
        print(line)
    for rel, name in gaps:
        print("missing: %s: %s" % (rel, name))
    if not gaps and not bad:
        print("ok")
    return 0


def cmd_learn_from(args):
    root = repo_root(".")
    if not root:
        print("not a git repo", file=sys.stderr)
        return 1
    since = _opt(args, "--since") or "6.months"
    words, i = [], 0
    while i < len(args):
        if args[i] == "--since":
            i += 2
            continue
        words.append(args[i])
        i += 1
    who = " ".join(words).strip()
    if not who:
        print("usage: gate.py learn-from <author name or email> [--since 6.months]", file=sys.stderr)
        return 1
    log = git(root, "log", "--author=" + who, "--regexp-ignore-case", "--since=" + since,
              "--no-merges", "--name-only", "--format=@@%h %ad %s", "--date=short")
    if not log.strip():
        print("no commits by '%s' since %s. Authors in that period:" % (who, since))
        print(git(root, "shortlog", "-sne", "--no-merges", "--since=" + since, "HEAD").rstrip())
        return 0
    live = set(code_files(root))
    counts, last, subjects = {}, {}, []
    sha = ""
    for line in log.splitlines():
        if line.startswith("@@"):
            sha = line[2:]
            subjects.append(sha)
            continue
        p = line.strip()
        if p in live:
            counts[p] = counts.get(p, 0) + 1
            last.setdefault(p, sha.split(" ")[1] if " " in sha else "")
    by_kind = {}
    for p, n in counts.items():
        by_kind.setdefault(kind_of(p) or "other", []).append((n, p))
    print("%d commits by '%s' since %s, %d files still in the tree." % (len(subjects), who, since, len(counts)))
    order = ["component", "hook", "endpoint", "service", "dto", "repository", "entity", "migration", "test", "other"]
    for kind in order + sorted(k for k in by_kind if k not in order):
        files = sorted(by_kind.get(kind, []), key=lambda x: (-x[0], x[1]))[:6]
        if not files:
            continue
        print("\n## %s" % kind)
        for n, p in files:
            print("%3d  %s  (last %s)" % (n, p, last.get(p, "")))
    print("\n## recent commits")
    print("\n".join(subjects[:12]))
    return 0


def cmd_run(args):
    root = repo_root(".")
    cfg = load_config(root) if root else None
    key = args[0] if args else "test"
    spec = ((cfg or {}).get("commands") or {}).get(key)
    if not spec:
        print("no commands.%s in .sensei/config.json" % key, file=sys.stderr)
        return 1
    st = load_state(root)
    tree = fingerprint(root)
    if key in ("test", "test_fast") and is_green(st, tree) and key in ((st.get("green") or {}).get("by") or []):
        print("%s: green already for this tree" % key)
        return 0
    print("$ %s" % command_spec(spec)[0], flush=True)
    status, out, secs = timed_run(root, spec, timeout_for(cfg, key, 1800), key)
    print(tail(out, 40))
    if key in ("test", "test_fast"):
        if status == "green":
            by = ["test", "test_fast"] if key == "test" else ["test_fast"]
            record_green(root, key, tree, secs, "green", {"what": ["build", "test"], "by": by})
        else:
            record_not_green(root, key, tree, status, secs, out)
    print("%s: %s (%ds)" % (key, status, secs))
    return 0 if status == "green" else (3 if status == "env" else 2)


def cmd_rule(args):
    root = repo_root(".")
    if not root:
        print("not a git repo", file=sys.stderr)
        return 1
    words, i = [], 0
    while i < len(args):
        if args[i] in ("--by", "--file"):
            i += 2
            continue
        words.append(args[i])
        i += 1
    text = " ".join(words)
    text = re.sub(r"\s+", " ", text).lstrip("- ").strip()
    if not text:
        print("usage: gate.py rule \"<rule>\" [--by <name>] [--file <team.md>]", file=sys.stderr)
        return 1
    path = _opt(args, "--file") or os.path.join(config_root(root), TEAM_FILE)
    path = path if os.path.isabs(path) else os.path.join(root, path)
    if os.path.isdir(path):
        path = os.path.join(path, TEAM_FILE)
    existing = section_with_extends(path, "Rules") if os.path.isfile(path) else []
    if any(re.sub(r"\s+\(.*?\)$", "", l[2:]).strip().lower() == text.lower() for l in existing):
        print("already a rule: %s" % text)
        return 0
    by = _opt(args, "--by") or git(root, "config", "user.name").strip() or "unknown"
    line = "- %s (%s, %s)" % (text, by, datetime.date.today().isoformat())
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if not os.path.isfile(path):
        with open(path, "w", encoding="utf-8") as f:
            f.write(TEAM_TEMPLATE)
    with open(path, encoding="utf-8") as f:
        body = f.read()
    lines = body.splitlines()
    try:
        start = lines.index("## Rules")
    except ValueError:
        lines += ["", "## Rules"]
        start = len(lines) - 1
    end = start + 1
    while end < len(lines) and not lines[end].startswith("## "):
        end += 1
    while end > start + 1 and not lines[end - 1].strip():
        end -= 1
    lines.insert(end, line)
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines).rstrip("\n") + "\n")
    print(line)
    return 0


def _opt(args, name):
    return args[args.index(name) + 1] if name in args and args.index(name) + 1 < len(args) else None


PLAN_NUDGE = ("[sensei] More than one step? Put the steps in your task list before the first change (the "
              "app's plan list, else TaskCreate or TodoWrite; load a deferred one first), start right away, "
              "and mark each step as it finishes.")


PLAN_TOOLS = ("TaskCreate", "TaskUpdate", "TodoWrite")
PLAN_LATE = ("[sensei] No task list for this request yet. If it has more than one step, put them in your task "
             "list now (TaskCreate, after ToolSearch \"select:TaskCreate,TaskUpdate\" if it is deferred; TodoWrite; "
             "or the app's plan list; with none of these, a short numbered plan in your reply), mark what is done, "
             "then go on: the user follows the work there.")
PLAN_NOW = ("[sensei] This request has more than one step. Before the first change, put them in your task list, "
            "one task per step: TaskCreate (load it first with ToolSearch \"select:TaskCreate,TaskUpdate\" if it is "
            "deferred), TodoWrite, or the app's plan list if you have one; with none of these, a short numbered "
            "plan in your first reply. Then start at once; mark each task in progress as you start it and done "
            "as soon as it is, not all at the end: the user follows the work in the status line.")
STEP_MARK = re.compile(r"(?:^|\s)(?:\d+[.)]|[-*•])\s+\S")


def multi_step(prompt):
    """Does the request read as several steps: long, or with two or more numbered or bulleted items?"""
    return len(prompt) >= 160 or len(STEP_MARK.findall(prompt)) >= 2


def last_request(transcript):
    """(id of the user's latest request, whether a task-list tool was called since), from the end
    of the transcript; None when it cannot tell."""
    try:
        with open(transcript, "rb") as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - 400000))
            lines = f.read().decode("utf-8", "replace").splitlines()
    except (OSError, TypeError, ValueError):
        return None
    used = False
    for line in reversed(lines):
        try:
            o = json.loads(line)
        except ValueError:
            continue
        if not isinstance(o, dict):
            continue
        content = (o.get("message") or {}).get("content")
        if o.get("type") == "assistant" and isinstance(content, list):
            used = used or any(isinstance(b, dict) and b.get("type") == "tool_use" and (
                b.get("name") in PLAN_TOOLS or str(b.get("name") or "").endswith("update_plan")) for b in content)
        elif o.get("type") == "user" and not o.get("isMeta"):
            blocks = content if isinstance(content, list) else [{"type": "text"}] if isinstance(content, str) else []
            kinds = {b.get("type") for b in blocks if isinstance(b, dict)}
            if "text" in kinds and "tool_result" not in kinds:
                key = o.get("uuid") or hashlib.sha1(line.encode("utf-8", "replace")).hexdigest()[:16]
                return key, used
    return None


def plan_note(st, sid, inp, cfg, changed):
    """The plan note once per request: after its first change, or after its first command when the
    request reads as several steps, while the transcript shows no task-list call since the request.
    The transcript is read at most once per request."""
    if not sid or inp.get("agent_id") or (cfg.get("gates") or {}).get("plan") is False:
        return ""
    rec = session_rec(st, sid, inp)
    if rec.get("plan_seen", 0) >= (rec.get("asked") or 1):
        return ""  # decided for this request
    if not changed and not rec.get("multi"):
        return ""
    seen = last_request(inp.get("transcript_path"))
    rec["plan_seen"] = time.time()
    return PLAN_LATE if seen and not seen[1] else ""


def with_context(msg, text):
    """Add `text` to a PostToolUse answer: to a block's reason, else as additional context."""
    if not text:
        return msg
    if msg.get("decision") == "block":
        msg["reason"] = msg.get("reason", "") + "\n\n" + text
        return msg
    out = msg.setdefault("hookSpecificOutput", {"hookEventName": "PostToolUse"})
    out["additionalContext"] = (out.get("additionalContext", "") + "\n\n" + text).strip()
    return msg


def cmd_prompt(inp):
    """UserPromptSubmit: a request with more than one step starts with a visible plan. Said with
    every request, since a note given once at session start fades; live, Sonnet skipped even this,
    so a request that reads as several steps gets it in plain orders, and the request's time is kept
    for the reminder after its first command (plan_note). On in a repo with gates unless gates.plan
    is false, and elsewhere once sensei is set up."""
    if skipping():
        return 0
    prompt = (inp.get("prompt") or "").strip()
    root = repo_root(inp.get("cwd") or os.environ.get("CLAUDE_PROJECT_DIR"))
    cfg = load_config(root) if root and os.path.isfile(config_path(root)) else None
    if cfg:
        if (cfg.get("gates") or {}).get("plan") is False:
            return 0
    else:
        home = os.environ.get("SENSEI_HOME") or os.path.join(os.path.expanduser("~"), ".claude", "sensei")
        if not os.path.isfile(os.path.join(home, "profile.md")):
            return 0
    asked = len(prompt) >= 15 and not prompt.startswith("/")
    multi = asked and multi_step(prompt)
    sid = current_session(inp)
    if cfg and sid:
        with updating_state(root) as st:
            rec = session_rec(st, sid, inp)
            rec["asked"] = time.time()
            rec["multi"] = multi
    if asked:
        note = PLAN_NOW if multi else PLAN_NUDGE
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": note}}))
    return 0


def check_budget_note(cfg):
    cmds = cfg.get("commands") or {}
    tests = "the new tests (`commands.test_files`)" if cmds.get("test_files") else "the fast tests"
    once = [cmds[k] for k in ("build", "lint") if isinstance(cmds.get(k), str)]
    verifier = (" Verifier is off here: ship runs no verifier or test-validity."
                if (cfg.get("gates") or {}).get("verifier") is False else "")
    end = (" Run %s once, when the work is done, not after each edit." % " and ".join("`%s`" % c for c in once)
           if once else "")
    return ("[sensei] Checks cost minutes here: verify what you changed, not everything, and each thing once. "
            "Each edit is already checked on its own; a turn with changes ends with %s, and the commit gate "
            "does not run green tests again. While working, run only the test file next to the code you "
            "changed, and read a result instead of running it again.%s A check already run on an unchanged "
            "tree is refused. Write new tests only for a bug or new logic, never for layout, text or "
            "styling.%s" % (tests, end, verifier))


def cmd_session_start(inp):
    home = os.environ.get("SENSEI_HOME") or os.path.join(os.path.expanduser("~"), ".claude", "sensei")
    root = repo_root(inp.get("cwd") or os.environ.get("CLAUDE_PROJECT_DIR"))
    cfg = load_config(root) if root else None
    out = []

    summary = section(os.path.join(home, "profile.md"), "Summary")[:5]
    if summary:
        out.append("[sensei] Developer (senior peer; never explain basics):")
        out.extend(summary)

    if root:
        note = config_note(root)
        if note:
            out.append(note)
        rules = team_rules(root)
        if rules:
            out.append("[sensei] Team rules (.sensei/team.md): how Claude works here for everyone; "
                       "they win over personal preferences:")
            out.extend(clip(r, 160) for r in rules[-TEAM_RULES_MAX:])
        unshared = unshared_files(root)
        if unshared:
            out.append("[sensei] %s not in git: teammates and fresh clones do not get them. "
                       "Mention once if the user works with others." % ", ".join(unshared))

    banner = ""
    if cfg:
        out.append(
            "[sensei] Gates are on in this repo: edits get a fast check, a turn with changes ends "
            "with the fast tests, commits are scanned. Never weaken a test or add a silencer to pass "
            "one. Only if the user explicitly says to skip, prefix the command with SENSEI_SKIP=1."
        )
        out.append(check_budget_note(cfg))
        croot = config_root(root)
        taste = section_with_extends(os.path.join(croot, ".sensei", "taste.md"), "Principles")
        if taste:
            out.append("Quality bar (.sensei/taste.md), for user-facing work:")
            out.extend(taste[-8:])
        patterns = taste_patterns(croot)
        if patterns:
            out.append("[sensei] %d UX patterns from the team's best screens (.sensei/taste.md). "
                       "Before building or changing a screen, run `gate.py taste` and apply every "
                       "pattern whose 'When' fits." % len(patterns))
        sid = current_session(inp)
        if sid or inp.get("transcript_path") or inp.get("source") in ("startup", "clear", "compact"):
            with updating_state(root) as st:
                if sid:
                    session_rec(st, sid, inp)
                    if inp.get("source") == "clear":
                        adopt_cleared(root, st, sid)
                if inp.get("transcript_path"):
                    st["transcript"] = inp["transcript_path"]
                if inp.get("source") != "resume":
                    st.pop("ctx_seen", None)  # a fresh context has read nothing yet
                if inp.get("source") in ("startup", "clear"):
                    st.pop("warned", None)  # setup warnings come back once per session
                slow = slow_test_note(cfg, st)
            if slow:
                out.append(slow)
        st = load_state(root)
        others = others_work(root, st, sid)
        if others:
            out.append(
                "[sensei] Another Claude session is working in this checkout: %s. sensei keeps its "
                "files out of your edits and commits. If the user's task is separate from that work, "
                "suggest a worktree before editing (EnterWorktree, or `claude -w <name>`): its own "
                "tests and commits." % describe_others(st, others))
        card, branch = task_card(root, st, sid)
        intent = ""
        if os.path.isfile(card):
            with open(card, encoding="utf-8") as f:
                body = [l for l in f.read().splitlines() if l.strip() and not l.startswith("#")]
            out.append("Active task card (%s, branch %s):" % (os.path.relpath(card, root).replace(os.sep, "/"), branch))
            out.extend(body[:6])
            intent = next((l.split(":", 1)[1].strip() for l in body if l.lower().startswith("intent:")), "")
        banner = status_banner(st, sid, intent, len(others))
        chk = map_check(root)
        if chk["map"] != "missing":
            out.append(
                "Project map: .sensei/project.md. Before reading code for a task, run "
                "`python3 \"%s\" context \"<task>\"` and start from the files it lists."
                % os.path.abspath(__file__))
            if chk["map"] == "stale":
                out.append("Map is stale (%s): update it when the current work is done, not now."
                           % ", ".join((chk["missing_refs"] + chk["unmapped_dirs"])[:3]))
        prio = audit_priorities(os.path.join(croot, ".sensei", "audit.md"))
        if prio:
            out.append("Open audit priorities:")
            out.extend(prio)
        hooks_note = repair_git_hooks(root, cfg)
        if hooks_note:
            out.append(hooks_note)

    try:
        upgraded = upgrade_statusline()
    except Exception:  # sensei's own upkeep never stands in the way of a session
        upgraded = ""
    if upgraded:
        banner = "%s\n%s" % (banner, upgraded) if banner else upgraded
    if banner:  # for the person: a glance at the gates, no model tokens
        msg = {"systemMessage": banner}
        if out:
            msg["hookSpecificOutput"] = {"hookEventName": "SessionStart",
                                         "additionalContext": clip("\n".join(out), CONTEXT_CHARS)}
        print(json.dumps(msg, ensure_ascii=False))
    elif out:
        print(clip("\n".join(out), CONTEXT_CHARS))
    return 0


def ago(ts):
    secs = max(0, int(time.time() - ts))
    if secs < 90:
        return "just now"
    if secs < 5400:
        return "%dm ago" % (secs // 60)
    if secs < 129600:
        return "%dh ago" % (secs // 3600)
    return "%dd ago" % (secs // 86400)


def status_banner(st, sid, intent="", others=0):
    """One line for the person: gates, last verification, task, other sessions."""
    parts = ["🥋 sensei", "🛡️ gates on"]
    green = st.get("green") or {}
    pending = turn_touched(st, sid)
    if st.get("unverified"):
        parts.append("⚠️ unverified: %s" % short(st["unverified"].get("reason") or "", 40))
    elif green.get("ts") and not pending:
        parts.append("✅ tests green %s" % ago(green["ts"]))
    if intent:
        parts.append("📋 " + short(intent, 48))
    if others:
        parts.append("👥 %d other session%s here" % (others, "" if others == 1 else "s"))
    return " · ".join(parts)


def cmd_session_end(inp):
    """SessionEnd: the session's files are free again; its work stays in the tree."""
    sid = current_session(inp)
    root = repo_root(inp.get("cwd") or os.environ.get("CLAUDE_PROJECT_DIR"))
    if not sid or not root or not os.path.isfile(os.path.join(root, ".sensei", "state", "gate.json")):
        return 0
    with updating_state(root) as st:
        rec = (st.get("sessions") or {}).get(sid)
        if isinstance(rec, dict):
            rec["ended"] = int(time.time())
            rec["end_reason"] = re.sub(r"[^\w-]", "", str(inp.get("reason") or ""))[:32]
    return 0


def config_note(root):
    """One line when .sensei/config.json is broken or partly ignored: never fail silently."""
    if not os.path.isfile(config_path(root)):
        return ""
    cfg, problems = read_config(root)
    if not problems:
        return ""
    if cfg is None:
        return "[sensei] .sensei/config.json is %s. Tell the user before other work." % problems[0]
    return clip("[sensei] .sensei/config.json: %s." % "; ".join(problems[:3]), 400)


def slow_test_note(cfg, st):
    key = fast_test(cfg)[0]
    if not key or (cfg.get("commands") or {}).get("test_files"):
        return ""
    times = sorted((st.get("timings") or {}).get(key) or [])
    if len(times) < 3 or times[len(times) // 2] < SLOW_TEST:
        return ""
    med = int(times[len(times) // 2])
    return ("[sensei] The fast test takes ~%dm%02ds at the end of each turn with changes. If the user "
            "mentions slow turns, suggest `commands.test_files` (each turn then runs only the new tests)."
            % (med // 60, med % 60))


# ---------------------------------------------------------------- check-edit

def check_config_edit(root):
    """Claude just edited .sensei/config.json: a broken file turns the gates off, so say it now."""
    _, problems = read_config(root)
    if problems:
        print(json.dumps({"decision": "block",
                          "reason": "sensei: .sensei/config.json: %s" % "; ".join(problems[:6])}))
    return 0


def existing_dir(path):
    d = os.path.dirname(os.path.abspath(path))
    while d and not os.path.isdir(d) and os.path.dirname(d) != d:
        d = os.path.dirname(d)
    return d


def cmd_pre_edit(inp):
    """PreToolUse Edit|Write|MultiEdit|NotebookEdit: a session does not edit another live
    session's uncommitted file. That is how two pieces of work get mixed into one."""
    sid = current_session(inp)
    ti = inp.get("tool_input") or {}
    path = ti.get("file_path") or ti.get("notebook_path") or ""
    if not sid or not path or skipping():
        return 0
    path = os.path.join(inp.get("cwd") or os.getcwd(), path)
    root = repo_root(existing_dir(path))
    if not root or not os.path.isfile(config_path(root)):
        return 0
    rel = os.path.relpath(os.path.realpath(path), os.path.realpath(root))
    if rel.startswith(".."):
        return 0
    rel = rel.replace(os.sep, "/")
    cfg = load_config(root)
    if not cfg or (cfg.get("gates") or {}).get("sessions") is False:
        return 0
    st = load_state(root)
    owner = file_owners(st, me=sid).get(rel)
    if not owner or owner == sid:
        return 0
    if not (held(rel) and os.path.isfile(os.path.join(root, rel))) and not dirty_paths(root, [rel]):
        return 0  # committed or reverted since: nobody holds it
    rec = st["sessions"][owner]
    mins = max(0, int((time.time() - (rec.get("files") or {}).get(rel, rec.get("seen", 0))) // 60))
    reason = ("sensei: %s has uncommitted changes from another Claude session in this checkout "
              "('%s', last edit %d min ago). Editing it would mix the two pieces of work. Leave this "
              "file to that session: do your part elsewhere, or tell the user what has to change in it. "
              "Only if the user says to take the file over: `python3 \"%s\" claim %s`, then retry."
              % (rel, session_label(rec) or "session " + owner[:8], mins, os.path.abspath(__file__),
                 quote_arg(rel)))
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                             "permissionDecisionReason": reason}}))
    return 0


def cmd_check_edit(inp):
    if skipping():
        return 0
    ti = inp.get("tool_input") or {}
    path = ti.get("file_path") or ti.get("notebook_path") or ""
    if not path:
        return 0
    root = repo_root(os.path.dirname(path) or inp.get("cwd"))
    if not root:
        return 0
    rel = os.path.relpath(os.path.realpath(path), os.path.realpath(root))
    if rel.startswith(".."):
        return 0
    rel = rel.replace(os.sep, "/")
    if rel == ".sensei/config.json":
        return check_config_edit(root)
    cfg = load_config(root)
    if not cfg:
        return 0
    sid = current_session(inp)
    ignored = matches(rel, cfg.get("ignore", DEFAULT_IGNORE))
    with updating_state(root) as st:
        # who wrote it: other sessions keep out of this file until it is committed
        record_edits(st, sid, inp, [rel], [] if ignored else [rel])
        warned = list(st.get("warned") or [])
        late = plan_note(st, sid, inp, cfg, True)
    if ignored or (cfg.get("gates") or {}).get("edit") is False:
        if late:
            print(json.dumps(with_context({}, late)))
        return 0  # the Stop gate still sees the file

    deadline = time.time() + EDIT_BUDGET
    notes, new_warned = [], []
    for chk in cfg.get("checks") or []:
        globs = chk.get("glob", "")
        globs = globs.split(",") if isinstance(globs, str) else globs
        if not matches(rel, globs):
            continue
        left = deadline - time.time()
        if left < 2:
            break  # the hook would be stopped mid-check; the Stop gate still runs the tests
        cmd, _ = command_spec(chk)
        status, out = run(root, chk, min(timeout_for(cfg, "check", 60), left), file=rel)
        if status == "red":
            with updating_state(root) as st:
                bump(st, "edit_red", root, rel)
            print(json.dumps(with_context({
                "decision": "block",
                "reason": "sensei check failed for %s (%s):\n%s" % (rel, cmd, tail(out)),
            }, late)))
            return 0
        if status == "env" and cmd not in warned + new_warned:
            new_warned.append(cmd)
            notes.append("🥋 sensei ⚠️ the check `%s` could not run, so edits to %s are not checked: %s"
                         % (cmd, ",".join(globs), tail(out, 2)))
    if new_warned:
        with updating_state(root) as st:
            st["warned"] = list(dict.fromkeys((st.get("warned") or []) + new_warned))

    msg = {}
    if notes:
        msg["systemMessage"] = clip("\n".join(notes), 600)
    if UI_FILE.search(rel) and consistency_mode(cfg) != "off":
        issues = consistency_issues(rel, added_lines(root, rel), cfg)
        if issues:
            msg["hookSpecificOutput"] = {
                "hookEventName": "PostToolUse",
                "additionalContext": "sensei consistency (%s): use the product's tokens and components "
                                     "instead:\n%s" % (rel, "\n".join("- " + i for i in issues[:5])),
            }
    msg = with_context(msg, late)
    if msg:
        print(json.dumps(msg))
    return 0


UI_FILE = re.compile(r"\.(tsx|jsx|vue|svelte)$")
CONSISTENCY = [
    (re.compile(r"(?<![&\w])#[0-9a-fA-F]{3,8}\b"), "raw hex color"),
    (re.compile(r"\bstyle=\{\{"), "inline style"),
    (re.compile(r"\b[a-z][a-z0-9-]*-\[[^\]\s]+\]"), "arbitrary value"),
]


def consistency_mode(cfg):
    return str(cfg.get("consistency", "warn")).lower()


def consistency_issues(path, lines, cfg):
    """Raw hex colors, inline styles and arbitrary values in UI files, outside token files."""
    if not UI_FILE.search(path) or matches(path, cfg.get("token_paths", [])):
        return []
    out = []
    for line in lines:
        if "sensei-allow" in line:
            continue
        for rx, name in CONSISTENCY:
            m = rx.search(line)
            if m:
                out.append("%s `%s`" % (name, m.group(0)))
    return out


def added_lines(root, rel):
    """Lines this file adds against HEAD; the whole file when it is new."""
    if git(root, "ls-files", "--error-unmatch", "--", rel).strip():
        diff = git(root, "diff", "-U0", "HEAD", "--", rel)
        return [l[1:] for l in diff.splitlines() if l.startswith("+") and not l.startswith("+++")]
    try:
        with open(os.path.join(root, rel), encoding="utf-8", errors="replace") as f:
            return f.read().splitlines()
    except OSError:
        return []


# ---------------------------------------------------------------- stop

def red_signature(out):
    """Same failure as last time? Timings and counts are ignored."""
    return hashlib.sha256(re.sub(r"\d+", "", out).encode()).hexdigest()[:12]


def turn_touched(st, sid):
    """Files changed in this session's turns since the last green run. Without a session id
    (an older client), every change in the checkout counts, as before."""
    sessions = st.get("sessions") or {}
    if sid and sessions:
        rec = sessions.get(sid)
        return (rec.get("touched") or []) if isinstance(rec, dict) else []
    return st.get("touched") or []


def cmd_subagent_stop(inp):
    """A subagent (often in its own worktree) may not hand back red work."""
    return cmd_stop(inp, agent=True)


def cmd_stop(inp, agent=False):
    root = repo_root(inp.get("cwd"))
    cfg = load_config(root) if root else None
    gate_key = "agent" if agent else "stop"
    if not cfg or skipping() or (cfg.get("gates") or {}).get(gate_key) is False:
        return 0
    sid = current_session(inp)
    snapshot = load_state(root)
    touched = turn_touched(snapshot, sid)
    if not touched:
        return 0  # nothing changed in this session's turns: other sessions verify their own

    # The tests run outside the state lock; their result is written under it, on a fresh read.
    files_spec = (cfg.get("commands") or {}).get("test_files")
    info = {}
    if files_spec:
        files = new_tests(root, touched)
        status, detail = verify_new_tests(root, cfg, files_spec, files, info)
        shown = command_spec(test_files_command(files_spec, root, files))[0]
    else:
        status, detail = verify(root, cfg, info)
        shown = command_spec(fast_test(cfg)[1] or "")[0]
    tree = fingerprint(root) if status == "red" else ""
    others = others_work(root, snapshot, sid) if status == "red" and sid else {}
    msg = None
    with updating_state(root) as st:
        bucket = turn_state(st, sid, inp)
        if not inp.get("stop_hook_active"):
            bucket["blocks"] = 0
        if status == "red":
            sig = red_signature(detail)
            if bucket.get("expected_red") and bucket["expected_red"] == tree:
                msg = None  # a reproduction test, red on purpose (fix flow)
            elif bucket.get("blocks", 0) >= MAX_BLOCKS or sig == bucket.get("accepted_red"):
                st["unverified"] = {"tree": tree, "ts": int(time.time()), "reason": "tests red"}
                bucket["accepted_red"] = sig
                bump(st, "unverified", root, "tests red")
                msg = {"systemMessage": "🥋 sensei ⚠️ tests are still red: this change is unverified."}
            else:
                bucket["blocks"] = bucket.get("blocks", 0) + 1
                bump(st, "agent_block" if agent else "stop_block", root, tail(detail, 3))
                note = ""
                if others:
                    note = ("\nAnother Claude session is changing this checkout too: %s. If the failure "
                            "comes from its files, do not edit them: %s, and stop."
                            % (describe_others(st, others), "say so" if agent else "tell the user"))
                msg = {
                    "decision": "block",
                    "reason": "sensei: `%s` is red after your changes. Fix the cause (do not weaken "
                              "or skip tests), or %s why it cannot pass.%s\n%s"
                              % (shown,
                                 "say in your final report" if agent else "tell the user", note, detail),
                    "systemMessage": "🥋 sensei ❌ tests red: sent back to Claude to fix (try %d of %d)"
                                     % (bucket["blocks"], MAX_BLOCKS),
                }
        elif status == "env":
            bump(st, "unverified", root, "environment: " + tail(detail, 2))
            msg = {"systemMessage": "🥋 sensei ⚠️ could not verify (environment): " + clip(detail, 300)}
        elif status == "green" and not info.get("ran") and not files_spec:
            if is_green(st, fingerprint(root)):  # back to a tree that passed: nothing to verify
                st["touched"] = []
                for rec in (st.get("sessions") or {}).values():
                    if isinstance(rec, dict):
                        rec.pop("touched", None)
        elif status == "green" and info.get("ran") and not agent:
            msg = {"systemMessage": "🥋 sensei ✅ %s green in %s"
                                    % ("new tests" if files_spec else "tests", duration(info["secs"]))}
    if msg:
        print(json.dumps(msg, ensure_ascii=False))
    return 0


def duration(secs):
    secs = int(round(secs))
    return "%ds" % secs if secs < 60 else "%dm%02ds" % (secs // 60, secs % 60)


# ---------------------------------------------------------------- commit gate

GIT_COMMIT = re.compile(r"(^|[;&|({\s\"'`])git(\.exe)?(\s+-[cC]\s+\S+)*\s+commit\b")
TEST_PATH = re.compile(
    r"(^|/)(tests?|__tests__|specs?|e2e|cypress)/|[._-](test|spec)s?\.[A-Za-z]+$|\.cy\.[jt]sx?$|"
    r"Tests?\.(cs|fs|vb|java|kt|swift|php|scala)$|_test\.(go|py|rb|exs?)$|(^|/)test_[^/]+\.py$|\.Tests?/"
)
ASSERT = re.compile(
    r"\bAssert\.|\bassert\b|\bexpect\(|\.Should\(|\.should\b|\bassert[A-Z]\w*\(|\brequire\.\w+\(|\bt\.(Error|Fatal)|"
    r"\b(debug_)?assert(_eq|_ne)?!|\bXCTAssert\w*|\bshould[A-Z]\w*\b|\bverify\("
)
SKIP_ADDED = re.compile(
    r"\.(skip|only|skipIf|runIf|fixme)\(|\b(xit|xdescribe|xtest|xcontext|fit|fdescribe|fcontext)\(|"
    r"\[(Ignore|Explicit)\b|Skip\s*=\s*\"|@(Disabled|Ignore)\b|#\[ignore\b|"
    r"@pytest\.mark\.(skip|xfail)|@unittest\.expectedFailure|\bt\.Skip(Now|f)?\(|\bpytest\.skip\(|"
    r"\bAssert\.Inconclusive\("
)
SILENCER = re.compile(
    r"@ts-ignore|@ts-nocheck|@ts-expect-error|\bas any\b|eslint-disable|#pragma warning disable|"
    r"\bnull!|# type: ignore|# noqa|@SuppressWarnings|SuppressMessage\("
)
EMPTY_CATCH = re.compile(r"\bcatch\b[^{]*\{\s*\}|\bexcept\b[^:]*:\s*pass\b")
CATCH_OPEN = re.compile(r"\bcatch\b[^{]*\{\s*$")
EXCEPT_OPEN = re.compile(r"^\s*except\b[^:]*:\s*$")
DEBUG = re.compile(
    r"\bconsole\.(log|debug)\(|^\s*debugger;?|\bDebug\.WriteLine\(|\bDebugger\.Break\(|\bbinding\.(pry|irb)\b|"
    r"\bbreakpoint\(\)|\b(i?pdb)\.set_trace\(|^\s*byebug\b|\bvar_dump\("
)
SECRETS = [
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"\b(sk|rk)-[A-Za-z0-9_-]{20,}"),
    re.compile(r"\b(sk|rk)_live_[0-9A-Za-z]{20,}"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}"),
    re.compile(r"\bgithub_pat_[A-Za-z0-9_]{60,}"),
    re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}"),
    re.compile(r"https://hooks\.slack\.com/services/T[A-Z0-9]+/B[A-Z0-9]+/[A-Za-z0-9]{20,}"),
    re.compile(r"\bAIza[0-9A-Za-z_-]{35}"),
    re.compile(r"\bnpm_[A-Za-z0-9]{36}\b"),
    re.compile(r"_authToken\s*=\s*[^\s$]{20,}"),
    re.compile(r"AccountKey=[A-Za-z0-9+/]{80,}"),
    re.compile(r"(?i)aws_secret_access_key[\"']?\s*[:=]\s*[\"']?[A-Za-z0-9/+]{40}\b"),
    re.compile(r"(?i)(api[_-]?key|secret|passw(or)?d|token)[\"']?\s*[:=]\s*[\"'][A-Za-z0-9/+_\-]{16,}[\"']"),
]
# Keys published on purpose: the Azure Storage emulator's account key (devstoreaccount1).
PUBLIC_SECRETS = ("Eby8vdM02xNOcqFlqUwJPLlmEtlCDXJ1OUzFT50uSRZ6IFsuFq2UVErCz4I6tq",)
# Prose: code samples in docs are not leftovers or silencers; secrets and conflict markers still count.
DOC_FILE = re.compile(r"\.(md|mdx|markdown|rst|txt|adoc|asciidoc)$", re.I)
# .env files hold KEY=value lines without quotes: a value under a secret-looking key is a leak.
ENV_FILE = re.compile(r"(^|/)\.env(\.[\w.-]+)?$|\.env$")
ENV_TEMPLATE = re.compile(r"\.(example|sample|template|dist|defaults?|schema)$", re.I)
ENV_LINE = re.compile(r"^\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*['\"]?([^'\"#\s]*)")
ENV_SECRET_KEY = re.compile(r"SECRET|TOKEN|PASSWORD|PASSWD|_PASS$|PRIVATE_KEY|API_?KEY|ACCESS_KEY|CREDENTIAL", re.I)
ENV_PUBLIC_KEY = re.compile(r"^(VITE_|NEXT_PUBLIC_|REACT_APP_|EXPO_PUBLIC_|NUXT_PUBLIC_|GATSBY_|PUBLIC_)", re.I)
PLACEHOLDER = re.compile(r"^(\$|<|\{|\*|x{3,}|your|change|example|dummy|placeholder|todo|none|null|true|false)",
                         re.I)
CONFLICT = re.compile(r"^(<{7}|>{7})( |$)")
SNAPSHOT = re.compile(r"\.snap$|__snapshots__/|\.verified\.\w+$")
COMMENT_LINE = re.compile(r"^\s*(//|#|/\*|\*|--)")


def env_secret(path, line):
    """The key of a secret-looking assignment in a .env file, or None."""
    if not ENV_FILE.search(path) or ENV_TEMPLATE.search(path):
        return None
    m = ENV_LINE.match(line)
    if not m:
        return None
    key, value = m.group(1), m.group(2)
    if ENV_SECRET_KEY.search(key) and not ENV_PUBLIC_KEY.match(key) and len(value) >= 12 \
            and not PLACEHOLDER.match(value) and not any(k in value for k in PUBLIC_SECRETS):
        return key
    return None


def comment_reason(line):
    """A comment on the line with at least three words: why an empty catch is fine."""
    m = re.search(r"(//|#|/\*|--)\s*(.*)$", line)
    return bool(m) and len(re.findall(r"[A-Za-zÀ-ɏ]{2,}", m.group(2))) >= 3


def has_reason(line, m, prev):
    if "sensei-allow" in line:
        return True
    after = line[m.end():]
    words = re.findall(r"[A-Za-zÀ-ɏ]{2,}", re.sub(r"[\w@/-]*(-|/)[\w@/-]*", " ", after))
    if len(words) >= 3:
        return True
    return bool(prev and COMMENT_LINE.match(prev) and not SILENCER.search(prev)
                and len(re.findall(r"\w{2,}", prev)) >= 3)


def parse_diff(diff):
    """Yield (path, deleted, added_lines, removed_lines) per file from a -U0 diff."""
    files = []
    cur = None
    for line in diff.splitlines():
        if line.startswith("diff --git "):
            cur = {"path": "", "deleted": False, "added": [], "removed": []}
            files.append(cur)
            m = re.match(r"diff --git a/(.*) b/(.*)$", line)
            if m:
                cur["path"] = m.group(2)
        elif cur is None:
            continue
        elif line.startswith("deleted file mode"):
            cur["deleted"] = True
        elif line.startswith("+++ b/"):
            cur["path"] = line[6:]
        elif line.startswith("--- a/") and cur["deleted"]:
            cur["path"] = line[6:]
        elif line.startswith("@@"):
            cur.setdefault("breaks", set()).add(len(cur["added"]))  # a new hunk starts here
        elif line.startswith("+") and not line.startswith("+++"):
            cur["added"].append(line[1:])
        elif line.startswith("-") and not line.startswith("---"):
            cur["removed"].append(line[1:])
    return files


def scan(diff, cfg):
    problems = []
    files = parse_diff(diff)
    allow_debug = cfg.get("allow_debug", [])
    snaps = 0
    for f in files:
        path = f["path"]
        is_test = bool(TEST_PATH.search(path))
        is_doc = bool(DOC_FILE.search(path))
        if SNAPSHOT.search(path):
            snaps += 1
            continue
        if is_test and f["deleted"]:
            problems.append("test weakened: test file deleted: %s" % path)
            continue
        if is_test:
            rem = sum(1 for l in f["removed"] if ASSERT.search(l))
            add = sum(1 for l in f["added"] if ASSERT.search(l))
            if rem > add:
                problems.append("test weakened: %s loses %d assertion(s)" % (path, rem - add))
        prev = ""
        breaks = f.get("breaks") or set()
        for i, line in enumerate(f["added"]):
            if i in breaks:
                prev = ""  # the line above is not in the diff
            if "sensei-allow" in line:
                prev = line
                continue
            if is_test:
                m = SKIP_ADDED.search(line)
                if m:
                    problems.append("test weakened: %s adds `%s`" % (path, m.group(0).strip()))
            m = None if is_doc else SILENCER.search(line)
            if m and not has_reason(line, m, prev):
                problems.append("silencer without a reason comment: %s: `%s`" % (path, line.strip()[:80]))
            nxt = f["added"][i + 1] if i + 1 < len(f["added"]) and i + 1 not in breaks else None
            empty = not is_doc and (EMPTY_CATCH.search(line) or nxt is not None and (
                CATCH_OPEN.search(line) and nxt.strip() == "}"
                or EXCEPT_OPEN.search(line) and nxt.strip() == "pass"))
            if empty and not comment_reason(line) and not (nxt is not None and comment_reason(nxt)):
                problems.append("empty catch: %s: `%s`" % (path, line.strip()[:80]))
            if not is_test and not is_doc and DEBUG.search(line) and not matches(path, allow_debug):
                problems.append("debug leftover: %s: `%s`" % (path, line.strip()[:80]))
            if CONFLICT.search(line):
                problems.append("merge conflict marker: %s: `%s`" % (path, line.strip()[:40]))
            for rx in SECRETS:
                s = rx.search(line)
                if s and not any(k in s.group(0) for k in PUBLIC_SECRETS):
                    v = s.group(0)
                    problems.append("possible secret: %s: %s...%s" % (path, v[:4], v[-2:]))
                    break
            else:
                key = env_secret(path, line)
                if key:
                    problems.append("possible secret: %s: %s=..." % (path, key))
            prev = line
        if consistency_mode(cfg) == "block":
            for issue in consistency_issues(path, f["added"], cfg):
                problems.append("consistency: %s: %s" % (path, issue))
    if snaps > 3:
        problems.append("test weakened: %d snapshot files updated at once" % snaps)
    return problems


CARRY_DAYS = 14
CARRY_MAX = 2000


def file_hashes(diff):
    out = {}
    for f in parse_diff(diff):
        body = "%s\0%d\0%s\0%s" % (f["path"], f["deleted"], "\n".join(f["removed"]), "\n".join(f["added"]))
        out[f["path"]] = hashlib.sha256(body.encode("utf-8", "replace")).hexdigest()[:20]
    return out


def remember_files(st, key, diff, what):
    now = int(time.time())
    seen = {h: v for h, v in (st.get(key) or {}).items()
            if isinstance(v, list) and now - v[0] < CARRY_DAYS * 86400}
    for h in file_hashes(diff).values():
        seen[h] = [now, what]
    if len(seen) > CARRY_MAX:
        seen = dict(sorted(seen.items(), key=lambda kv: kv[1][0])[-CARRY_MAX:])
    st[key] = seen


def carried(root, key, diff):
    hashes = list(file_hashes(diff).values())
    if not hashes:
        return None
    known = {}
    for r in {os.path.normcase(main_root(root) or root): main_root(root) or root,
              os.path.normcase(root): root}.values():
        known.update(load_state(r).get(key) or {})
    if not all(h in known for h in hashes):
        return None
    whats = [set((known[h][1] or "").split(",")) for h in hashes]
    return sorted(set.intersection(*whats) - {""})


def staged_diff(root, all_tracked, context=False):
    ctx = [] if context else ["-U0"]
    if all_tracked:
        # Working tree against HEAD, untracked files included (intent-to-add on a temp index).
        fd, tmp = tempfile.mkstemp(prefix="sensei-index-")
        os.close(fd)
        try:
            gitdir = git(root, "rev-parse", "--absolute-git-dir").strip()
            idx = os.path.join(gitdir, "index")
            if os.path.exists(idx):
                shutil.copy2(idx, tmp)  # keep mtime: git's racy-clean check depends on it
            else:
                os.remove(tmp)
            env = {**os.environ, "GIT_INDEX_FILE": tmp}
            paths = all_tracked if isinstance(all_tracked, list) else ["."]
            git(root, "add", "-A", "--", *paths, env=env)
            return git(root, "diff", "--cached", "HEAD", "--no-color", "--no-ext-diff", *ctx, env=env)
        finally:
            if os.path.exists(tmp):
                os.remove(tmp)
    return git(root, "diff", "--cached", "--no-color", "--no-ext-diff", *ctx)


def diff_hash(root, all_tracked=False):
    return hashlib.sha256(staged_diff(root, all_tracked, context=True).encode()).hexdigest()[:16]


def diff_size(root, all_tracked, cfg):
    total, paths = 0, []
    for f in parse_diff(staged_diff(root, all_tracked)):
        p = f["path"]
        paths.append(p)
        if SNAPSHOT.search(p) or re.search(r"lock(\.json|\.yaml)?$|\.lock$", p):
            continue
        total += len(f["added"]) + len(f["removed"])
    return total, paths


def reviewed(root, all_tracked=False):
    return os.path.isfile(os.path.join(state_dir(root), "reviews", diff_hash(root, all_tracked)))


def mark_reviewed(root, all_tracked=False):
    h = diff_hash(root, all_tracked)
    d = os.path.join(state_dir(root), "reviews")
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, h), "w").close()
    prune_reviews(d)
    return h


def prune_reviews(d):
    """One empty file per reviewed diff: drop the ones no commit will ask about again."""
    cutoff = time.time() - REVIEW_KEEP_DAYS * 86400
    try:
        names = os.listdir(d)
    except OSError:
        return
    for name in names:
        path = os.path.join(d, name)
        try:
            if os.path.getmtime(path) < cutoff:
                os.remove(path)
        except OSError:
            pass


def commit_problems(root, cfg, all_tracked=False, sid=""):
    diff = staged_diff(root, all_tracked)
    if not diff.strip():
        return []
    problems = scan(diff, cfg)

    st = load_state(root)
    staged = {f["path"] for f in parse_diff(diff)}
    others = others_work(root, st, sid) if (cfg.get("gates") or {}).get("sessions") is not False else {}
    foreign = {k: [p for p in v if p in staged] for k, v in others.items()}
    foreign = {k: v for k, v in foreign.items() if v}
    if sid and foreign:
        names = sorted({p for v in foreign.values() for p in v})
        problems.append(
            "another session's work is staged: %s. Commit only this session's files: unstage those "
            "(`git restore --staged -- %s`) and commit without `-a`; `python3 \"%s\" mine` lists yours"
            % (describe_others(st, foreign), " ".join(quote_arg(p) for p in names[:10]),
               os.path.abspath(__file__)))
    rest = {k: [p for p in v if p not in staged] for k, v in others.items()}
    rest = {k: v for k, v in rest.items() if v}

    linked = in_linked_worktree(root)
    carried_what = carried(root, "green_files", diff) if linked else None
    if carried_what is None and rest and not is_green(st, fingerprint(root)):
        # Another session's half-done work shares this tree: judge the commit by its own files,
        # whose exact diffs passed the fast test in an earlier run.
        carried_what = carried(root, "green_files", diff)
    if linked and not reviewed(root, all_tracked) and carried(root, "reviewed_files", diff) is not None:
        mark_reviewed(root, all_tracked)
    size, paths = diff_size(root, all_tracked, cfg)
    limit = int(cfg.get("review_threshold_lines", 150))
    shared = [p for p in paths if matches(p, cfg.get("shared_paths", []))]
    if (size > limit or shared) and not reviewed(root, all_tracked):
        why = "%d changed lines" % size if size > limit else "shared code (%s)" % shared[0]
        problems.append("%s need a review first: run /sensei:ship, or review and then "
                        "`python3 \"%s\" mark-review`" % (why, os.path.abspath(__file__)))
    if problems:
        problems.append("tests not run yet: they run once the problems above are fixed")
        return problems
    if carried_what is not None:
        # Only this staged diff is vouched for, never the whole tree: the prepare-commit-msg
        # hook gives the trailer when the commit's diff is this one.
        mark = {"diff": diff_hash(root, all_tracked), "ts": int(time.time()), "what": carried_what + ["carried"]}
        with updating_state(root) as s2:
            s2["carried"] = mark
        status, detail = "green", ""
    else:
        status, detail = verify(root, cfg)
    if status == "red":
        note = ""
        if rest:
            note = ("\nThis tree also holds another session's uncommitted work: %s. If the failure is in "
                    "its files, commit after that session is green, or work in a worktree."
                    % describe_others(st, rest))
        problems.append("fast tests are red:\n" + detail + note)
    elif status == "env":
        problems.append("cannot verify, environment problem:\n" + tail(detail, 5))

    return problems


KINDS = [("test weakened", "test_weakened"), ("silencer", "silencer"), ("empty catch", "empty_catch"),
         ("debug leftover", "debug"), ("possible secret", "secret"), ("fast tests are red", "tests_red"),
         ("cannot verify", "env"), ("need a review", "review"), ("consistency", "consistency"),
         ("conflict marker", "conflict")]


def problem_kinds(problems):
    out = []
    for p in problems:
        for needle, kind in KINDS:
            if needle in p and kind not in out:
                out.append(kind)
    return out


def report(problems):
    head = "🥋 sensei commit gate: %d problem(s)." % len(problems)
    body = "\n".join("- " + p for p in problems)
    foot = ("Fix them. A justified silencer needs a reason comment on the same line. "
            "Skip only if the user explicitly asks: SENSEI_SKIP=1 git commit ...")
    return clip("\n".join([head, tail(body, MAX_LINES), foot]), 2500)


COMMIT_VALUE_OPTS = {"-m", "--message", "-F", "--file", "-c", "-C", "--reuse-message",
                     "--reedit-message", "--author", "--date", "--fixup", "--squash", "-t",
                     "--template", "--trailer", "--cleanup", "-S", "--gpg-sign"}


def shell_path(p, cwd):
    p = os.path.expanduser(p.strip("\"'"))
    if os.name == "nt":
        m = re.match(r"^/([a-zA-Z])(/|$)(.*)", p)
        if m:
            p = "%s:/%s" % (m.group(1), m.group(3))
    return os.path.normpath(p if os.path.isabs(p) else os.path.join(cwd, p))


CMD_PREFIX = {"sudo", "command", "env", "time", "nice", "nohup", "exec", "if", "then", "else", "elif",
              "do", "while", "until", "!", "&", "&&"}
SHELLS = {"bash", "sh", "zsh", "dash", "pwsh", "powershell"}


def git_calls(command, cwd, depth=0):
    calls = []
    for seg in re.split(r"&&|\|\||[;\n|]", command):
        try:
            tokens = [t.strip("\"'") for t in shlex.split(seg, posix=False)]
        except ValueError:
            tokens = seg.split()
        if tokens:
            tokens[0] = tokens[0].lstrip("({")
            if not tokens[0]:
                tokens = tokens[1:]
        while tokens and (re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", tokens[0]) or tokens[0] in CMD_PREFIX):
            tokens = tokens[1:]
            while tokens and tokens[0].startswith("-") and len(tokens) > 1:
                tokens = tokens[1:]  # options of the prefix: `nice -n 5`, `env -i`
        if not tokens:
            continue
        if tokens[0] in SHELLS and len(tokens) > 2 and tokens[1] in ("-c", "-Command") and depth < 2:
            calls += git_calls(" ".join(tokens[2:]), cwd, depth + 1)
            continue
        if tokens[0] in ("cd", "pushd", "Set-Location", "sl") and len(tokens) > 1:
            cwd = shell_path(tokens[1], cwd)
            continue
        if tokens[0] not in ("git", "git.exe"):
            continue
        d, i = cwd, 1
        while i < len(tokens) and tokens[i].startswith("-"):
            if tokens[i] == "-C" and i + 1 < len(tokens):
                d = shell_path(tokens[i + 1], d)
                i += 2
            elif tokens[i] == "-c":
                i += 2
            else:
                i += 1
        if i < len(tokens):
            calls.append((d, tokens[i], tokens[i + 1:]))
    return calls


def rel_paths(root, d, args):
    out = []
    for a in args:
        p = os.path.relpath(shell_path(a, d), root).replace(os.sep, "/")
        out.append(p)
    return out


def commit_scope(root, calls, commit):
    norm = os.path.normcase(root)
    args = commit[2] if commit else []
    whole, paths, i = False, [], 0
    while i < len(args):
        a = args[i]
        if a.startswith(("<", ">", "$(", "\"$(", "'$(", "`", "2>", "&")):
            break
        if a == "--":
            paths += rel_paths(root, commit[0], args[i + 1:])
            break
        if a in COMMIT_VALUE_OPTS:
            i += 2
            continue
        if a in ("-a", "--all") or re.match(r"^-[A-Za-z]*a[A-Za-z]*$", a) and not a.startswith("--"):
            whole = True
        elif not a.startswith("-"):
            paths += rel_paths(root, commit[0], [a])
        i += 1
    for d, sub, rest in calls:
        if sub not in ("add", "stage") or os.path.normcase(repo_root(d) or "") != norm:
            continue
        named = [a for a in rest if not a.startswith("-")]
        if any(a in ("-A", "--all", "-u", "--update") for a in rest) or not named \
                or any(a in (".", ":/", "*") for a in named):
            whole = True
        else:
            paths += rel_paths(root, d, named)
    if whole:
        return True
    if paths:
        return paths
    if staged_diff(root, False).strip():
        return False
    if "--amend" in args:
        return None
    return True


# ---------------------------------------------------------------- Bash in a shared checkout
#
# Edit and Write go through pre-edit. A shell command can write files too (sed -i, a redirect, an
# inline script) and git can discard everyone's uncommitted work at once (stash, reset --hard).
# Clear cases are refused before they run; post-bash catches the rest afterwards.

INTERPRETERS = ("python", "python3", "node", "ruby", "perl", "php", "deno", "bun")
WRITE_CALL = re.compile(
    r"(?:\bopen\([^)]*,\s*(?:mode\s*=\s*)?|\.open\(\s*)['\"](?:[wax]b?\+?|r\+b?|\+?>{1,2})['\"]"  # open(p, 'w')
    r"|write_text\(|write_bytes\(|writeFile|appendFile|createWriteStream|(?<!stdout|stderr)\.write\("
    r"|\bfs\.(?:rm|unlink|rename)|os\.(?:remove|rename|replace|unlink)\(|shutil\.(?:move|rmtree|copy\w*)\("
    r"|File\.(?:delete|rename)|\bunlink\s*\(")


def path_in(rel, text):
    return re.search(r"(?:^|(?<=[\s'\"=(,<>]))(?:[^\s'\"=(,<>]*/)?%s(?=$|[\s'\");,|&>])" % re.escape(rel), text)


def shell_segments(command):
    for seg in re.split(r"&&|\|\||[;\n|]", command):
        try:
            tokens = [t.strip("\"'") for t in shlex.split(seg, posix=False)]
        except ValueError:
            tokens = seg.split()
        while tokens and (re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", tokens[0]) or tokens[0] in CMD_PREFIX):
            tokens = tokens[1:]
        if tokens:
            yield seg, tokens


def command_writes(command, rel):
    """Does this shell command plainly write, move or delete `rel`? Reading it is fine."""
    if not path_in(rel, command):
        return False
    if re.search(r">>?\|?\s*(?:[^\s'\"]*/)?%s(?=$|[\s'\");|&])" % re.escape(rel), command):
        return True  # a redirect into the file
    for seg, tokens in shell_segments(command):
        name = os.path.basename(tokens[0])
        here = path_in(rel, seg)
        if name in ("tee",) and here:
            return True
        if name in ("sed", "perl", "ruby", "gsed") and here and any(
                t.startswith(("-i", "--in-place")) or re.match(r"^-\w*i", t) for t in tokens[1:]):
            return True
        if name in ("rm", "unlink", "truncate", "touch", "shred", "mv", "chmod") and here:
            return True
        if name in ("cp", "install", "ln", "rsync") and len(tokens) > 2 and path_in(rel, tokens[-1]):
            return True
        if name == "dd" and re.search(r"\bof=(?:[^\s]*/)?%s\b" % re.escape(rel), seg):
            return True
        if name == "git" and here:
            rest = tokens[1:]
            while rest and rest[0].startswith("-"):
                rest = rest[2:] if rest[0] in ("-C", "-c") else rest[1:]
            sub = rest[0] if rest else ""
            index_only = ("--staged" in rest and not {"--worktree", "-W"} & set(rest)) or \
                (sub == "rm" and "--cached" in rest)
            if sub in ("checkout", "restore", "rm", "mv") and not index_only:
                return True
    first = os.path.basename(next(shell_segments(command), ("", [""]))[1][0])
    if re.sub(r"[\d.]+$", "", first) in INTERPRETERS or re.search(r"\b(?:python3?|node|ruby|perl)\b\s+-", command):
        return bool(WRITE_CALL.search(command))  # an inline script that writes, with the file named in it
    return False


def stash_paths(args):
    """Action and pathspecs of a `git stash` call (`-m` values are not paths)."""
    if "--" in args:
        head, spec = args[:args.index("--")], args[args.index("--") + 1:]
    else:
        head, spec = args, []
    words, skip = [], False
    for a in head:
        if skip:
            skip = False
        elif a in ("-m", "--message"):
            skip = True
        elif not a.startswith("-"):
            words.append(a)
    action = words[0] if words and words[0] in ("push", "save", "list", "show", "apply", "pop", "drop",
                                                 "branch", "clear", "create", "store") else "push"
    if words and words[0] == action:
        words = words[1:]
    return action, spec or ([] if action == "save" else words)


def git_discards(root, command, cwd, held):
    """The git calls in this command that would take away or move other sessions' uncommitted
    work: everything at once (stash, reset --hard, clean -f, a branch switch), or a path that
    covers their files (`checkout .`, `restore src/`)."""
    def covers(p):
        p = p.strip("/") if p not in ("/", ":/") else p
        return p in (".", "*", ":/", "") or any(h == p or h.startswith(p + "/") for h in held)

    found = []
    for d, sub, args in git_calls(command, cwd):
        if os.path.realpath(d) != os.path.realpath(cwd) and repo_root(d) != root:
            continue  # a git call in another repository
        opts = [a for a in args if a.startswith("-")]
        words = [a for a in args if not a.startswith("-") and a != "--"]
        if sub == "stash":
            action, paths = stash_paths(args)
            if action == "save" or (action == "push" and (not paths or any(covers(p) for p in paths))):
                found.append("git stash")
        elif sub == "reset" and "--hard" in opts:
            found.append("git reset --hard")
        elif sub == "clean" and any(o == "--force" or re.match(r"^-[a-zA-Z]*f", o) for o in opts):
            found.append("git clean -f")
        elif sub in ("checkout", "restore") and "--staged" not in opts and any(covers(p) for p in words) \
                and not (sub == "checkout" and len(words) == 1 and "--" not in args
                         and git(root, "rev-parse", "--verify", "--quiet", "refs/heads/" + words[0]).strip()):
            found.append("git %s %s" % (sub, next(p for p in words if covers(p))))
        elif sub == "switch" or (sub == "checkout" and ({"-b", "-B", "-f", "--force"} & set(opts))):
            found.append("git %s" % " ".join([sub] + opts[:1]))
        elif sub == "checkout" and len(words) == 1 and "--" not in args \
                and git(root, "rev-parse", "--verify", "--quiet", "refs/heads/" + words[0]).strip():
            found.append("git checkout %s" % words[0])
    return found


def bash_guard(inp):
    """PreToolUse Bash: refuse a command that writes another live session's uncommitted file,
    or that discards or moves everyone's uncommitted work while another session has some."""
    sid = current_session(inp)
    command = (inp.get("tool_input") or {}).get("command") or ""
    cwd = inp.get("cwd") or os.getcwd()
    root = repo_root(cwd) if sid and command else None
    if not root or skipping() or re.search(r"\b%s=1\b" % SKIP_ENV, command):
        return None
    if not os.path.isfile(config_path(root)):
        return None
    cfg = load_config(root)
    if not cfg or (cfg.get("gates") or {}).get("sessions") is False:
        return None
    st = load_state(root)
    foreign = {rel: s for rel, s in file_owners(st, me=sid).items() if s != sid}
    if not foreign:
        return None
    named = [rel for rel in foreign if path_in(rel, command)]
    risky = "git" in command and re.search(r"\b(?:stash|reset|clean|checkout|restore|switch)\b", command)
    if not named and not risky:
        return None
    others = others_work(root, st, sid)
    if not others:
        return None
    held = {p: k for k, ps in others.items() for p in ps}
    hit = [rel for rel in named if rel in held and command_writes(command, rel)]
    gate_cmd = quote_arg(os.path.abspath(__file__))
    if hit:
        owner = held[hit[0]]
        rec = st["sessions"][owner]
        return ("sensei: this command writes %s, which has uncommitted changes from another Claude session "
                "in this checkout ('%s'). That would mix the two pieces of work. Leave the file to that "
                "session: do your part elsewhere, or tell the user what has to change in it. Only if the "
                "user says to take it over: `python3 %s claim %s`, then retry."
                % (", ".join(hit), session_label(rec) or "session " + owner[:8], gate_cmd,
                   " ".join(quote_arg(r) for r in hit)))
    discards = git_discards(root, command, cwd, held) if risky else []
    if discards:
        return ("sensei: `%s` would also take away or move another Claude session's uncommitted work in "
                "this checkout: %s. Act on this session's files only (`git stash push -- <paths>`, "
                "`git restore -- <paths>`; `python3 %s mine` lists them), or ask the user first. Separate "
                "work belongs in a worktree (EnterWorktree)." % (discards[0], describe_others(st, others), gate_cmd))
    return None


BASH_MARKS_HOURS = 6  # a command that never finished leaves its start mark this long


def bash_marks(root):
    return os.path.join(state_dir(root), "bash")


def tool_use(inp):
    return re.sub(r"[^\w.-]", "", str(inp.get("tool_use_id") or ""))[:80]


def bash_started(inp):
    """Mark when a command starts, so the files it changes can be told apart afterwards."""
    tid = tool_use(inp)
    root = repo_root(inp.get("cwd") or os.getcwd()) if tid else None
    if not root or not os.path.isfile(config_path(root)):
        return
    d = bash_marks(root)
    try:
        os.makedirs(d, exist_ok=True)
        old = time.time() - BASH_MARKS_HOURS * 3600
        for e in os.scandir(d):
            if e.stat().st_mtime < old:
                os.remove(e.path)
        with open(os.path.join(d, tid), "w") as f:
            f.write(repr(time.time()))
    except OSError:
        pass


def cmd_post_bash(inp):
    """PostToolUse Bash|PowerShell: files a command changed (sed, a script, a generator) count as
    this session's edits, as Edit and Write do: the Stop gate verifies them, and other sessions
    keep out of them. A file another session edited while the command ran stays theirs."""
    tid = tool_use(inp)
    root = repo_root(inp.get("cwd") or os.getcwd()) if tid else None
    if not root or not os.path.isfile(config_path(root)):
        return 0
    mark = os.path.join(bash_marks(root), tid)
    try:
        with open(mark) as f:
            started = float(f.read().strip() or 0)
        os.remove(mark)
    except (OSError, ValueError):
        return 0
    cfg = load_config(root)
    if not cfg:
        return 0
    sid = current_session(inp)
    st = load_state(root)
    sessions = st.get("sessions") or {}
    theirs = {rel for k, rec in sessions.items() if k != sid and isinstance(rec, dict)
              for rel, ts in (rec.get("files") or {}).items() if ts >= started - 1}
    held = {}
    if sid and (cfg.get("gates") or {}).get("sessions") is not False:
        held = {rel: k for rel, k in file_owners(st, me=sid).items() if k != sid and rel not in theirs}
    changed, crossed = [], []
    for rel in sorted(dirty_paths(root)):
        if rel in theirs:
            continue  # the other session wrote it while this command ran
        try:
            if os.stat(os.path.join(root, rel)).st_mtime >= started - 1:
                (crossed if rel in held else changed).append(rel)
        except OSError:
            continue  # deleted: nothing left to verify or to hold
    late = ""
    if changed or crossed:
        ignore = cfg.get("ignore", DEFAULT_IGNORE)
        with updating_state(root) as st2:
            record_edits(st2, sid, inp, changed, [rel for rel in changed + crossed if not matches(rel, ignore)])
            late = plan_note(st2, sid, inp, cfg, True)
    elif sid:
        mine = sessions.get(sid) or {}
        if mine.get("multi") and mine.get("plan_seen", 0) < (mine.get("asked") or 1):
            with updating_state(root) as st2:  # only until this request's plan question is settled
                late = plan_note(st2, sid, inp, cfg, False)
    if crossed:
        rec = sessions.get(held[crossed[0]]) or {}
        print(json.dumps(with_context({
            "decision": "block",
            "reason": "sensei: this command changed %s, which also holds another Claude session's uncommitted "
                      "work ('%s'). The two pieces of work are now mixed in it. Do not undo that with git "
                      "checkout, restore or stash: that throws away the other session's work too. Tell the user "
                      "what you changed there, and leave the file alone from now on."
                      % (", ".join(crossed), session_label(rec) or "session " + held[crossed[0]][:8]),
            "systemMessage": "🥋 sensei ⚠️ a command changed another session's file: " + ", ".join(crossed),
        }, late), ensure_ascii=False))
    elif late:
        print(json.dumps(with_context({}, late)))
    return 0


def record_edits(st, sid, inp, owned, touched):
    """Files this session wrote: held by it until committed, and to verify at the end of the turn."""
    buckets = [st]
    now = int(time.time())
    if sid:
        rec = session_rec(st, sid, inp)
        files = rec["files"] if isinstance(rec.get("files"), dict) else {}
        for rel in owned:
            files[rel] = now
        if len(files) > SESSION_FILES_MAX:
            files = dict(sorted(files.items(), key=lambda kv: kv[1])[-SESSION_FILES_MAX:])
        rec["files"] = files
        buckets.append(rec)
    if touched:
        st.setdefault("task_start", now)
        for bucket in buckets:
            have = bucket.setdefault("touched", [])
            have.extend(rel for rel in touched if rel not in have)


VERIFY_WORDS = re.compile(r"\b(?:tsc|typecheck|type-check|vitest|jest|eslint|pytest|ruff|mypy|"
                          r"dotnet\s+(?:build|test)|mvn\s+(?:test|verify)|cargo\s+(?:test|build|check|clippy)|"
                          r"go\s+(?:test|vet|build)|(?:npm|pnpm|yarn)(?:\s+run)?\s+(?:test|lint|build)\S*)\b")
REPEAT_KEEP = 40


def same_dir(path, root):
    if os.name == "nt":
        m = re.match(r"^/([a-zA-Z])(/.*)?$", path)
        if m:
            path = m.group(1) + ":" + (m.group(2) or "/")
    try:
        return os.path.normcase(os.path.realpath(path)) == os.path.normcase(os.path.realpath(root))
    except (OSError, ValueError):
        return False


def verify_segments(command, cfg, root=None):
    known = set()
    for spec in ((cfg or {}).get("commands") or {}).values():
        try:
            known.add(re.sub(r"\s+", " ", command_spec(spec)[0]).strip())
        except Exception:
            pass
    found = []
    for seg in re.split(r"&&|\|\||;|\n", command):
        seg = re.split(r"(?<!\|)\|(?!\|)", seg)[0]
        seg = re.sub(r"\s*\d?>&\d|\s*\d?>>?\s*\S+", "", seg)
        seg = re.sub(r"\s+", " ", seg).strip()
        if not seg:
            continue
        move = re.match(r"(?i)(?:cd|pushd|set-location|push-location|sl)\s+(.+)$", seg)
        if move:
            if not root or not same_dir(move.group(1).strip("\"'"), root):
                return []
            continue
        if re.match(r"(?i)(?:cd|pushd|popd|set-location|push-location|sl)\b", seg):
            return []
        if "gate.py" in seg or "--watch" in seg or re.search(r"\b%s=1\b" % SKIP_ENV, seg):
            continue
        if seg in known or VERIFY_WORDS.search(seg):
            found.append(seg)
    return found


def repeat_guard(inp):
    sid = current_session(inp)
    command = (inp.get("tool_input") or {}).get("command") or ""
    if not sid or not command or skipping():
        return None
    root = repo_root(inp.get("cwd") or os.getcwd())
    if not root or not os.path.isfile(config_path(root)):
        return None
    cfg = load_config(root)
    if not cfg or (cfg.get("gates") or {}).get("repeat") is False:
        return None
    segs = verify_segments(command, cfg, root)
    if not segs:
        return None
    tree = fingerprint(root)
    if not tree:
        return None
    with updating_state(root) as st:
        rec = session_rec(st, sid, inp)
        runs = rec.get("checks_ran")
        runs = runs if isinstance(runs, dict) else {}
        if all((runs.get(seg) or {}).get("tree") == tree for seg in segs):
            mins = max(0, int((time.time() - min(runs[seg].get("at", 0) for seg in segs)) / 60))
            return ("sensei: `%s` already ran in this session on this exact tree (%d min ago) and nothing has "
                    "changed since, so it would print the same result. Use that output. Change the code first, "
                    "or, for a flaky run, prefix the command with %s=1." % ("`, `".join(segs), mins, SKIP_ENV))
        now = int(time.time())
        for seg in segs:
            runs[seg] = {"tree": tree, "at": now}
        if len(runs) > REPEAT_KEEP:
            for old in sorted(runs, key=lambda k: (runs[k] or {}).get("at", 0))[:len(runs) - REPEAT_KEEP]:
                del runs[old]
        rec["checks_ran"] = runs
    return None


def cmd_pre_bash(inp):
    try:
        reason = bash_guard(inp)
    except Exception:  # the guard keeps sessions apart; it must never stand in a command's way by failing
        reason = None
    if not reason:
        try:
            reason = repeat_guard(inp)
        except Exception:
            reason = None
    if reason:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                                 "permissionDecisionReason": reason}}))
        return 0
    bash_started(inp)
    command = (inp.get("tool_input") or {}).get("command") or ""
    if "commit" not in command or not GIT_COMMIT.search(command):
        return 0
    if skipping() or re.search(r"\b%s=1\b" % SKIP_ENV, command):
        return 0
    calls = git_calls(command, inp.get("cwd") or ".")
    commit = next((c for c in reversed(calls) if c[1] == "commit"), None)
    if commit is None:
        return 0  # "git commit" in a message, an echo or a file name: this command makes no commit
    root = repo_root(commit[0])
    if not root:
        return 0
    cfg = load_config(root)
    if cfg is None:
        broken = config_broken(root)
        if broken:
            print(json.dumps({"systemMessage": "sensei: commit not checked: .sensei/config.json is %s"
                                               % broken}))
        return 0
    if (cfg.get("gates") or {}).get("commit") is False:
        return 0
    all_tracked = commit_scope(root, calls, commit)
    if all_tracked is None:
        return 0
    problems = commit_problems(root, cfg, all_tracked, current_session(inp))
    if problems:
        with updating_state(root) as st:
            bump(st, "commit_block", root, problems[0].splitlines()[0], problem_kinds(problems))
        sys.stderr.write(report(problems) + "\n")
        return 2
    return 0


def config_broken(root):
    """Why the config file that exists cannot be used, or ''."""
    if not os.path.isfile(config_path(root)):
        return ""
    cfg, problems = read_config(root)
    return problems[0] if cfg is None and problems else ""


def cmd_git_pre_commit(_args):
    if skipping():
        return 0
    root = repo_root(".")
    if not root:
        return 0
    cfg = load_config(root)
    if cfg is None:
        broken = config_broken(root)
        if broken:
            sys.stderr.write("sensei: commit not checked: .sensei/config.json is %s\n" % broken)
        return 0
    if (cfg.get("gates") or {}).get("commit") is False:
        return 0
    problems = commit_problems(root, cfg, sid=current_session())
    if problems:
        log_event(root, "commit_block", problems[0].splitlines()[0], problem_kinds(problems))
        sys.stderr.write(report(problems) + "\n")
        return 1
    return 0


def cmd_git_prepare_msg(args):
    if not args:
        return 0
    msg_file, source = args[0], (args[1] if len(args) > 1 else "")
    if source == "merge":
        return 0
    root = repo_root(".")
    if not root or not load_config(root):
        return 0
    if skipping():
        value = "skipped"
        log_event(root, "skip")
    else:
        st = load_state(root)
        if is_green(st, fingerprint(root)):
            parts = list((st.get("green") or {}).get("what") or [])
        else:
            mark = st.get("carried") or {}
            if not mark.get("diff") or time.time() - mark.get("ts", 0) > 3600 or mark["diff"] != diff_hash(root):
                return 0
            parts = list(mark.get("what") or [])
        if reviewed(root):
            parts.append("review")
        value = ",".join(parts) or "scan"
    git(root, "interpret-trailers", "--in-place", "--if-exists", "replace",
        "--trailer", "%s: %s" % (TRAILER, value), msg_file)
    return 0


# ---------------------------------------------------------------- helpers

def cmd_mark_review(args):
    root = repo_root(".")
    if not root:
        print("not a git repo", file=sys.stderr)
        return 1
    all_tracked = "--all" in args
    if not staged_diff(root, all_tracked).strip():
        print("nothing staged to mark", file=sys.stderr)
        return 1
    h = mark_reviewed(root, all_tracked)
    diff = staged_diff(root, all_tracked)
    with updating_state(root) as st:
        remember_files(st, "reviewed_files", diff, "review")
    print("review recorded for diff %s" % h)
    return 0


def cmd_expect_red(_args):
    """The fix flow's reproduction test is red on purpose: do not block this exact tree."""
    root = repo_root(".")
    if not root or not load_config(root):
        return 0
    tree = fingerprint(root)
    with updating_state(root) as st:
        turn_state(st, current_session())["expected_red"] = tree
    print("red expected for the current tree; any further edit ends it")
    return 0


def cmd_status(_args):
    root = repo_root(".")
    if not root:
        print(json.dumps({"repo": False}))
        return 0
    cfg, problems = read_config(root)
    st = load_state(root) if cfg else {}
    sid = current_session()
    card, branch = task_card(root, st, sid) if cfg else branch_card(root)
    hooks_dir = hooks_path(root)

    def ours(name):
        try:
            with open(os.path.join(hooks_dir, name), encoding="utf-8") as f:
                return TAG in f.read()
        except OSError:
            return False

    counts = {"gated": 0, "skipped": 0, "ungated": 0}
    log = git(root, "log", "--since=30.days", "--no-merges",
              "--format=%x1e%(trailers:key=" + TRAILER + ",valueonly)")
    for entry in log.split("\x1e")[1:]:
        v = entry.strip()
        counts["skipped" if v == "skipped" else "gated" if v else "ungated"] += 1

    green = st.get("green") or {}
    key = fast_test(cfg)[0] if cfg else None
    times = sorted((st.get("timings") or {}).get(key) or []) if key else []
    out = {
        "repo": True,
        "setup": bool(cfg),
        "branch": branch,
        "task_card": os.path.relpath(card, root).replace(os.sep, "/") if os.path.isfile(card) else None,
        "task_card_path": os.path.relpath(card, root).replace(os.sep, "/"),
        "unverified_files": turn_touched(st, sid),
        "last_green": datetime.datetime.fromtimestamp(green["ts"]).isoformat(timespec="minutes")
        if green.get("ts") else None,
        "unverified": (st.get("unverified") or {}).get("reason"),
        "git_hooks": {n: ours(n) for n in ("pre-commit", "prepare-commit-msg")},
        "commits_30d": counts,
        "project_map": map_check(root)["map"],
        "team_rules": len(team_rules(root)),
        "not_in_git": unshared_files(root),
    }
    if problems:
        out["config_problems"] = problems
    if times:
        out["fast_test_seconds"] = int(times[len(times) // 2])
    if st.get("gate_seconds"):
        out["gate_seconds_this_work"] = int(st["gate_seconds"])
    if green.get("leftovers"):
        out["test_leftovers"] = green["leftovers"]  # untracked files the fast test writes: .gitignore them
    if green.get("changed_by_run"):
        # files that changed while the fast test ran: commits of this tree stay without a trailer
        out["changed_during_test"] = green["changed_by_run"]
    stale = outdated_hooks(root) if cfg else []
    if stale:
        out["git_hooks_outdated"] = stale
    flaky = [e for e in read_events(root, int(time.time()) - 30 * 86400) if e.get("event") == "flaky"]
    if flaky:
        out["flaky_30d"] = len(flaky)
    others = others_work(root, st, sid) if cfg else {}
    if others:
        out["other_sessions"] = describe_others(st, others, limit=5)
    print(json.dumps(out, indent=1, ensure_ascii=False))
    return 0


def cmd_mine(args):
    """Which uncommitted files are this session's, which belong to other live sessions, and
    which nobody's edits explain (commands, generators, the user). ship stages from this."""
    root = repo_root(".")
    if not root:
        print("not a git repository", file=sys.stderr)
        return 1
    sid = current_session()
    st = load_state(root)
    owners = file_owners(st, me=sid)
    dirty = sorted(dirty_paths(root))
    groups = {}
    for p in dirty:
        groups.setdefault(owners.get(p, ""), []).append(p)
    lines = []
    if sid:
        mine = groups.pop(sid, [])
        lines.append("this session (%d): %s" % (len(mine), ", ".join(mine) or "-"))
    loose = groups.pop("", [])
    if loose:
        lines.append("not from any session's edits (%d): %s. Commands, generators or the user changed "
                     "these: include only what this work produced." % (len(loose), ", ".join(loose)))
    for owner, files in groups.items():
        rec = (st.get("sessions") or {}).get(owner) or {}
        lines.append("another session, '%s' (%d): %s. Leave these out."
                     % (session_label(rec) or "session " + owner[:8], len(files), ", ".join(files)))
    if not sid:
        lines.insert(0, "no Claude session here (CLAUDE_CODE_SESSION_ID is not set): files by session")
    print("\n".join(lines) if dirty else "no uncommitted changes")
    return 0


def cmd_claim(args):
    """Take files over from another session, on the user's word: claim <file>... | --all."""
    root = repo_root(".")
    sid = current_session()
    if not root or not sid:
        print("claim needs a Claude session in a git repository (CLAUDE_CODE_SESSION_ID is not set)",
              file=sys.stderr)
        return 64
    take_all = "--all" in args
    wanted = {os.path.relpath(os.path.realpath(a), os.path.realpath(root)).replace(os.sep, "/")
              for a in args if not a.startswith("--")}
    if not wanted and not take_all:
        print("usage: gate.py claim <file>... | --all", file=sys.stderr)
        return 64
    taken = set()
    with updating_state(root) as st:
        now = int(time.time())
        for other, rec in (st.get("sessions") or {}).items():
            if other == sid or not isinstance(rec, dict):
                continue
            files = rec.get("files") or {}
            for rel in list(files):
                if take_all or rel in wanted:
                    del files[rel]
                    taken.add(rel)
        rec = session_rec(st, sid)
        files = rec["files"] if isinstance(rec.get("files"), dict) else {}
        for rel in taken | wanted:
            files[rel] = now
        rec["files"] = files
    print("now this session's: %s" % (", ".join(sorted(taken | wanted)) or "nothing to take"))
    return 0


# ---------------------------------------------------------------- status line

def paint(text, code):
    return text if os.environ.get("NO_COLOR") else "\033[%sm%s\033[0m" % (code, text)


def card_intent(path):
    try:
        with open(path, encoding="utf-8") as f:
            for line in f:
                if line.lower().startswith("intent:"):
                    return line.split(":", 1)[1].strip()
    except OSError:
        pass
    return ""


def progress_bar(done, total, width=8):
    """'███░░░░░ 40%': the share of steps finished, in block characters that stay legible at any size."""
    pct = int(round(100.0 * done / total)) if total else 0
    filled = int(round(width * done / total)) if total else 0
    return paint("█" * filled, "36") + paint("░" * (width - filled), "2") + " %d%%" % pct


def plan_progress(sid):
    """'███░░░░░ 40% Writing the tests' from Claude Code's own task list, when it keeps one on disk:
    the share of steps finished, then the step being worked on."""
    if not sid:
        return ""
    base = os.path.join(os.path.expanduser("~"), ".claude")
    items = []
    try:
        with open(os.path.join(base, "todos", "%s-agent-%s.json" % (sid, sid)), encoding="utf-8") as f:
            items = json.load(f)
    except (OSError, ValueError):
        for d in (os.path.join(base, "tasks", sid), os.path.join(base, "tasks", "session-" + sid[:8])):
            for name in sorted(os.listdir(d), key=lambda n: (len(n), n)) if os.path.isdir(d) else []:
                try:
                    with open(os.path.join(d, name), encoding="utf-8") as f:
                        items.append(json.load(f))
                except (OSError, ValueError):
                    pass
    items = [i for i in items if isinstance(i, dict) and i.get("status") in ("pending", "in_progress", "completed")]
    if not items:
        return ""
    done = sum(1 for i in items if i["status"] == "completed")
    now = next((i for i in items if i["status"] == "in_progress"), None) or \
        next((i for i in items if i["status"] == "pending"), None)  # none marked: the next one is under way
    text = (now.get("activeForm") or now.get("subject") or now.get("content") or "") if now else ""
    return progress_bar(done, len(items)) + (" " + short(text, 30) if text else "")


def given_plan(inp):
    """The plan a host passes in: the desktop app keeps its plan list off disk, so sensei's bar
    there follows it call by call and hands it over as {"done", "total", "step"}."""
    p = inp.get("plan") if isinstance(inp, dict) else None
    try:
        done, total = int(p["done"]), int(p["total"])
    except (TypeError, KeyError, ValueError):
        return ""
    if total <= 0 or not 0 <= done <= total:
        return ""
    step = str(p.get("step") or "")
    return progress_bar(done, total) + (" " + short(step, 30) if step else "")


def status_line(inp, quiet_off=False):
    cwd = (inp.get("workspace") or {}).get("current_dir") or inp.get("cwd") or os.getcwd()
    root = repo_root(cwd)
    if not root or not os.path.isfile(config_path(root)):
        return "" if quiet_off else paint("🥋 sensei off", "2")
    cfg = load_config(root)
    if not cfg:
        return paint("🥋 sensei ⚠️ .sensei/config.json is broken: gates off", "33")
    st = load_state(root)
    sid = current_session(inp)
    # Kept short on purpose: progress first, one word on the tests, nothing about single files.
    parts = [paint("🥋 sensei", "1;36")]
    plan = plan_progress(sid) or given_plan(inp)
    if plan:
        parts.append(plan)
    else:
        intent = card_intent(task_card(root, st, sid)[0])
        if intent:
            parts.append("📋 " + short(intent, 50))
    running = [v for k, v in (st.get("running") or {}).items() if isinstance(v, dict) and pid_alive(k)]
    green = st.get("green") or {}
    if running:
        parts.append(paint("⏳ tests running", "33"))
    elif st.get("unverified"):
        parts.append(paint("⚠️ unverified", "33"))
    elif green.get("ts") and not turn_touched(st, sid):
        parts.append(paint("✅ tests green", "32"))
    now = time.time()
    others = {k for k, rec in (st.get("sessions") or {}).items()
              if k != sid and session_alive(rec, now) and rec.get("files") and now - rec.get("seen", 0) < 7200}
    if others:
        parts.append(paint("👥 +%d session%s" % (len(others), "" if len(others) == 1 else "s"), "35"))
    return " │ ".join(parts)


LAUNCHER = '''#!/usr/bin/env python3
"""sensei status line: runs the newest installed sensei's `gate.py statusline`, after the
status line that was there before sensei's, if any."""
import glob, json, os, shutil, subprocess, sys

HINT = %r
PREVIOUS = %r


%s


def version(gate):
    try:
        with open(os.path.join(os.path.dirname(os.path.dirname(gate)), ".claude-plugin", "plugin.json")) as f:
            return tuple(int(x) for x in json.load(f).get("version", "0").split(".")[:3])
    except Exception:
        return (0,)


data = sys.stdin.buffer.read()
out = []
if PREVIOUS:
    try:
        # Claude Code runs a status line command in Git Bash on Windows: the previous one was written for it.
        bash = git_bash() if os.name == "nt" else None
        p = subprocess.run([bash, "-c", PREVIOUS] if bash else PREVIOUS, shell=not bash, input=data,
                           stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=3)
        prev = p.stdout.decode("utf-8", "replace").rstrip("\\r\\n")
        if prev.strip():
            out.append(prev)
    except Exception:
        pass
cands = glob.glob(os.path.join(os.path.expanduser("~"), ".claude", "plugins", "cache", "*", "sensei", "*",
                               "hooks", "gate.py"))
if os.path.isfile(HINT):
    cands.append(HINT)
line = ""
if cands:
    try:
        args = [sys.executable, max(cands, key=version), "statusline"] + (["--quiet-off"] if PREVIOUS else [])
        p = subprocess.run(args, input=data, stdout=subprocess.PIPE, timeout=5)
        line = p.stdout.decode("utf-8", "replace").strip("\\r\\n")
    except Exception:
        line = "sensei"
elif not PREVIOUS:
    line = "sensei not found"
if line:
    out.append(line)
sep = "\\n" if out and "\\n" in out[0] else " \\u2502 "
sys.stdout.buffer.write((sep.join(out) + "\\n").encode("utf-8"))
sys.stdout.flush()
'''


def git_bash(environ=os.environ, which=shutil.which, isfile=os.path.isfile):
    """Windows: the Git Bash Claude Code runs status line commands in, or None."""
    given = environ.get("CLAUDE_CODE_GIT_BASH_PATH")
    if given and isfile(given):
        return given
    git = which("git")
    folder = os.path.dirname(git) if git else ""
    for _ in range(3):  # git.exe sits in <Git>/cmd, <Git>/bin or <Git>/mingw64/bin
        folder = os.path.dirname(folder)
        bash = os.path.join(folder, "bin", "bash.exe")
        if folder and isfile(bash):
            return bash
    return None


def status_path(path):
    """A path in the status line command. On Windows Claude Code runs that command in Git Bash,
    which eats backslashes: forward slashes there, quoted only when the path needs it."""
    if os.name == "nt":
        path = path.replace("\\", "/")
        return '"%s"' % path if re.search(r"[\s()&;|<>^'\"$`!%]", path) else path
    return shlex.quote(path)


TASK_ENV = "CLAUDE_CODE_ENABLE_TODO_TOOLS"  # without it the terminal CLI has no task list to show


# Claude Code reruns the status line after each new message; between them, a long test run or a quiet
# session, it waits. This many seconds keeps the line current then too (a run costs about 0.1 s).
STATUS_REFRESH = 5
# What an installed status line has. Bump it when an install needs something new: the next session
# start brings an older install up to it once (upgrade_statusline).
STATUSLINE_VERSION = 2


def launcher_text(previous):
    return LAUNCHER % (os.path.abspath(__file__), previous or "", inspect.getsource(git_bash))


def write_text(path, text):
    """Write a file whole or not at all: Claude Code may read it at any moment."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = "%s.%d.tmp" % (path, os.getpid())
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(tmp, path)


def write_settings(path, settings):
    write_text(path, json.dumps(settings, indent=2, ensure_ascii=False) + "\n")


def install_statusline(remove=False, combine=False):
    """Claude Code's status line (terminal): sensei's line, through a launcher in ~/.claude/sensei
    that finds the newest installed sensei, so plugin updates do not break it. A status line the
    user already has is never replaced: `combine` shows sensei's line after it, and remove puts
    it back as it was. The plan bar needs Claude Code's task list, off by default in the terminal:
    install turns it on (env CLAUDE_CODE_ENABLE_TODO_TOOLS) unless the user set it, and remove
    takes back only what install added. The line is rerun every STATUS_REFRESH seconds, or as
    often as the user's own line asked."""
    home = os.environ.get("SENSEI_HOME") or os.path.join(os.path.expanduser("~"), ".claude", "sensei")
    launcher = os.path.join(home, "statusline.py")
    saved = os.path.join(home, "statusline-previous.json")
    env_mark = os.path.join(home, "statusline-env.json")
    path = os.path.join(os.path.expanduser("~"), ".claude", "settings.json")
    try:
        with open(path, encoding="utf-8") as f:
            settings = json.load(f)
    except FileNotFoundError:
        settings = {}
    except (OSError, ValueError) as e:
        print("%s does not parse (%s): not changed" % (path, e), file=sys.stderr)
        return 1
    if not isinstance(settings, dict):
        print("%s is not a JSON object: not changed" % path, file=sys.stderr)
        return 1
    current = settings.get("statusLine")
    ours = isinstance(current, dict) and \
        launcher.replace("\\", "/") in str(current.get("command", "")).replace("\\", "/")
    try:
        with open(saved, encoding="utf-8") as f:
            previous = json.load(f).get("previous")
    except (OSError, ValueError, AttributeError):
        previous = None
    if not isinstance(previous, dict) or not ours:
        previous = None  # a saved line counts only while sensei's launcher is the one in use
    command = "%s %s" % (status_path(sys.executable), status_path(launcher))
    env = settings.get("env")
    task_list_on = False
    if remove:
        took_env = os.path.exists(env_mark) and isinstance(env, dict) and env.get(TASK_ENV) == "1"
        if took_env:
            del env[TASK_ENV]
            if not env:
                del settings["env"]
        if not ours and not took_env:
            print("sensei's status line is not installed")
            return 0
        if ours and previous:
            settings["statusLine"] = previous
        elif ours:
            del settings["statusLine"]
    elif current and not ours:
        if not combine:
            print("A status line is already set (%s); sensei left it alone. `%s statusline --install "
                  "--combine` shows sensei's part after it; `statusline --remove` puts yours back as it was."
                  % (current.get("command") if isinstance(current, dict) else current,
                     quote_arg(os.path.abspath(__file__))))
            return 3
        if not (isinstance(current, dict) and current.get("command")):
            print("The status line in %s is not a command: not changed" % path, file=sys.stderr)
            return 1
        previous = current
    if not remove:
        write_text(launcher, launcher_text((previous or {}).get("command")))
        write_text(os.path.join(home, "statusline-version"), "%d\n" % STATUSLINE_VERSION)
        if previous:
            with open(saved, "w", encoding="utf-8") as f:
                json.dump({"previous": previous}, f, indent=1)
        elif os.path.exists(saved):
            os.remove(saved)
        theirs = (previous or {}).get("refreshInterval")
        if not (isinstance(theirs, int) and not isinstance(theirs, bool) and theirs >= 1):
            theirs = STATUS_REFRESH
        settings["statusLine"] = {"type": "command", "command": command,
                                  "padding": (previous or {}).get("padding", 0),
                                  "refreshInterval": min(theirs, STATUS_REFRESH)}
        if env is None:
            env = settings["env"] = {}
        if isinstance(env, dict) and TASK_ENV not in env:
            env[TASK_ENV] = "1"
            task_list_on = True
    write_settings(path, settings)
    if remove:
        for mark in (saved, env_mark, os.path.join(home, "statusline-version")):
            if os.path.exists(mark):
                os.remove(mark)
        print("sensei status line removed%s" % (": yours is back" if previous else ""))
    else:
        if task_list_on:
            with open(env_mark, "w", encoding="utf-8") as f:
                json.dump({"added": [TASK_ENV]}, f)
        print("sensei status line installed%s%s: restart Claude Code to see it"
              % (", after yours" if previous else "",
                 "; Claude Code's task list turned on (env %s=1), the plan bar needs it" % TASK_ENV
                 if task_list_on else ""))
    return 0


def upgrade_statusline():
    """Session start: a status line an older sensei installed gets what this version adds, once:
    the launcher, a refreshInterval (unless one is set) and, on Windows, forward slashes. A status
    line that isn't sensei's is left alone. Returns a note for the person, or ""."""
    home = os.environ.get("SENSEI_HOME") or os.path.join(os.path.expanduser("~"), ".claude", "sensei")
    launcher = os.path.join(home, "statusline.py")
    mark = os.path.join(home, "statusline-version")
    try:
        with open(mark, encoding="utf-8") as f:
            if int(f.read().strip() or "0") >= STATUSLINE_VERSION:
                return ""
    except (OSError, ValueError):
        pass
    if not os.path.isfile(launcher):
        return ""  # never installed here
    path = os.path.join(os.path.expanduser("~"), ".claude", "settings.json")
    try:
        with open(path, encoding="utf-8") as f:
            settings = json.load(f)
    except (OSError, ValueError):
        return ""  # unreadable right now: the next session tries again
    current = settings.get("statusLine") if isinstance(settings, dict) else None
    command = str(current.get("command", "")) if isinstance(current, dict) else ""
    added = []
    if launcher.replace("\\", "/") in command.replace("\\", "/"):
        try:
            with open(os.path.join(home, "statusline-previous.json"), encoding="utf-8") as f:
                previous = (json.load(f).get("previous") or {}).get("command")
        except (OSError, ValueError, AttributeError):
            previous = None
        write_text(launcher, launcher_text(previous))
        if "refreshInterval" not in current:
            current["refreshInterval"] = STATUS_REFRESH
            added.append("it refreshes every %d s while Claude works" % STATUS_REFRESH)
        if os.name == "nt" and "\\" in command:
            current["command"] = command.replace("\\", "/")
            added.append("it runs on Windows")
        if added:
            write_settings(path, settings)
    write_text(mark, "%d\n" % STATUSLINE_VERSION)
    return "🥋 sensei status line updated: %s" % " and ".join(added) if added else ""


def cmd_statusline(args):
    """Claude Code statusLine command: one line for the person. Runs often, so it reads state
    only: no tests, no fingerprint. --install / --remove change ~/.claude/settings.json;
    with --focus they turn focus view on or off as well."""
    if "--install" in args or "--remove" in args:
        code = install_statusline(remove="--remove" in args, combine="--combine" in args)
        if "--focus" in args:
            code = install_focus(remove="--remove" in args) or code
        return code
    try:
        line = status_line(read_stdin_json(), quiet_off="--quiet-off" in args)
    except Exception:
        line = "🥋 sensei"
    print(line)
    return 0


FOCUS_SETTINGS = (("viewMode", "focus"), ("tui", "fullscreen"))  # focus view needs the fullscreen renderer
VSCODE_FOCUS = "claudeCode.focusView"
VSCODE_FOCUS_LINE = re.compile(r'\r?\n[ \t]*"claudeCode\.focusView"[ \t]*:[ \t]*true[ \t]*,?')


def vscode_settings_files():
    """VS Code's user settings.json, stable and Insiders, wherever VS Code keeps one on this
    machine: %APPDATA% on Windows, ~/Library/Application Support on macOS, ~/.config on Linux."""
    home = os.path.expanduser("~")
    bases = [os.environ.get("APPDATA") or "", os.path.join(home, "Library", "Application Support"),
             os.environ.get("XDG_CONFIG_HOME") or os.path.join(home, ".config")]
    found = []
    for base in bases:
        for app in ("Code", "Code - Insiders"):
            d = os.path.join(base, app, "User")
            f = os.path.join(d, "settings.json")
            if base and os.path.isdir(d) and f not in found:
                found.append(f)
    return found


def jsonc_without_comments(text):
    """JSONC with its comments blanked, same length and line breaks, strings untouched: a key
    or a brace found in it sits at the same place in the text."""
    out, i, n = [], 0, len(text)
    while i < n:
        c = text[i]
        if c == '"':
            j = i + 1
            while j < n and text[j] != '"':
                j += 2 if text[j] == "\\" else 1
            j = min(j + 1, n)
            out.append(text[i:j])
            i = j
        elif text.startswith("//", i):
            j = text.find("\n", i)
            j = n if j < 0 else j
            out.append(" " * (j - i))
            i = j
        elif text.startswith("/*", i):
            j = text.find("*/", i + 2)
            j = n if j < 0 else j + 2
            out.append(re.sub(r"[^\r\n]", " ", text[i:j]))
            i = j
        else:
            out.append(c)
            i += 1
    return "".join(out)


def vscode_focus(path, remove=False, created=False):
    """VS Code's Claude Code focus view in one settings.json, a JSONC file: one line added right
    after the opening brace, so comments, layout and line endings stay as the person had them.
    Returns "added", "created", "on" (set already), "kept" (the person turned it off),
    "removed" or ""."""
    try:
        with open(path, encoding="utf-8", newline="") as f:
            text = f.read()
    except FileNotFoundError:
        if remove:
            return ""
        with open(path, "w", encoding="utf-8") as f:
            f.write('{\n    "%s": true\n}\n' % VSCODE_FOCUS)
        return "created"
    except (OSError, UnicodeDecodeError):
        return ""
    code = jsonc_without_comments(text)
    if remove:
        m = VSCODE_FOCUS_LINE.search(code)
        if not m:
            return ""
        text = text[:m.start()] + text[m.end():]
        if created and re.fullmatch(r"\ufeff?\s*\{\s*\}\s*", jsonc_without_comments(text)):
            os.remove(path)
            return "removed"
    else:
        m = re.search(r'"%s"\s*:\s*(\w+)' % re.escape(VSCODE_FOCUS), code)
        if m:
            return "on" if m.group(1) == "true" else "kept"
        at = code.find("{")
        if at < 0:
            return ""
        rest = text[at + 1:]
        members = not code[at + 1:].lstrip().startswith("}")
        nl = "\r\n" if "\r\n" in text else "\n"
        m = re.search(r"\n([ \t]+)\S", text[at:])
        line = '%s%s"%s": true%s' % (nl, m.group(1) if m else "    ", VSCODE_FOCUS, "," if members else "")
        text = text[:at + 1] + line + (rest if members else nl + rest.lstrip(" \t\r\n"))
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    return "removed" if remove else "added"


def install_focus(remove=False):
    """Claude Code's focus view, for people who follow the work in the status line rather than
    in code: the prompt, one line per tool call with its +/- counts, and the answer. Sets
    `viewMode` and the fullscreen renderer focus view needs (`tui`) in ~/.claude/settings.json,
    and `claudeCode.focusView` in VS Code's settings. A value the person set stays; remove takes
    back only what install added."""
    home = os.environ.get("SENSEI_HOME") or os.path.join(os.path.expanduser("~"), ".claude", "sensei")
    mark = os.path.join(home, "focus.json")
    path = os.path.join(os.path.expanduser("~"), ".claude", "settings.json")
    try:
        with open(mark, encoding="utf-8") as f:
            done = json.load(f)
    except (OSError, ValueError):
        done = {}
    if not isinstance(done, dict):
        done = {}
    added, editors = list(done.get("settings") or []), dict(done.get("vscode") or {})
    try:
        with open(path, encoding="utf-8") as f:
            settings = json.load(f)
    except FileNotFoundError:
        settings = {}
    except (OSError, ValueError) as e:
        print("%s does not parse (%s): not changed" % (path, e), file=sys.stderr)
        return 1
    if not isinstance(settings, dict):
        print("%s is not a JSON object: not changed" % path, file=sys.stderr)
        return 1
    kept, changed = [], False
    for key, value in FOCUS_SETTINGS:
        if remove:
            if key in added and settings.get(key) == value:
                del settings[key]
                changed = True
        elif key not in settings:
            settings[key] = value
            added.append(key)
            changed = True
        elif settings[key] != value:
            kept.append("%s is %s" % (key, json.dumps(settings[key], ensure_ascii=False)))
    if changed:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = "%s.%d.tmp" % (path, os.getpid())
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(settings, f, indent=2, ensure_ascii=False)
            f.write("\n")
        os.replace(tmp, path)
    vscode_on = reload = False
    for f in (list(editors) if remove else vscode_settings_files()):
        how = vscode_focus(f, remove=remove, created=editors.get(f) == "created")
        if how in ("added", "created"):
            editors[f] = how
            vscode_on = reload = True
        elif how == "on":
            vscode_on = True
        elif how == "kept":
            kept.append("VS Code's %s is off" % VSCODE_FOCUS)
    if remove:
        if os.path.exists(mark):
            os.remove(mark)
        print("sensei focus view taken back%s" % ("" if added or editors else ": nothing of sensei's was set"))
        return 0
    if added or editors:
        os.makedirs(home, exist_ok=True)
        with open(mark, "w", encoding="utf-8") as f:
            json.dump({"settings": added, "vscode": editors}, f, indent=1)
    print("sensei focus view on: your prompt, one line per tool call with its +/- counts, and the answer, "
          "no code%s. Restart Claude Code%s to see it; /focus shows the steps again, `%s focus --remove` "
          "takes it back.%s"
          % ("; in VS Code too" if vscode_on else "", " and reload VS Code" if reload else "",
             quote_arg(os.path.abspath(__file__)),
             (" Left as you set them: %s (focus view needs viewMode \"focus\", tui \"fullscreen\" and, in "
              "VS Code, %s true)." % ("; ".join(kept), VSCODE_FOCUS)) if kept else ""))
    return 0


def cmd_focus(args):
    """Claude Code's focus view, no code in the transcript: --install / --remove."""
    if "--install" not in args and "--remove" not in args:
        print("usage: gate.py focus --install | --remove", file=sys.stderr)
        return 2
    return install_focus(remove="--remove" in args)


def hooks_path(root):
    d = git(root, "rev-parse", "--git-path", "hooks").strip()
    return d if os.path.isabs(d) else os.path.join(root, d)


HOOK_BLOCK = re.compile(r"%s start\n(.*?)%s end\n" % (TAG, TAG), re.S)
HOOK_BLOCK_WS = re.compile(r"\n*%s start\n.*?%s end\n" % (TAG, TAG), re.S)


def hook_bodies():
    """The sensei part of the git hooks. It fails open: with no python3 3.8+ or no gate.py
    (sensei uninstalled) the commit goes through, ungated, with one line on stderr."""
    me = os.path.realpath(__file__)
    # $SENSEI_GATE first (tests, dev), then the newest installed sensei so plugin updates reach
    # the git hooks, then the path this was installed from.
    find = ('g="${SENSEI_GATE:-}"; [ -f "$g" ] || '
            'g=$(ls -d "$HOME"/.claude/plugins/cache/*/sensei/*/hooks/gate.py 2>/dev/null | sort -V | tail -n1); '
            '[ -f "$g" ] || g=%s\n'
            'py=python3; command -v python3 >/dev/null 2>&1 || { py=python; '
            '"$py" -c "import sys; sys.exit(sys.version_info < (3, 8))" >/dev/null 2>&1 || py=; }\n'
            % shlex.quote(me))
    return {
        "pre-commit": find + 'if [ -f "$g" ] && [ -n "$py" ]; then "$py" "$g" git-pre-commit || exit 1; '
                             'else echo "sensei: no python3 or gate.py, commit not checked" >&2; fi\n',
        "prepare-commit-msg": find + 'if [ -f "$g" ] && [ -n "$py" ]; then "$py" "$g" git-prepare-msg "$@"; fi\n',
    }


def hooks_tracked(root, hooks_dir):
    """A hooks folder committed to the repo (core.hooksPath) is the team's: never rewritten silently."""
    rel = os.path.relpath(os.path.realpath(hooks_dir), os.path.realpath(root))
    return not rel.startswith("..") and bool(git(root, "ls-files", "--", rel).strip())


def install_hooks(root, mode="install"):
    """mode: install (new hooks only, report foreign ones), append (add to foreign hooks),
    repair (session start: add missing and update outdated sensei blocks, nothing else),
    remove (take the sensei blocks out)."""
    hooks_dir = hooks_path(root)
    res = {"dir": hooks_dir, "created": [], "updated": [], "removed": [], "conflicts": []}
    if mode != "remove":
        os.makedirs(hooks_dir, exist_ok=True)
    shared = mode == "repair" and hooks_tracked(root, hooks_dir)
    for name, body in hook_bodies().items():
        path = os.path.join(hooks_dir, name)
        block = "%s start\n%s%s end\n" % (TAG, body, TAG)
        try:
            with open(path, encoding="utf-8") as f:
                old = f.read()
        except OSError:
            old = None
        if mode == "remove":
            if old is not None and TAG in old:
                new = HOOK_BLOCK_WS.sub("\n", old).rstrip("\n") + "\n"
                if new.strip() in ("", "#!/bin/sh"):
                    os.remove(path)
                else:
                    with open(path, "w", encoding="utf-8") as f:
                        f.write(new)
                res["removed"].append(name)
            continue
        if old is None:
            new, kind = "#!/bin/sh\n" + block, "created"
        elif TAG in old:
            new, kind = HOOK_BLOCK.sub(lambda _: block, old, count=1), "updated"
            if new == old:
                continue
        elif mode == "append":
            new, kind = old.rstrip("\n") + "\n\n" + block, "created"
        else:
            res["conflicts"].append(path)
            continue
        if shared:
            continue
        with open(path, "w", encoding="utf-8") as f:
            f.write(new)
        os.chmod(path, 0o755)
        res[kind].append(name)
    return res


def repair_git_hooks(root, cfg):
    if (cfg.get("gates") or {}).get("commit") is False:
        return ""
    try:
        res = install_hooks(root, mode="repair")
    except OSError:
        return ""
    notes = []
    if res["created"]:
        notes.append("[sensei] Missing git hooks reinstalled: %s." % ", ".join(res["created"]))
    if res["conflicts"]:
        notes.append("[sensei] git hooks without sensei: %s. Tell the user once: `gate.py "
                     "install-git-hooks --append` adds the gate to them."
                     % ", ".join(os.path.basename(c) for c in res["conflicts"]))
    return " ".join(notes)


def outdated_hooks(root):
    """sensei blocks in the git hooks that differ from what this version writes."""
    out = []
    for name, body in hook_bodies().items():
        try:
            with open(os.path.join(hooks_path(root), name), encoding="utf-8") as f:
                old = f.read()
        except OSError:
            continue
        m = HOOK_BLOCK.search(old)
        if m and m.group(1) != body:
            out.append(name)
    return out


def cmd_install_git_hooks(args):
    root = repo_root(".")
    if not root:
        print("not a git repo", file=sys.stderr)
        return 1
    if "--remove" in args:
        res = install_hooks(root, mode="remove")
        print("removed sensei from: %s" % (", ".join(res["removed"]) or "nothing (no sensei hooks)"))
        return 0
    res = install_hooks(root, mode="append" if "--append" in args else "install")
    if res["conflicts"]:
        print("existing hooks not touched (rerun with --append to add sensei to them): "
              + ", ".join(res["conflicts"]))
        return 3
    with updating_state(main_root(root)) as st:
        st.setdefault("hooks_installed", int(time.time()))
    print("installed in %s" % res["dir"])
    return 0


def cmd_detect(_args):
    """Best guess of repo commands. The setup skill confirms them with the user."""
    root = repo_root(".") or os.getcwd()
    found = {"stack": [], "commands": {}, "checks": [], "notes": []}
    ls = set(git(root, "ls-files").splitlines())

    def has(pattern):
        return [p for p in ls if fnmatch.fnmatch(p, pattern)]

    pkgs = sorted(has("package.json") + has("*/package.json") + has("*/*/package.json"))
    pkgs = [p for p in pkgs if "node_modules" not in p]
    for pkg in pkgs[:6]:
        try:
            with open(os.path.join(root, pkg), encoding="utf-8") as f:
                meta = json.load(f)
        except (OSError, ValueError):
            continue
        scripts = meta.get("scripts") or {}
        deps = {**(meta.get("dependencies") or {}), **(meta.get("devDependencies") or {})}
        sub = os.path.dirname(pkg)
        pm = "pnpm" if os.path.exists(os.path.join(root, sub, "pnpm-lock.yaml")) else \
            "yarn" if os.path.exists(os.path.join(root, sub, "yarn.lock")) else "npm"
        found["stack"].append("node:%s" % (sub or "."))
        found["notes"].append("%s scripts: %s" % (pkg, ", ".join(sorted(scripts))))
        prefix = "web_" if sub else ""
        for key, names in (("test", ["test:unit", "test"]), ("lint", ["lint"]),
                           ("build", ["typecheck", "build"]), ("dev", ["dev", "start"])):
            for n in names:
                if n in scripts:
                    spec = "%s run %s" % (pm, n) if not (pm == "npm" and n == "test") else "npm test"
                    found["commands"].setdefault(prefix + key, {"run": spec, "cwd": sub} if sub else spec)
                    break
        runner = "vitest run" if "vitest" in deps else "jest" if "jest" in deps else None
        if runner:
            spec = "npx --no-install %s {files}" % runner
            found["commands"].setdefault(prefix + "test_files", {"run": spec, "cwd": sub} if sub else spec)
        scope = (sub + "/") if sub else ""
        globs = "%s*.ts,%s*.tsx" % (scope, scope)
        check = {"glob": globs, "cwd": sub} if sub else {"glob": globs}
        if "eslint" in deps:
            found["checks"].append({**check, "run": "npx --no-install eslint {file}"})
        elif has(os.path.join(sub, "tsconfig*.json") if sub else "tsconfig*.json"):
            found["checks"].append({**check, "run": "npx --no-install tsc --noEmit -p ."})

    slns = has("*.sln") + has("*.slnx") + has("*/*.sln")
    if slns or has("*.csproj") or has("*/*.csproj") or has("*/*/*.csproj"):
        target = slns[0] if slns else ""
        found["stack"].append(".net")
        found["commands"].setdefault("build", ("dotnet build %s" % target).strip())
        found["commands"].setdefault("test", ("dotnet test %s" % target).strip())
        found["commands"].setdefault("test_files", ("dotnet test %s --filter \"{names}\"" % target).replace("  ", " "))
        found["notes"].append("no per-file .cs check: dotnet format loads the whole solution (slow); "
                              "the fast test's build catches compile errors")
        found["notes"].append("if the app runs while you work (IDE debug), add --artifacts-path artifacts/sensei "
                              "to the build and test commands: builds then never hit its locked bin/ files")
    if "pyproject.toml" in ls or "setup.py" in ls:
        found["stack"].append("python")
        found["commands"].setdefault("test", "python3 -m pytest -q")
        found["commands"].setdefault("test_files", "python3 -m pytest -q {files}")
        found["checks"].append({"glob": "*.py", "run": "python3 -m py_compile {file}"})
    if "go.mod" in ls:
        found["stack"].append("go")
        found["commands"].setdefault("test", "go test ./...")
        found["commands"].setdefault("test_files", "go test {dirs}")
        found["checks"].append({"glob": "*.go", "run": "gofmt -l {file} | (! grep .)"})
    if "Cargo.toml" in ls:
        found["stack"].append("rust")
        found["commands"].setdefault("test", "cargo test")
    if "Makefile" in ls:
        found["notes"].append("Makefile present; check its targets")
    print(json.dumps(found, indent=1))
    return 0


def tokens_since(transcript, since):
    """Sum model usage in the transcript after `since` (epoch seconds)."""
    tot = {"input": 0, "cache_read": 0, "cache_write": 0, "output": 0}
    seen = set()
    try:
        f = open(transcript, encoding="utf-8")
    except (OSError, TypeError):
        return None
    with f:
        for line in f:
            if '"usage"' not in line:
                continue
            try:
                d = json.loads(line)
            except ValueError:
                continue
            msg = d.get("message") or {}
            u = msg.get("usage")
            if not u or msg.get("id") in seen:
                continue
            ts = d.get("timestamp", "")
            try:
                when = datetime.datetime.fromisoformat(ts.replace("Z", "+00:00")).timestamp()
            except ValueError:
                continue
            if since and when < since:
                continue
            seen.add(msg.get("id"))
            tot["input"] += u.get("input_tokens", 0) or 0
            tot["cache_read"] += u.get("cache_read_input_tokens", 0) or 0
            tot["cache_write"] += u.get("cache_creation_input_tokens", 0) or 0
            tot["output"] += u.get("output_tokens", 0) or 0
    total = sum(tot.values())
    tot["total"] = total
    tot["cache_hit"] = round(tot["cache_read"] / total, 2) if total else 0
    return tot


def size_class(lines, files, cfg, paths):
    if (lines > int(cfg.get("review_threshold_lines", 150))
            or any(matches(p, cfg.get("shared_paths", [])) for p in paths)):
        return "large"
    if files <= 1 and lines <= 30:
        return "small"
    return "medium"


def context_facts(root, st):
    """Did this work start from a context selection, and how many reads stayed inside it?"""
    ctx = st.get("ctx") or {}
    reads = reads_since(st.get("transcript"), st.get("task_start"), root)
    sel = set(ctx.get("selected") or [])
    out = {"used": bool(ctx.get("calls")), "selected": len(sel)}
    if ctx.get("repo_bytes"):
        out["selected_share"] = round(ctx.get("selected_bytes", 0) / ctx["repo_bytes"], 3)
    if reads is not None:
        out["reads"] = len(reads)
        out["reads_outside_selection"] = len([r for r in reads if sel and r not in sel])
        out["rereads"] = len(reads) - len(set(reads))
    return out


def cmd_retro(args):
    """Facts for the retro, from state, git and the transcript. No model work here."""
    root = repo_root(".")
    cfg = load_config(root) if root else None
    if not cfg:
        print(json.dumps({"setup": False}))
        return 0
    if str(cfg.get("retro", "on")).lower() == "off":
        print(json.dumps({"retro": "off"}))
        return 0
    st = load_state(root)
    ref = args[args.index("--ref") + 1] if "--ref" in args else "HEAD"
    base = args[args.index("--base") + 1] if "--base" in args else ref + "~1"
    paths, lines = [], 0
    for line in git(root, "diff", "--numstat", base, ref).splitlines():
        parts = line.split("\t")
        if len(parts) == 3:
            paths.append(parts[2])
            lines += sum(int(x) for x in parts[:2] if x.isdigit())
    trailer = git(root, "log", "-1", "--format=%(trailers:key=" + TRAILER + ",valueonly)", ref).strip()
    card, branch = branch_card(root)
    events = st.get("events") or {}
    tokens = tokens_since(st.get("transcript"), st.get("task_start"))
    facts = {
        "branch": branch,
        "task_card": open(card, encoding="utf-8").read().strip() if os.path.isfile(card) else None,
        "size": size_class(lines, len(paths), cfg, paths),
        "changed": {"files": len(paths), "lines": lines},
        "verified": trailer or "ungated",
        "gate_events": events,
        "gate_seconds": int(st.get("gate_seconds") or 0),
        "tokens": tokens,
        "context": context_facts(root, st),
        "project_map": map_check(root),
    }
    clean = (trailer and trailer != "skipped" and "test" in trailer
             and not events.get("unverified") and not events.get("commit_block"))
    facts["clean"] = bool(clean)

    if "--log" in args:
        logged_key = "%s %s" % (git(root, "rev-parse", ref).strip(), base)
        i = args.index("--log")
        lesson = args[i + 1] if i + 1 < len(args) else ""
        kind = args[args.index("--type") + 1] if "--type" in args else "change"
        home = os.environ.get("SENSEI_HOME") or os.path.join(os.path.expanduser("~"), ".claude", "sensei")
        row = " | ".join([
            # The main worktree's name: metrics count work done in linked worktrees too.
            datetime.date.today().isoformat(), os.path.basename(main_root(root)), kind, facts["size"],
            facts["verified"], str((tokens or {}).get("total", "?")),
            lesson.replace("\n", " ").replace("|", "/").strip() or "clean",
            "ctx" if facts["context"]["used"] else "noctx",
        ])
        with updating_state(root) as st:
            if st.get("retro_logged") == logged_key:
                print("already logged for %s" % ref)
                return 0
            os.makedirs(home, exist_ok=True)
            with open(os.path.join(home, "journal.md"), "a", encoding="utf-8") as f:
                f.write(row + "\n")
            for key in ("events", "task_start", "blocks", "ctx", "ctx_seen", "gate_seconds"):
                st.pop(key, None)
            st["retro_logged"] = logged_key
        print(row)
        return 0
    print(json.dumps(facts, indent=1, ensure_ascii=False))
    return 0


def read_events(root, since):
    path = os.path.join(main_root(root), ".sensei", "state", "events.jsonl")
    out = []
    try:
        with open(path, encoding="utf-8") as f:
            for line in f:
                try:
                    e = json.loads(line)
                except ValueError:
                    continue
                if e.get("ts", 0) >= since:
                    out.append(e)
    except OSError:
        pass
    return out


def cmd_fp(args):
    """Mark the latest gate block as a false positive, with a reason."""
    root = repo_root(".")
    if not root or not load_config(root):
        print("sensei is not set up here", file=sys.stderr)
        return 1
    blocks = [e for e in read_events(root, 0)
              if e["event"] in ("commit_block", "stop_block", "agent_block", "edit_red")]
    if not blocks:
        print("no gate block to mark", file=sys.stderr)
        return 1
    last = blocks[-1]
    log_event(root, "fp", " ".join(args) or "no reason given", [str(last["ts"])] + last.get("kinds", []))
    print("marked as false positive: %s %s" % (last["event"], last.get("detail", "")[:80]))
    return 0


def cmd_report(args):
    """Dogfood report: is the gate doing its job, and how often is it wrong?"""
    root = repo_root(".")
    if not root or not load_config(root):
        print(json.dumps({"setup": False}))
        return 0
    days = int(args[args.index("--days") + 1]) if "--days" in args else 7
    since = int(time.time()) - days * 86400
    # Commits from before the git hooks existed say nothing about the gates.
    since = max(since, load_state(main_root(root)).get("hooks_installed", 0))
    events = read_events(root, since)

    def count(name):
        return sum(1 for e in events if e["event"] == name)

    kinds = {}
    for e in events:
        if e["event"] == "commit_block":
            for k in e.get("kinds", []):
                kinds[k] = kinds.get(k, 0) + 1

    commits = {"gated": 0, "skipped": 0, "ungated": 0}
    log = git(root, "log", "--all", "--since=@%d" % since, "--no-merges",
              "--format=%x1e%h %(trailers:key=" + TRAILER + ",valueonly)")
    ungated = []
    for entry in log.split("\x1e")[1:]:
        sha, _, v = entry.strip().partition(" ")
        v = v.strip()
        key = "skipped" if v == "skipped" else "gated" if v else "ungated"
        commits[key] += 1
        if key == "ungated":
            ungated.append(sha)

    fps = [e for e in events if e["event"] == "fp"]
    blocks = count("commit_block") + count("stop_block") + count("agent_block") + count("edit_red")
    criteria = {
        "no unverified commits": commits["ungated"] == 0 and commits["skipped"] == 0,
        "false positives <= 1/week": len(fps) <= max(1, days // 7),
    }
    print(json.dumps({
        "days": days,
        "since": datetime.datetime.fromtimestamp(since).isoformat(timespec="minutes"),
        "commits": commits,
        "ungated_commits": ungated[:10],
        "blocks": {"commit": count("commit_block"), "stop": count("stop_block"),
                   "agent": count("agent_block"), "edit": count("edit_red")},
        "commit_block_kinds": kinds,
        "unverified_turns": count("unverified"),
        "skips": count("skip"),
        "flaky_tests": count("flaky"),  # a tree that went red, then green with no change
        "false_positives": [{"detail": e.get("detail"), "kinds": e.get("kinds", [])[1:]} for e in fps],
        "false_positive_rate": round(len(fps) / blocks, 2) if blocks else 0,
        "criteria": criteria,
    }, indent=1, ensure_ascii=False))
    return 0


DEFECTS_FILE = os.path.join(".sensei", "defects.md")


def commit_class(root, sha):
    """(gated | skipped | ungated, trailer value) of a commit: did a gate see it?"""
    v = git(root, "log", "-1", "--format=%(trailers:key=" + TRAILER + ",valueonly)", sha).strip()
    return ("skipped" if v == "skipped" else "gated" if v else "ungated"), v


def blame_shas(root, rel, start, end, rev=None):
    """Commits behind lines start..end: of the working tree file, or of `rev`'s. All zeros = uncommitted."""
    out = git(root, "blame", "-L", "%d,%d" % (start, end), "--porcelain", *([rev] if rev else []), "--", rel)
    return list(dict.fromkeys(re.findall(r"^([0-9a-f]{40}) \d+ \d+", out, re.M)))


def parse_at(root, target):
    """`file:line` or `file:start-end` -> (repo-relative path, start, end), or None."""
    m = re.match(r"^(.+?):(\d+)(?:-(\d+))?$", target or "")
    if not m:
        return None
    rel = os.path.relpath(os.path.realpath(m.group(1)), os.path.realpath(root)).replace(os.sep, "/")
    start = int(m.group(2))
    return rel, start, max(start, int(m.group(3) or start))


def cmd_origin(args):
    """Which commits wrote these lines, and did a gate see them? For the fix flow's root cause."""
    root = repo_root(".")
    at = parse_at(root, next((a for a in args if not a.startswith("-")), "")) if root else None
    if not at:
        print("usage: gate.py origin <file>:<line>[-<line>]", file=sys.stderr)
        return 64
    shas = blame_shas(root, *at)
    if not shas:
        print("no history for %s:%d-%d (untracked file, or past its end)" % at)
        return 1
    for sha in shas:
        if not sha.strip("0"):
            print("uncommitted  (the lines are new in the working tree)")
            continue
        cls, value = commit_class(root, sha)
        info = git(root, "log", "-1", "--format=%h %ad %s", "--date=short", sha).strip()
        print("%s  [%s%s]" % (info, cls, ": " + value if cls == "gated" else ""))
    return 0


def _positional(args, with_value):
    out, i = [], 0
    while i < len(args):
        if args[i] in with_value:
            i += 2
            continue
        if not args[i].startswith("--"):
            out.append(args[i])
        i += 1
    return out


def cmd_defect(args):
    """Record an escaped bug in .sensei/defects.md, newest first, with the introducing commit
    classified from its trailer, so `metrics` can count escapes past the gates."""
    root = repo_root(".")
    opts = ("--at", "--introduced", "--missed-by", "--test", "--guard")
    symptom = re.sub(r"\s+", " ", " ".join(_positional(args, opts))).strip()
    if not root or not symptom or not (_opt(args, "--at") or _opt(args, "--introduced")):
        print('usage: gate.py defect "<symptom>" (--at <file>:<line> | --introduced <sha>) '
              '[--missed-by "<layer>"] [--test "<name>"] [--guard "<kind>: <where>"]', file=sys.stderr)
        return 64
    sha = _opt(args, "--introduced")
    if not sha:
        # The fix is not committed yet: the bug lives in HEAD's version of the lines.
        at = parse_at(root, _opt(args, "--at"))
        shas = [s for s in (blame_shas(root, *at, rev="HEAD") if at else []) if s.strip("0")]
        sha = shas[0] if shas else ""
    full = git(root, "rev-parse", "--verify", "--quiet", (sha or "") + "^{commit}").strip() if sha else ""
    if not full:
        print("no commit found for %s" % (sha or _opt(args, "--at")), file=sys.stderr)
        return 1
    cls, value = commit_class(root, full)
    missed = _opt(args, "--missed-by") or {"skipped": "gate skipped", "ungated": "ungated commit"}.get(
        cls, "no test for this case")
    entry = [
        "## %s: %s" % (datetime.date.today().isoformat(), symptom),
        "- Introduced: %s (%s)" % (full[:7], cls + (": " + value if cls == "gated" else "")),
        "- Missed by: %s" % missed,
        "- Regression test: %s" % (_opt(args, "--test") or "none yet"),
        "- Guard: %s" % (_opt(args, "--guard") or "none"),
    ]
    path = os.path.join(config_root(root), DEFECTS_FILE)
    try:
        with open(path, encoding="utf-8") as f:
            body = f.read()
    except OSError:
        body = "# Defects\n\nEscaped bugs, newest first: where they came from and the guard added.\n"
    first = re.search(r"^## ", body, re.M)
    head, rest = (body[:first.start()], body[first.start():]) if first else (body, "")
    head = head.rstrip("\n") + "\n\n"
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(head + "\n".join(entry) + "\n" + ("\n" + rest if rest else ""))
    print("\n".join(entry))
    return 0


def default_base(root):
    for ref in ("origin/HEAD", "origin/main", "origin/master", "main", "master"):
        mb = git(root, "merge-base", "HEAD", ref).strip()
        if mb:
            return mb
    return git(root, "rev-parse", "HEAD~1").strip()


DEPENDENCY_DIRS = ("node_modules", ".venv", "venv", "vendor")


def link_dependencies(root, wt):
    """Installed dependencies are not in git: point the base worktree at the checkout's own."""
    made = []
    for dirpath, dirnames, _ in os.walk(root):
        rel = os.path.relpath(dirpath, root)
        depth = 0 if rel == "." else rel.count(os.sep) + 1
        for name in [d for d in dirnames if d in DEPENDENCY_DIRS]:
            src = os.path.join(dirpath, name)
            dst = os.path.join(wt, rel, name) if rel != "." else os.path.join(wt, name)
            if os.path.isdir(os.path.dirname(dst)) and not os.path.lexists(dst):
                try:
                    if os.name == "nt":
                        subprocess.run(["cmd", "/c", "mklink", "/J", os.path.normpath(dst), os.path.normpath(src)],
                                       capture_output=True, check=True)
                    else:
                        os.symlink(src, dst, target_is_directory=True)
                    made.append(dst)
                except (OSError, subprocess.CalledProcessError):
                    pass
        dirnames[:] = [d for d in dirnames if d not in DEPENDENCY_DIRS and not d.startswith(".") and depth < 2]
    return made


def unlink_dir(path):
    try:
        if os.name == "nt" and not os.path.islink(path):
            os.rmdir(path)
        else:
            os.unlink(path)
    except OSError:
        pass


def cmd_test_validity(args):
    """New or changed tests must fail on the base commit and pass now.
    A test that also passes on the base does not test the change."""
    root = repo_root(".")
    cfg = load_config(root) if root else None
    if not cfg:
        print(json.dumps({"setup": False}))
        return 0
    base = args[args.index("--base") + 1] if "--base" in args else default_base(root)
    changed = []
    for line in git(root, "diff", "--name-status", base, "--").splitlines() + \
            ["A\t" + p for p in git(root, "ls-files", "--others", "--exclude-standard").splitlines()]:
        parts = line.split("\t")
        if len(parts) >= 2 and parts[0][0] in "AM" and TEST_PATH.search(parts[-1]):
            changed.append(parts[-1])
    if not changed:
        print(json.dumps({"base": base[:12], "tests": [], "verdict": "no new or changed tests"}))
        return 0
    key, spec = fast_test(cfg)
    files_spec = (cfg.get("commands") or {}).get("test_files")
    if not spec and not files_spec:
        print(json.dumps({"verdict": "no test command in config"}))
        return 0

    timeout = timeout_for(cfg, "test_fast", 600)
    tmp = tempfile.mkdtemp(prefix="sensei-base-")
    wt = os.path.join(tmp, "wt")
    links = []
    try:
        git(root, "worktree", "add", "--detach", "-q", wt, base, check=True)
        for rel in changed:
            dst = os.path.join(wt, rel)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(os.path.join(root, rel), dst)
        links = link_dependencies(root, wt)
        base_spec = test_files_command(files_spec, wt, changed) if files_spec else spec
        base_status, base_out = run(wt, base_spec, timeout)
    finally:
        for link in links:
            unlink_dir(link)
        git(root, "worktree", "remove", "--force", wt)
        shutil.rmtree(tmp, ignore_errors=True)

    if files_spec:
        head_status, head_out = verify_new_tests(root, cfg, files_spec, changed)
    else:
        head_status, head_out = verify(root, cfg)

    if head_status != "green":
        verdict = "tests are not green on the current tree: fix that first"
    elif base_status == "red":
        verdict = "valid: the new tests fail on the base and pass now"
    elif base_status == "green":
        verdict = "suspect: the new tests also pass on the base, so they do not test this change"
    else:
        verdict = "could not run the tests on the base (environment or build): " + tail(base_out, 2)
    print(json.dumps({
        "base": base[:12],
        "tests": changed,
        "base_run": base_status,
        "head_run": head_status,
        "verdict": verdict,
        "base_output": tail(base_out, 8) if base_status == "red" else "",
    }, indent=1))
    return 0 if verdict.startswith("valid") else 1


def context_split(by_ctx):
    """Average tokens per work with and without a context selection, per size class,
    so a cheaper average is not just a run of smaller tasks."""
    out = {}
    for size in ("small", "medium", "large"):
        row = {}
        for key in ("ctx", "noctx"):
            vals = [t for s, t in by_ctx[key] if s == size]
            if vals:
                row[key] = {"n": len(vals), "avg": int(sum(vals) / len(vals))}
        if row:
            out[size] = row
    return out or None


def cmd_dashboard(_args):
    """Everything `/sensei:do` with no request shows, in one command: one tool call and no shell
    chain for Claude Code to ask permission about."""
    import io
    out = {}
    for key, fn in (("status", cmd_status), ("report", cmd_report), ("metrics", cmd_metrics)):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            fn([])
        try:
            out[key] = json.loads(buf.getvalue() or "null")
        except ValueError:
            out[key] = buf.getvalue().strip()
    home = os.environ.get("SENSEI_HOME") or os.path.join(os.path.expanduser("~"), ".claude", "sensei")
    out["profile"] = os.path.isfile(os.path.join(home, "profile.md"))
    out["coach_mode"] = None
    if out["profile"]:
        with open(os.path.join(home, "profile.md"), encoding="utf-8", errors="replace") as f:
            hit = next((line for line in f if "coach_mode" in line), "")
        out["coach_mode"] = hit.split(":", 1)[-1].strip(" `*\n") or None
    try:
        with open(os.path.join(home, "journal.md"), encoding="utf-8", errors="replace") as f:
            out["journal"] = [line.rstrip("\n") for line in f.readlines()[-5:]]
    except OSError:
        out["journal"] = []
    root = repo_root(".")
    out["git_status"] = git(root, "status", "--short").splitlines()[:20] if root else []
    print(json.dumps(out, indent=1, ensure_ascii=False))
    return 0


def cmd_metrics(args):
    """Last N days: work done, how much was verified, escaped bugs, tokens per piece of work."""
    root = repo_root(".")
    if not root:
        print(json.dumps({"repo": False}))
        return 0
    days = int(args[args.index("--days") + 1]) if "--days" in args else 30
    cutoff = (datetime.date.today() - datetime.timedelta(days=days)).isoformat()
    repo = os.path.basename(main_root(root))
    home = os.environ.get("SENSEI_HOME") or os.path.join(os.path.expanduser("~"), ".claude", "sensei")

    work, verified, tokens = 0, 0, []
    by_ctx = {"ctx": [], "noctx": []}
    try:
        with open(os.path.join(home, "journal.md"), encoding="utf-8") as f:
            for line in f:
                cols = [c.strip() for c in line.split("|")]
                if len(cols) < 7 or cols[0] < cutoff or cols[1] != repo or cols[2] == "note":
                    continue
                work += 1
                if "test" in cols[4]:
                    verified += 1
                if cols[5].isdigit():
                    tokens.append(int(cols[5]))
                    if len(cols) >= 8 and cols[-1] in by_ctx:
                        by_ctx[cols[-1]].append((cols[3], int(cols[5])))
    except OSError:
        pass

    escaped = {"gated": 0, "skipped": 0, "ungated": 0}
    guarded = 0
    try:
        with open(os.path.join(config_root(root), DEFECTS_FILE), encoding="utf-8") as f:
            text = f.read()
        for block in re.split(r"^## ", text, flags=re.M)[1:]:
            date = block[:10]
            if date < cutoff:
                continue
            m = re.search(r"Introduced:.*\((gated|skipped|ungated)", block)
            escaped[m.group(1) if m else "ungated"] += 1
            g = re.search(r"Guard:\s*(\S+)", block)
            if g and g.group(1).lower().strip(":") != "none":
                guarded += 1
    except OSError:
        pass

    print(json.dumps({
        "days": days,
        "work": work,
        "verified_rate": round(verified / work, 2) if work else None,
        "escaped_bugs": escaped,
        "escaped_with_new_guard": guarded,
        "tokens_per_work": int(sum(tokens) / len(tokens)) if tokens else None,
        "tokens_by_context": context_split(by_ctx),
    }, indent=1))
    return 0


# ---------------------------------------------------------------- project map and context

CODE_EXT = {
    ".cs", ".fs", ".vb", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".vue", ".svelte", ".py", ".go",
    ".rs", ".java", ".kt", ".rb", ".php", ".swift", ".sql", ".razor", ".cshtml",
}
NOISE_DIR = re.compile(r"(^|/)(node_modules|dist|build|out|bin|obj|vendor|coverage|\.next|\.nuxt|"
                       r"__generated__|generated|\.sensei)(/|$)")
NOISE_FILE = re.compile(r"\.min\.js$|\.d\.ts$|\.g\.cs$|\.Designer\.cs$|AssemblyInfo\.cs$|"
                        r"ModelSnapshot\.cs$")
MAP_FILE = os.path.join(".sensei", "project.md")
MAP_MAX_LINES = 60

# Kinds of files a task usually touches, from the path alone: (kind, by file name, by folder).
# A file-name match is strong evidence; a folder match is weak (web/src/api/ is not a controller).
FILE_KINDS = [
    ("test", TEST_PATH, None),
    ("migration", None, re.compile(r"(^|/)[Mm]igrations?/")),
    ("dto", re.compile(r"(Dto|DTO|Request|Response|Contract|ViewModel|Payload)s?\.\w+$"),
     re.compile(r"(^|/)(dtos?|contracts?)/", re.I)),
    ("endpoint", re.compile(r"(Controller|Endpoints?|Routes?|Router)\.\w+$"),
     re.compile(r"(^|/)(controllers|endpoints|routes|api)/", re.I)),
    ("hook", re.compile(r"(^|/)use[A-Z]\w*\.(ts|tsx|js|jsx)$"), None),
    ("component", re.compile(r"\.(tsx|jsx|vue|svelte|razor)$"), None),
    ("service", re.compile(r"(Service|Handler|UseCase|Command|Query)\.\w+$"), re.compile(r"(^|/)services/", re.I)),
    ("repository", re.compile(r"(Repository|Repo|DbContext|Store)\.\w+$"),
     re.compile(r"(^|/)(repositories|persistence|data)/", re.I)),
    ("entity", None, re.compile(r"(^|/)(domain|entities|models)/", re.I)),
]
KIND_WORDS = {
    "dto": {"dto", "dtos", "contract", "request", "response", "payload", "viewmodel"},
    "endpoint": {"endpoint", "endpoints", "api", "controller", "route", "routes", "http"},
    "component": {"component", "screen", "page", "button", "modal", "dialog", "form", "column",
                  "ui", "react", "view", "ekran", "sayfa", "buton"},
    "hook": {"hook", "hooks"},
    "service": {"service", "handler", "usecase", "logic", "servis"},
    "repository": {"repository", "dbcontext", "database", "persistence", "query", "sql"},
    "migration": {"migration", "migrations", "schema"},
    "entity": {"entity", "domain", "aggregate"},
}
STOP = set("""
a an the and or of to in on at for with from into by as is are be it this that these those
add adds added change changes update updates make new show shows fix should must when where
field fields value values so not no all any some via use using get set also then than through show shows
bir ve ile için icin ekle değiştir degistir yeni göster goster olan gibi şu su bu da de ya
alan alanı alani olsun yap düzelt duzelt
""".split())


def code_files(root):
    out = []
    for p in git(root, "ls-files").splitlines():
        ext = os.path.splitext(p)[1].lower()
        if ext in CODE_EXT and not NOISE_DIR.search(p) and not NOISE_FILE.search(p):
            out.append(p)
    return out


def kind_info(path):
    """(kind, strong): strong when the file name itself says the kind."""
    for name, by_name, _ in FILE_KINDS:
        if by_name and by_name.search(path):
            return name, True
    for name, _, by_dir in FILE_KINDS:
        if by_dir and by_dir.search(path):
            return name, False
    return None, False


def kind_of(path):
    return kind_info(path)[0]


def words_of(text):
    """Lowercase terms from free text or a path: camelCase, snake_case and plurals split."""
    text = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", text)
    text = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1 \2", text)
    out = []
    for w in re.split(r"[^0-9A-Za-zçğıöşüÇĞİÖŞÜ]+", text):
        w = w.lower()
        if len(w) < 3 or w.isdigit():
            continue
        out.append(w)
        if len(w) > 4 and w.endswith("ies"):
            out.append(w[:-3] + "y")
        elif len(w) > 3 and w.endswith("s") and not w.endswith(("ss", "us", "is")):
            out.append(w[:-1])
    return out


def layer_globs(files):
    """Directory groups that hold code: the first segment, or two under src/apps/packages."""
    groups = {}
    for p in files:
        parts = p.split("/")
        if len(parts) < 2:
            continue
        depth = 2 if parts[0] in ("src", "apps", "packages", "services", "libs", "modules") and len(parts) > 2 else 1
        key = "/".join(parts[:depth])
        groups[key] = groups.get(key, 0) + 1
    return groups


def manifests_deps(root, ls):
    deps = []
    for p in sorted(ls):
        base = os.path.basename(p)
        if NOISE_DIR.search(p):
            continue
        try:
            if base == "package.json":
                with open(os.path.join(root, p), encoding="utf-8") as f:
                    meta = json.load(f)
                deps += sorted((meta.get("dependencies") or {}))[:15]
            elif base.endswith((".csproj", ".fsproj")):
                with open(os.path.join(root, p), encoding="utf-8") as f:
                    deps += re.findall(r'PackageReference\s+Include="([^"]+)"', f.read())
            elif base in ("pyproject.toml", "requirements.txt"):
                with open(os.path.join(root, p), encoding="utf-8") as f:
                    text = f.read()
                deps += re.findall(r'^\s*"?([A-Za-z][\w.-]+)\s*(?:[<>=~!;\[]|"|$)', text, re.M)[:15]
            elif base == "go.mod":
                with open(os.path.join(root, p), encoding="utf-8") as f:
                    deps += re.findall(r"^\s+([\w./-]+)\s+v", f.read(), re.M)[:15]
        except (OSError, ValueError):
            continue
    seen, out = set(), []
    for d in deps:
        if d.lower() not in seen and d not in ("python", "dependencies", "name", "version"):
            seen.add(d.lower())
            out.append(d)
    return out[:20]


def file_size(root, p):
    try:
        return os.path.getsize(os.path.join(root, p))
    except OSError:
        return 0


def draft_map(root):
    """A first project map from the tree alone. Setup has the model correct it once."""
    ls = git(root, "ls-files").splitlines()
    files = code_files(root)
    groups = layer_globs(files)
    layers = sorted((k for k, n in groups.items() if n >= 3), key=lambda k: -groups[k])[:10]
    by_kind = {}
    for p in files:
        k = kind_of(p)
        if k:
            by_kind.setdefault(k, []).append(p)
    patterns = []
    for k, _, _ in FILE_KINDS:
        items = by_kind.get(k) or []
        if len(items) < 2:
            continue
        named = [p for p in items if kind_info(p)[1]]
        pool = named if len(named) >= 2 else items
        # The most common folder for this kind, then the median-sized file in it: typical, not odd.
        dirs = {}
        for p in pool:
            dirs.setdefault(os.path.dirname(p), []).append(p)
        common = max(dirs.values(), key=len)
        common.sort(key=lambda p: file_size(root, p))
        patterns.append((k, common[len(common) // 2], len(items)))
    lines = ["# Project map", "",
             "- Mapped: %s" % datetime.date.today().isoformat(),
             "- Keep this short. Only what is not cheap to find in the repo.", "", "## Layers"]
    lines += ["- %s: %s/** (%d files)" % (k.split("/")[-1], k, groups[k]) for k in layers] or ["- (single layer)"]
    lines += ["", "## Patterns"]
    lines += ["- %s: %s (%d like it)" % (k, p, n) for k, p, n in patterns] or ["- (none found)"]
    lines += ["", "## Vocabulary",
              "- (words people use that differ from code names, e.g. `file, dosya: Reservation`)"]
    lines += ["", "## Dependencies"]
    lines += ["- " + ", ".join(manifests_deps(root, ls)) if manifests_deps(root, ls) else "- (none found)"]
    lines += ["", "## Constraints", "- (none recorded)", ""]
    return "\n".join(lines)


def read_map(root):
    """Sections of .sensei/project.md as lists of '- ' lines, or None."""
    path = os.path.join(config_root(root), MAP_FILE)
    if not os.path.isfile(path):
        return None
    out = {}
    for name in ("Layers", "Patterns", "Vocabulary", "Dependencies", "Constraints"):
        out[name] = [l[2:].strip() for l in section(path, name)
                     if l.startswith("- ") and not l.strip().startswith("- (")]
    return out


def map_paths(m):
    """(layer name, glob) and (kind, path) pairs from the map."""
    layers, refs = [], []
    for line in m.get("Layers", []):
        name, _, rest = line.partition(":")
        g = rest.strip().split(" ")[0] if rest.strip() else ""
        if g:
            layers.append((name.strip(), g))
    for line in m.get("Patterns", []):
        kind, _, rest = line.partition(":")
        p = rest.strip().split(" ")[0] if rest.strip() else ""
        if p:
            refs.append((kind.strip().lower(), p, rest.strip()))
    return layers, refs


def map_check(root):
    """Is the map still true? Missing references and code folders no layer covers."""
    m = read_map(root)
    if m is None:
        return {"map": "missing"}
    layers, refs = map_paths(m)
    tracked = set(git(root, "ls-files").splitlines())
    missing = [p for _, p, _ in refs if p not in tracked]
    files = code_files(root)
    globs = [g for _, g in layers]
    uncovered = {}
    if globs:
        for p in files:
            if not matches(p, globs) and "/" in p and kind_of(p) != "test":
                top = layer_globs([p])
                key = next(iter(top), p.split("/")[0])
                uncovered[key] = uncovered.get(key, 0) + 1
    unmapped = sorted(k for k, n in uncovered.items() if n >= 3)
    return {"map": "stale" if missing or unmapped else "ok", "missing_refs": missing,
            "unmapped_dirs": unmapped}


def cmd_map(args):
    """Print a draft project map, or write .sensei/project.md if there is none (--write)."""
    root = repo_root(".")
    if not root:
        print("not a git repo", file=sys.stderr)
        return 1
    if "--check" in args:
        print(json.dumps(map_check(root), indent=1))
        return 0
    text = draft_map(root)
    path = os.path.join(root, MAP_FILE)
    if "--write" in args:
        if os.path.isfile(path) and "--force" not in args:
            print("%s exists; not overwritten (use --force)" % MAP_FILE, file=sys.stderr)
            return 3
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        print("wrote " + MAP_FILE)
        return 0
    print(text)
    return 0


TS_IMPORT = re.compile(r"""(?:from|import|require\()\s*['"](\.{1,2}/[^'"]+)['"]""")
PY_IMPORT = re.compile(r"^\s*(?:from\s+([\w.]+)\s+import|import\s+([\w.]+))", re.M)
TYPE_NAME = re.compile(r"\b([A-Z][A-Za-z0-9]{2,})\b")


def direct_deps(root, path, by_stem, files_set):
    """Files this file imports or names. Relative imports for JS/TS, modules for Python,
    type names that match a file name for C# and the rest."""
    try:
        with open(os.path.join(root, path), encoding="utf-8", errors="replace") as f:
            text = f.read(60000)
    except OSError:
        return []
    out = []
    ext = os.path.splitext(path)[1]
    if ext in (".ts", ".tsx", ".js", ".jsx", ".mjs", ".vue", ".svelte"):
        for spec in TS_IMPORT.findall(text):
            base = os.path.normpath(os.path.join(os.path.dirname(path), spec))
            for cand in (base, *(base + e for e in (".ts", ".tsx", ".js", ".jsx")),
                         *(base + "/index" + e for e in (".ts", ".tsx", ".js"))):
                if cand in files_set:
                    out.append(cand)
                    break
    elif ext == ".py":
        for a, b in PY_IMPORT.findall(text):
            mod = (a or b).replace(".", "/")
            for cand in (mod + ".py", mod + "/__init__.py"):
                if cand in files_set:
                    out.append(cand)
    else:
        own = os.path.splitext(os.path.basename(path))[0]
        for name in dict.fromkeys(TYPE_NAME.findall(text)):
            if name != own and name in by_stem and len(by_stem[name]) == 1:
                out.append(by_stem[name][0])
    return [p for p in dict.fromkeys(out) if p != path]


def blob_hashes(root, paths):
    if not paths:
        return {}
    out = git(root, "hash-object", "--", *paths).split()
    return dict(zip(paths, out)) if len(out) == len(paths) else {}


def select_context(root, task, limit=8):
    """Deterministic context routing: score files by the task's words, add direct deps,
    tests and the map's pattern references. No model call."""
    files = code_files(root)
    files_set = set(files)
    m = read_map(root) or {}
    layers, refs = map_paths(m)
    terms = [w for w in dict.fromkeys(words_of(task)) if w not in STOP]
    # Vocabulary: the team's words for code names ("file: Reservation") widen the search.
    low = task.lower()
    for line in m.get("Vocabulary", []):
        said, _, code = line.partition(":")
        if any(re.search(r"\b%s\b" % re.escape(w.strip().lower().strip("`")), low)
               for w in said.split(",") if w.strip()):
            terms += [w for w in words_of(code.replace("`", "")) if w not in terms and w not in STOP]
    kinds = {k for k, ws in KIND_WORDS.items() if any(t in ws for t in terms)}
    names = [t for t in terms if not any(t in ws for ws in KIND_WORDS.values())]

    scores, why = {}, {}

    def add(p, n, reason):
        scores[p] = scores.get(p, 0) + n
        why.setdefault(p, [])
        if reason not in why[p]:
            why[p].append(reason)

    # Identifiers written as code (OrderDto, order_dto): an exact file-name match wins.
    idents = {w.lower() for w in re.findall(r"\b[A-Za-z][A-Za-z0-9_]*(?:[a-z0-9][A-Z_])[A-Za-z0-9_]*\b", task)}
    for p in files:
        kind, strong = kind_info(p)
        if kind == "test":
            continue
        stem = os.path.splitext(os.path.basename(p))[0]
        if stem.lower() in idents and stem.lower() not in STOP:
            add(p, 10, "named in the task")
        stem_words = set(words_of(stem))
        dir_words = set(words_of(os.path.dirname(p)))
        hit = [t for t in names if t in stem_words]
        if hit:
            add(p, 4 * len(hit), "name: " + ",".join(hit))
        dhit = [t for t in names if t in dir_words and t not in hit]
        if dhit:
            add(p, len(dhit), "folder: " + ",".join(dhit))
        if p in scores and kind in kinds:
            add(p, 3 if strong else 1, "kind: " + kind)
    # Content search for the rarest names, bounded: catches a field or route named only inside.
    rare = sorted(names, key=len, reverse=True)[:3]
    for t in rare:
        hits = git(root, "grep", "-l", "-i", "-w", "-e", t).splitlines()
        hits = [h for h in hits if h in files_set and kind_of(h) != "test"]
        if 0 < len(hits) <= 25:
            for h in hits:
                add(h, 1, "mentions: " + t)

    # Tie-break: files the team changed often lately are more likely the ones that change now.
    hot = {}
    for f in git(root, "log", "-n", "150", "--no-merges", "--format=", "--name-only").splitlines():
        if f in scores:
            hot[f] = hot.get(f, 0) + 1
    for f, n in hot.items():
        scores[f] += min(1.5, 0.25 * n)
    ranked = sorted(scores, key=lambda p: (-scores[p], len(p)))
    if ranked:
        # Relative cut: a file far below the best match is noise for this task. When the task
        # names kinds (endpoint, dto, screen), files of other kinds need a closer match.
        top_score = scores[ranked[0]]
        ranked = [p for p in ranked
                  if scores[p] >= top_score * (0.6 if kinds and kind_of(p) not in kinds else 0.4)]
    if kinds:
        # Multi-layer tasks: keep the best file of every asked-for kind in the list.
        top = ranked[:limit]
        for k in kinds:
            if not any(kind_of(p) == k for p in top):
                best = next((p for p in ranked if kind_of(p) == k), None)
                if best:
                    top = top[:limit - 1] + [best]
        ranked = top + [p for p in ranked if p not in top]
    chosen = ranked[:limit]

    by_stem = {}
    for p in files:
        by_stem.setdefault(os.path.splitext(os.path.basename(p))[0], []).append(p)
    deps = []
    for p in chosen[:4]:
        for d in direct_deps(root, p, by_stem, files_set)[:3]:
            if d not in chosen and d not in deps and kind_of(d) != "test":
                deps.append((d, os.path.basename(p)))
    deps = deps[:6]

    tests = []
    for p in chosen[:4]:
        stem = os.path.splitext(os.path.basename(p))[0].split(".")[0].lower()
        for t in files:
            name = os.path.basename(t).lower()
            rest = name[len(stem):] if name.startswith(stem) else ""
            if (kind_of(t) == "test" and rest.startswith((".", "_", "-", "test", "spec"))
                    and t not in tests):
                tests.append(t)
    tests = tests[:4]

    # A pattern reference only for a kind the selection has no example of yet: a chosen file
    # of the same kind already shows the local pattern.
    have = {kind_of(p) for p in chosen}
    want = (kinds or {kind_of(p) for p in chosen[:4]}) - have if chosen else set(kinds)
    want.discard(None)
    tracked = set(git(root, "ls-files").splitlines())
    references = [(k, p, note) for k, p, note in refs if k in want and p not in chosen and p in tracked]
    stale = [p for _, p, _ in refs if p not in tracked]

    sel_layers = sorted({name for name, g in layers for p in chosen if matches(p, [g])})
    return {
        "terms": terms, "kinds": sorted(kinds), "files": [(p, why[p]) for p in chosen],
        "deps": deps, "tests": tests, "references": references, "layers": sel_layers,
        "constraints": m.get("Constraints", [])[:5], "stale_refs": stale,
        "has_map": bool(m), "repo_files": len(files),
    }


def cmd_context(args):
    """Which files to read for a task, from the task's words. Prints a short list."""
    root = repo_root(".")
    if not root:
        print("not a git repo", file=sys.stderr)
        return 1
    limit = 8
    if "--limit" in args:
        i = args.index("--limit")
        limit = int(args[i + 1])
        args = args[:i] + args[i + 2:]
    task = " ".join(a for a in args if a != "--json").strip()
    if not task:
        print('usage: gate.py context "<task in your words>"', file=sys.stderr)
        return 64
    sel = select_context(root, task, limit)
    paths = ([p for p, _ in sel["files"]] + [d for d, _ in sel["deps"]] + sel["tests"]
             + [p for _, p, _ in sel["references"]])
    hashes = blob_hashes(root, paths)

    # Files already handed out in this task and unchanged since: say so, do not re-read.
    seen = {}
    st = None
    if load_config(root):
        st = load_state(root)
        seen = st.get("ctx_seen") or {}
    def tag(p):
        return "  (read earlier, unchanged)" if hashes.get(p) and seen.get(p) == hashes.get(p) else ""

    if "--json" in args:
        print(json.dumps(sel, indent=1, ensure_ascii=False))
    else:
        out = ["context for: %s" % " ".join(sel["terms"][:8])]
        if sel["files"]:
            out.append("read first:")
            out += ["  %s  [%s]%s" % (p, "; ".join(w), tag(p)) for p, w in sel["files"]]
        else:
            out.append("no file matches the task's words: a new thing. Model it on the references below.")
        if sel["deps"]:
            out.append("direct deps:")
            out += ["  %s  (from %s)%s" % (d, src, tag(d)) for d, src in sel["deps"]]
        if sel["tests"]:
            out.append("tests:")
            out += ["  %s%s" % (t, tag(t)) for t in sel["tests"]]
        if sel["references"]:
            out.append("follow these patterns (.sensei/project.md):")
            out += ["  %s: %s%s" % (k, note, tag(p)) for k, p, note in sel["references"]]
        if sel["layers"]:
            out.append("layers: " + ", ".join(sel["layers"]))
        if sel["constraints"] and (len(sel["layers"]) > 1 or not sel["files"]):
            out.append("constraints:")
            out += ["  " + c for c in sel["constraints"]]
        if sel["stale_refs"]:
            out.append("map is stale: %s missing; fix .sensei/project.md when this work is done"
                       % ", ".join(sel["stale_refs"][:3]))
        if not sel["has_map"]:
            out.append("no .sensei/project.md: `gate.py map --write` drafts one (once per repo)")
        out.append("rest of the repo (%d code files): only if these leave a gap." % sel["repo_files"])
        print("\n".join(out))

    if st is not None:
        repo_bytes = sum(file_size(root, p) for p in code_files(root))  # outside the lock: slow
        with updating_state(root) as st:
            st.setdefault("task_start", int(time.time()))
            st["ctx_seen"] = dict(st.get("ctx_seen") or {}, **hashes)
            ctx = st.setdefault("ctx", {"calls": 0, "selected": []})
            ctx["calls"] = ctx.get("calls", 0) + 1
            ctx["selected"] = list(dict.fromkeys((ctx.get("selected") or []) + paths))[:60]
            ctx["selected_bytes"] = sum(file_size(root, p) for p in ctx["selected"])
            ctx["repo_bytes"] = repo_bytes
    return 0


def reads_since(transcript, since, root):
    """Files the model opened with Read since `since`, relative to the repo root."""
    out, seen = [], set()
    try:
        f = open(transcript, encoding="utf-8")
    except (OSError, TypeError):
        return None
    with f:
        for line in f:
            if '"tool_use"' not in line or '"Read"' not in line:
                continue
            try:
                d = json.loads(line)
            except ValueError:
                continue
            ts = d.get("timestamp", "")
            try:
                when = datetime.datetime.fromisoformat(ts.replace("Z", "+00:00")).timestamp()
            except ValueError:
                continue
            if since and when < since:
                continue
            for c in (d.get("message") or {}).get("content") or []:
                if not isinstance(c, dict) or c.get("type") != "tool_use" or c.get("name") != "Read":
                    continue
                if c.get("id") in seen:
                    continue
                seen.add(c.get("id"))
                p = (c.get("input") or {}).get("file_path") or ""
                out.append(os.path.relpath(p, root) if os.path.isabs(p) else p)
    return out

HOOKS = {
    "session-start": cmd_session_start,
    "check-edit": cmd_check_edit,
    "stop": cmd_stop,
    "pre-bash": cmd_pre_bash,
    "post-bash": cmd_post_bash,
    "prompt": cmd_prompt,
    "pre-edit": cmd_pre_edit,
    "subagent-stop": cmd_subagent_stop,
    "session-end": cmd_session_end,
}
TOOLS = {
    "git-pre-commit": cmd_git_pre_commit,
    "git-prepare-msg": cmd_git_prepare_msg,
    "mark-review": cmd_mark_review,
    "status": cmd_status,
    "dashboard": cmd_dashboard,
    "mine": cmd_mine,
    "statusline": cmd_statusline,
    "focus": cmd_focus,
    "claim": cmd_claim,
    "install-git-hooks": cmd_install_git_hooks,
    "detect": cmd_detect,
    "retro": cmd_retro,
    "expect-red": cmd_expect_red,
    "fp": cmd_fp,
    "test-validity": cmd_test_validity,
    "metrics": cmd_metrics,
    "report": cmd_report,
    "map": cmd_map,
    "context": cmd_context,
    "rule": cmd_rule,
    "taste": cmd_taste,
    "patterns": cmd_patterns,
    "learn-from": cmd_learn_from,
    "run": cmd_run,
    "origin": cmd_origin,
    "defect": cmd_defect,
}


def utf8_stdio():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass


def main(argv):
    utf8_stdio()
    if len(argv) < 2 or argv[1] not in {**HOOKS, **TOOLS}:
        print("usage: gate.py <%s>" % "|".join(list(HOOKS) + list(TOOLS)), file=sys.stderr)
        return 64
    name = argv[1]
    if name in HOOKS:
        try:
            return HOOKS[name](read_stdin_json())
        except Exception as e:  # a broken gate must never break the session
            print("sensei %s: internal error: %s" % (name, e), file=sys.stderr)
            return 1
    if name in ("git-pre-commit", "git-prepare-msg"):
        try:
            return TOOLS[name](argv[2:])
        except Exception as e:  # nor the user's commits: they go through, without a trailer
            print("sensei %s: internal error, commit not checked: %s" % (name, e), file=sys.stderr)
            return 0
    return TOOLS[name](argv[2:])


if __name__ == "__main__":
    sys.exit(main(sys.argv))
