#!/usr/bin/env python3
"""sensei helper script for the skills. Not a hook: sensei runs no hooks.

    detect              guess the stack and its build and test commands for config.json
    map                 draft project map (--write: .sensei/project.md if missing; --check: stale?)
    taste               the quality bar: principles, UX patterns, examples (with Extends)
    patterns [--staged | <files>]  changed files that miss a UX pattern's Check
    learn-from <author> [--since 6.months]  a developer's most touched files by kind
    follow-ups <author> [--since 6.months] [--within 30]
                        what that person changed in code others had just finished
    cleanup             take out what an older sensei installed: git hook blocks (and with them
                        the Sensei-Verified trailer) and its status line in ~/.claude/settings.json
    statusline          a plain line for an older sensei's status line launcher, until cleanup

Python 3.8+, standard library only.
"""

import datetime
import fnmatch
import json
import os
import re
import subprocess
import sys

TAG = "# sensei-gate"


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


def main_root(root):
    """The main worktree: a linked worktree without its own .sensei/ uses its config."""
    common = git(root, "rev-parse", "--path-format=absolute", "--git-common-dir").strip()
    if common and os.path.basename(common) == ".git":
        return os.path.dirname(common)
    return root


def matches(rel, patterns):
    rel = rel.replace(os.sep, "/")
    base = rel.rsplit("/", 1)[-1]
    for p in patterns or []:
        p = p.strip()
        if not p:
            continue
        if fnmatch.fnmatch(rel, p) or fnmatch.fnmatch(rel, p.replace("**/", "")) or ("/" not in p and fnmatch.fnmatch(base, p)):
            return True
        if p.endswith("/**") and (rel + "/").startswith(p[:-2]):
            return True
    return False


# ---------------------------------------------------------------- taste, patterns, learn-from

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
        print("no .sensei/taste.md: run /sensei:do learn from <a screen you like> to start one")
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


BULK_FILES = 30  # a commit over this is a rename, a format run or an import, not a correction


def cmd_follow_ups(args):
    """Commits by one person on files someone else touched shortly before: what the others missed."""
    root = repo_root(".")
    if not root:
        print("not a git repo", file=sys.stderr)
        return 1
    since = _opt(args, "--since") or "6.months"
    within = _opt(args, "--within") or "30"
    words, i = [], 0
    while i < len(args):
        if args[i] in ("--since", "--within"):
            i += 2
            continue
        words.append(args[i])
        i += 1
    who = " ".join(words).strip()
    if not who or not within.isdigit():
        print("usage: gate.py follow-ups <author name or email> [--since 6.months] [--within <days>]", file=sys.stderr)
        return 1
    theirs = set(git(root, "log", "--author=" + who, "--regexp-ignore-case", "--since=" + since,
                     "--no-merges", "--format=%H").split())
    if not theirs:
        print("no commits by '%s' since %s. Authors in that period:" % (who, since))
        print(git(root, "shortlog", "-sne", "--no-merges", "--since=" + since, "HEAD").rstrip())
        return 0
    log = git(root, "-c", "core.quotepath=off", "log", "--since=" + since, "--no-merges", "--reverse", "--topo-order",
              "--name-only", "--format=@@%H\t%h\t%at\t%ad\t%s", "--date=short")
    commits = []
    for line in log.splitlines():
        if line.startswith("@@"):
            full, short, at, day, subject = line[2:].split("\t", 4)
            commits.append((full, short, int(at), day, subject, []))
        elif line.strip() and commits:
            commits[-1][5].append(line.strip())
    before, found = {}, []
    for full, short, at, day, subject, files in commits:
        bulk = len(files) > BULK_FILES
        files = [f for f in files if is_code(f)]
        if full not in theirs:
            for f in files:
                before[f] = (short, at, day, subject)
            continue
        pairs = {}
        for f in files:
            prev = before.pop(f, None)  # once per piece of work: their second commit corrects their own first
            if prev and 0 <= at - prev[1] <= int(within) * 86400:
                pairs.setdefault(prev, []).append(f)
        if pairs and not bulk:
            found.append((at, short, day, subject, pairs))
    if not found:
        print("%d commits by '%s' since %s, none on files someone else touched up to %s days before."
              % (len(theirs), who, since, within))
        return 0
    print("%d of %d commits by '%s' since %s changed files someone else had touched up to %s days before. Newest first:"
          % (len(found), len(theirs), who, since, within))
    for at, short, day, subject, pairs in sorted(found, reverse=True, key=lambda c: c[0])[:20]:
        print("\n%s %s %s" % (short, day, subject))
        for prev, files in sorted(pairs.items(), key=lambda p: -p[0][1])[:3]:
            more = " +%d" % (len(files) - 3) if len(files) > 3 else ""
            print("  after %s %s %s: %s%s" % (prev[0], prev[2], prev[3], ", ".join(files[:3]), more))
    return 0


def _opt(args, name):
    return args[args.index(name) + 1] if name in args and args.index(name) + 1 < len(args) else None
TEST_PATH = re.compile(
    r"(^|/)(tests?|__tests__|specs?|e2e|cypress)/|[._-](test|spec)s?\.[A-Za-z]+$|\.cy\.[jt]sx?$|"
    r"Tests?\.(cs|fs|vb|java|kt|swift|php|scala)$|_test\.(go|py|rb|exs?)$|(^|/)test_[^/]+\.py$|\.Tests?/"
)


TASK_ENV = "CLAUDE_CODE_ENABLE_TODO_TOOLS"  # without it the terminal CLI has no task list to show


def write_text(path, text):
    """Write a file whole or not at all: Claude Code may read it at any moment."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = "%s.%d.tmp" % (path, os.getpid())
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(tmp, path)


def write_settings(path, settings):
    write_text(path, json.dumps(settings, indent=2, ensure_ascii=False) + "\n")


def hooks_path(root):
    d = git(root, "rev-parse", "--git-path", "hooks").strip()
    return d if os.path.isabs(d) else os.path.join(root, d)
HOOK_BLOCK_WS = re.compile(r"\n*%s start\n.*?%s end\n" % (TAG, TAG), re.S)


def cmd_detect(_args):
    """Best guess of the build and test commands. The setup skill confirms them with the user."""
    root = repo_root(".") or os.getcwd()
    found = {"stack": [], "commands": {}, "notes": []}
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
        for key, names in (("test", ["test:unit", "test"]),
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
    if "go.mod" in ls:
        found["stack"].append("go")
        found["commands"].setdefault("test", "go test ./...")
        found["commands"].setdefault("test_files", "go test {dirs}")
    if "Cargo.toml" in ls:
        found["stack"].append("rust")
        found["commands"].setdefault("test", "cargo test")
    if "Makefile" in ls:
        found["notes"].append("Makefile present; check its targets")
    print(json.dumps(found, indent=1))
    return 0


# ---------------------------------------------------------------- project map

CODE_EXT = {
    ".cs", ".fs", ".vb", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".vue", ".svelte", ".py", ".go",
    ".rs", ".java", ".kt", ".rb", ".php", ".swift", ".sql", ".razor", ".cshtml",
}
NOISE_DIR = re.compile(r"(^|/)(node_modules|dist|build|out|bin|obj|vendor|coverage|\.next|\.nuxt|"
                       r"__generated__|generated|\.sensei)(/|$)")
NOISE_FILE = re.compile(r"\.min\.js$|\.d\.ts$|\.g\.cs$|\.Designer\.cs$|AssemblyInfo\.cs$|"
                        r"ModelSnapshot\.cs$")
MAP_FILE = os.path.join(".sensei", "project.md")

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


def is_code(path):
    ext = os.path.splitext(path)[1].lower()
    return ext in CODE_EXT and not NOISE_DIR.search(path) and not NOISE_FILE.search(path)


def code_files(root):
    return [p for p in git(root, "ls-files").splitlines() if is_code(p)]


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

def remove_git_hooks(root):
    """Take the blocks an older sensei wrote out of this repo's git hooks; keep the rest."""
    removed = []
    for name in ("pre-commit", "prepare-commit-msg"):
        path = os.path.join(hooks_path(root), name)
        try:
            with open(path, encoding="utf-8") as f:
                old = f.read()
        except OSError:
            continue
        if TAG not in old:
            continue
        new = HOOK_BLOCK_WS.sub("\n", old).rstrip("\n") + "\n"
        if new.strip() in ("", "#!/bin/sh"):
            os.remove(path)
        else:
            with open(path, "w", encoding="utf-8") as f:
                f.write(new)
        removed.append(name)
    return removed


def remove_statusline():
    """Take sensei's status line out of ~/.claude/settings.json and put back the one the user had.
    Only what an older sensei added is touched: the statusLine that runs its launcher, and the task
    list env it turned on."""
    home = os.environ.get("SENSEI_HOME") or os.path.join(os.path.expanduser("~"), ".claude", "sensei")
    launcher = os.path.join(home, "statusline.py")
    saved = os.path.join(home, "statusline-previous.json")
    env_mark = os.path.join(home, "statusline-env.json")
    path = os.path.join(os.path.expanduser("~"), ".claude", "settings.json")
    try:
        with open(path, encoding="utf-8") as f:
            settings = json.load(f)
    except FileNotFoundError:
        print("status line: nothing to remove")
        return 0
    except (OSError, ValueError) as e:
        print("%s does not parse (%s): not changed" % (path, e), file=sys.stderr)
        return 1
    if not isinstance(settings, dict):
        print("%s is not a JSON object: not changed" % path, file=sys.stderr)
        return 1
    current = settings.get("statusLine")
    ours = isinstance(current, dict) and \
        launcher.replace("\\", "/") in str(current.get("command", "")).replace("\\", "/")
    previous = None
    if ours:
        try:
            with open(saved, encoding="utf-8") as f:
                previous = json.load(f).get("previous")
        except (OSError, ValueError, AttributeError):
            previous = None
        if not isinstance(previous, dict):
            previous = None
    env = settings.get("env")
    took_env = os.path.exists(env_mark) and isinstance(env, dict) and env.get(TASK_ENV) == "1"
    if not ours and not took_env:
        print("status line: nothing to remove")
        return 0
    if took_env:
        del env[TASK_ENV]
        if not env:
            del settings["env"]
    if ours and previous:
        settings["statusLine"] = previous
    elif ours:
        del settings["statusLine"]
    write_settings(path, settings)
    for mark in (saved, env_mark, os.path.join(home, "statusline-version"), launcher):
        if os.path.exists(mark):
            os.remove(mark)
    print("status line: sensei's removed%s" % (", yours is back" if previous else ""))
    return 0


def cmd_cleanup(_args):
    """Take out what an older sensei installed outside the plugin: the git hook blocks of this
    repo and its status line. Both only ran the hooks, which sensei no longer has."""
    root = repo_root(".")
    if root:
        removed = remove_git_hooks(root)
        print("git hooks: %s" % ("sensei removed from " + ", ".join(removed) if removed else "nothing to remove"))
    return remove_statusline()


def cmd_statusline(_args):
    """An older sensei's status line launcher still calls this until cleanup takes it out."""
    print("\U0001f94b sensei \u00b7 /sensei:setup removes this line")
    return 0


TOOLS = {
    "detect": cmd_detect,
    "map": cmd_map,
    "taste": cmd_taste,
    "patterns": cmd_patterns,
    "learn-from": cmd_learn_from,
    "follow-ups": cmd_follow_ups,
    "cleanup": cmd_cleanup,
    "statusline": cmd_statusline,
}


def utf8_stdio():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass


def main(argv):
    utf8_stdio()
    if len(argv) < 2 or argv[1] not in TOOLS:
        print("usage: gate.py <%s>" % "|".join(TOOLS), file=sys.stderr)
        return 64
    return TOOLS[argv[1]](argv[2:])


if __name__ == "__main__":
    sys.exit(main(sys.argv))
