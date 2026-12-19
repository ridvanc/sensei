"""Tests for hooks/gate.py. Run: python3 -m unittest discover -s tests"""

import datetime
import json
import os
import subprocess
import sys
import tempfile
import unittest
import warnings

warnings.simplefilter("ignore", ResourceWarning)

HERE = os.path.dirname(os.path.abspath(__file__))
GATE = os.path.join(HERE, "..", "hooks", "gate.py")
sys.path.insert(0, os.path.join(HERE, "..", "hooks"))
import gate  # noqa: E402


def sh(cwd, *args, env=None):
    return subprocess.run(args, cwd=cwd, env=env, check=True,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE).stdout.decode()


class Repo:
    def __init__(self, config=None):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = os.path.realpath(self.tmp.name)
        self.home = os.path.join(self.root, ".home")
        sh(self.root, "git", "init", "-q", "-b", "main")
        sh(self.root, "git", "config", "user.email", "t@example.com")
        sh(self.root, "git", "config", "user.name", "t")
        self.write(".gitignore", ".home/\n")
        if config is not None:
            self.write(".sensei/config.json", json.dumps(config))
            self.write(".sensei/.gitignore", "state/\nnow/\n")
        self.write("src/app.py", "x = 1\n")
        self.write("tests/test_app.py", "def test_a():\n    assert 1 == 1\n    assert 2 == 2\n")
        sh(self.root, "git", "add", "-A")
        sh(self.root, "git", "commit", "-q", "-m", "init")

    def write(self, rel, text):
        path = os.path.join(self.root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        return path

    def env(self, extra):
        # A test is a person at a terminal unless it says otherwise: never the session running it.
        drop = ("SENSEI_SKIP", "CLAUDE_CODE_SESSION_ID", "CLAUDE_PID", "NO_COLOR")
        e = {k: v for k, v in os.environ.items() if k not in drop}
        e.update({"SENSEI_HOME": self.home, "SENSEI_GATE": os.path.realpath(GATE), **extra})
        return e

    def hook(self, name, payload, **env):
        p = subprocess.run([sys.executable, GATE, name], cwd=self.root, env=self.env(env),
                           input=json.dumps({"cwd": self.root, **payload}).encode(),
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        out = p.stdout.decode()
        if name == "session-start" and out.startswith("{"):
            # The context for the model, then the banner for the person.
            msg = json.loads(out)
            out = msg.get("hookSpecificOutput", {}).get("additionalContext", "") + "\n" + msg.get("systemMessage", "")
        return p.returncode, out, p.stderr.decode()

    def tool(self, *args, **env):
        p = subprocess.run([sys.executable, GATE, *args], cwd=self.root, env=self.env(env),
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        return p.returncode, p.stdout.decode(), p.stderr.decode()

    def edit(self, rel, text):
        path = self.write(rel, text)
        return self.hook("check-edit", {"tool_name": "Edit", "tool_input": {"file_path": path}})

    def state(self):
        return gate.load_state(self.root)


GREEN = {"commands": {"test_fast": "test ! -f FAIL"}}


class NoConfig(unittest.TestCase):
    def test_all_hooks_silent(self):
        r = Repo()
        self.assertEqual(r.edit("src/app.py", "x = 2\n"), (0, "", ""))
        self.assertEqual(r.hook("stop", {}), (0, "", ""))
        self.assertEqual(r.hook("pre-bash", {"tool_input": {"command": "git commit -m x"}})[0], 0)
        self.assertFalse(os.path.exists(os.path.join(r.root, ".sensei")))


class CheckEdit(unittest.TestCase):
    def test_red_check_blocks_with_tail(self):
        r = Repo({**GREEN, "checks": [{"glob": "*.py", "run": "echo bad {file}; exit 1"}]})
        code, out, _ = r.edit("src/app.py", "x = 2\n")
        self.assertEqual(code, 0)
        msg = json.loads(out)
        self.assertEqual(msg["decision"], "block")
        self.assertIn("bad src/app.py", msg["reason"])
        self.assertEqual(r.state()["touched"], ["src/app.py"])

    def test_file_is_relative_to_check_cwd(self):
        r = Repo({**GREEN, "checks": [{"glob": "web/*.ts", "cwd": "web", "run": "echo got {file}; exit 1"}]})
        os.makedirs(os.path.join(r.root, "web", "src"))
        msg = json.loads(r.edit("web/src/a.ts", "x\n")[1])
        self.assertIn("got src/a.ts", msg["reason"])

    def test_consistency_hint_on_ui_edit(self):
        r = Repo({**GREEN, "token_paths": ["web/tokens/*"]})
        msg = json.loads(r.edit("web/A.tsx", "<div style={{color: '#ff0000'}} className='w-[37px]'/>\n")[1])
        ctx = msg["hookSpecificOutput"]["additionalContext"]
        for k in ("raw hex color", "inline style", "arbitrary value"):
            self.assertIn(k, ctx)
        self.assertEqual(r.edit("web/tokens/c.tsx", "const red = '#ff0000'\n")[1], "")
        self.assertEqual(r.edit("web/B.tsx", "<a href='#top'>x</a>\n")[1], "")

    def test_consistency_block_mode_in_commit(self):
        r = Repo({**GREEN, "consistency": "block"})
        r.write("web/A.tsx", "<div style={{x: 1}}/>\n")
        code, _, err = r.hook("pre-bash", {"tool_input": {"command": "git add -A && git commit -m x"}})
        self.assertEqual(code, 2)
        self.assertIn("inline style", err)

    def test_green_and_ignored_are_silent(self):
        r = Repo({**GREEN, "checks": [{"glob": "*.py", "run": "true"}]})
        self.assertEqual(r.edit("src/app.py", "x = 2\n")[1], "")
        self.assertEqual(r.edit("README.md", "hi\n")[1], "")
        self.assertEqual(r.state()["touched"], ["src/app.py"])


class Stop(unittest.TestCase):
    def test_no_edits_no_run(self):
        r = Repo({"commands": {"test_fast": "touch RAN"}})
        r.hook("stop", {})
        self.assertFalse(os.path.exists(os.path.join(r.root, "RAN")))

    def test_green_tells_only_the_person_and_is_recorded(self):
        r = Repo(GREEN)
        r.edit("src/app.py", "x = 2\n")
        code, out, err = r.hook("stop", {})
        self.assertEqual((code, err), (0, ""))
        msg = json.loads(out)  # no decision, no context: nothing for the model to read
        self.assertEqual(list(msg), ["systemMessage"])
        self.assertIn("✅ tests green", msg["systemMessage"])
        self.assertEqual(r.hook("stop", {}), (0, "", ""))  # a tree already green says nothing
        st = r.state()
        self.assertEqual(st["touched"], [])
        self.assertEqual(st["green"]["tree"], gate.fingerprint(r.root))

    def test_red_blocks_twice_then_gives_up(self):
        r = Repo(GREEN)
        r.write("FAIL", "")
        r.edit("src/app.py", "x = 2\n")
        out1 = json.loads(r.hook("stop", {"stop_hook_active": False})[1])
        out2 = json.loads(r.hook("stop", {"stop_hook_active": True})[1])
        out3 = json.loads(r.hook("stop", {"stop_hook_active": True})[1])
        self.assertEqual(out1["decision"], "block")
        self.assertEqual(out2["decision"], "block")
        self.assertNotIn("decision", out3)
        self.assertIn("unverified", out3["systemMessage"])
        # Next turn, same failure: no new blocks.
        r.edit("src/app.py", "x = 3\n")
        out4 = json.loads(r.hook("stop", {"stop_hook_active": False})[1])
        self.assertNotIn("decision", out4)

    def test_expected_red_for_this_tree_only(self):
        r = Repo(GREEN)
        r.write("FAIL", "")
        r.edit("src/app.py", "x = 2\n")
        r.tool("expect-red")
        self.assertEqual(r.hook("stop", {})[1], "")
        r.edit("src/app.py", "x = 3\n")
        self.assertEqual(json.loads(r.hook("stop", {})[1])["decision"], "block")

    def test_environment_problem_is_unverified_not_blocked(self):
        r = Repo({"commands": {"test_fast": "echo 'connect ECONNREFUSED 127.0.0.1:5432'; exit 1"}})
        r.edit("src/app.py", "x = 2\n")
        out = json.loads(r.hook("stop", {})[1])
        self.assertNotIn("decision", out)
        self.assertIn("could not verify", out["systemMessage"])
        self.assertIn("unverified", r.state())

    def test_skip_env(self):
        r = Repo(GREEN)
        r.write("FAIL", "")
        r.edit("src/app.py", "x = 2\n")
        self.assertEqual(r.hook("stop", {}, SENSEI_SKIP="1")[1], "")


class Scan(unittest.TestCase):
    def diff(self, r):
        sh(r.root, "git", "add", "-A")
        return gate.staged_diff(r.root, False)

    def test_assert_removed(self):
        r = Repo(GREEN)
        r.write("tests/test_app.py", "def test_a():\n    assert 1 == 1\n")
        self.assertTrue(any("loses 1 assertion" in p for p in gate.scan(self.diff(r), {})))

    def test_assert_rewritten_is_fine(self):
        r = Repo(GREEN)
        r.write("tests/test_app.py", "def test_a():\n    assert 1 == 1\n    assert 3 == 3\n")
        self.assertEqual(gate.scan(self.diff(r), {}), [])

    def test_skip_and_deleted_test(self):
        r = Repo(GREEN)
        r.write("web/a.spec.ts", "it.skip('x', () => {})\n")
        os.remove(os.path.join(r.root, "tests/test_app.py"))
        probs = gate.scan(self.diff(r), {})
        self.assertTrue(any(".skip(" in p for p in probs), probs)
        self.assertTrue(any("deleted" in p for p in probs), probs)

    def test_silencers(self):
        r = Repo(GREEN)
        r.write("src/a.ts", "\n".join([
            "const a = b as any;",
            "const c = d as any; // upstream types miss this field",
            "// @ts-ignore",
            "// eslint-disable-next-line no-console -- CLI prints to stdout by design",
            "try { x() } catch {}",
            "",
        ]))
        probs = gate.scan(self.diff(r), {})
        self.assertEqual(sum("silencer" in p for p in probs), 2, probs)
        self.assertEqual(sum("empty catch" in p for p in probs), 1, probs)

    def test_debug_and_secret(self):
        r = Repo(GREEN)
        r.write("src/a.ts", "console.log(x)\nconst k = 'AKIAABCDEFGHIJKLMNOP'\n")
        probs = gate.scan(self.diff(r), {})
        self.assertTrue(any("debug leftover" in p for p in probs))
        secret = [p for p in probs if "secret" in p][0]
        self.assertNotIn("AKIAABCDEFGHIJKLMNOP", secret)
        self.assertEqual(len(gate.scan(self.diff(r), {"allow_debug": ["src/**"]})), 1)


class CommitGate(unittest.TestCase):
    def commit(self, r, cmd="git commit -m x", **env):
        return r.hook("pre-bash", {"tool_input": {"command": cmd}}, **env)

    def test_non_commit_ignored(self):
        r = Repo(GREEN)
        r.write("FAIL", "")
        self.assertEqual(r.hook("pre-bash", {"tool_input": {"command": "git status"}})[0], 0)

    def test_clean_small_commit_passes(self):
        r = Repo(GREEN)
        r.write("src/app.py", "x = 2\n")
        sh(r.root, "git", "add", "-A")
        self.assertEqual(self.commit(r)[0], 0)

    def test_red_tests_block(self):
        r = Repo(GREEN)
        r.write("src/app.py", "x = 2\n")
        r.write("FAIL", "")
        sh(r.root, "git", "add", "src/app.py")
        code, _, err = self.commit(r)
        self.assertEqual(code, 2)
        self.assertIn("fast tests are red", err)
        self.assertEqual(self.commit(r, "SENSEI_SKIP=1 git commit -m x")[0], 0)

    def test_add_and_commit_in_one_command(self):
        r = Repo(GREEN)
        r.write("src/app.py", "x = 2\n")
        r.write("src/new.py", "console = 1\n")
        r.write("FAIL", "")
        code, _, err = self.commit(r, "git add -A && git commit -m x")
        self.assertEqual(code, 2)
        self.assertIn("fast tests are red", err)

    def test_untracked_secret_seen_before_add(self):
        r = Repo(GREEN)
        r.write("src/keys.py", "k = 'AKIAABCDEFGHIJKLMNOP'\n")
        code, _, err = self.commit(r, "git add . && git commit -m keys")
        self.assertEqual(code, 2)
        self.assertIn("possible secret", err)

    def test_large_diff_needs_review(self):
        r = Repo({**GREEN, "review_threshold_lines": 5})
        r.write("src/app.py", "".join("x%d = %d\n" % (i, i) for i in range(10)))
        sh(r.root, "git", "add", "-A")
        code, _, err = self.commit(r)
        self.assertEqual(code, 2)
        self.assertIn("review", err)
        self.assertEqual(r.tool("mark-review")[0], 0)
        self.assertEqual(self.commit(r)[0], 0)

    def test_tests_wait_until_the_review_is_done(self):
        r = Repo({"commands": {"test_fast": "touch RAN"}, "review_threshold_lines": 5})
        r.write("src/app.py", "".join("x%d = %d\n" % (i, i) for i in range(10)))
        sh(r.root, "git", "add", "-A")
        code, _, err = self.commit(r)
        self.assertEqual(code, 2)
        self.assertIn("tests not run yet", err)
        self.assertFalse(os.path.exists(os.path.join(r.root, "RAN")))

    def test_shared_path_needs_review(self):
        r = Repo({**GREEN, "shared_paths": ["src/**"]})
        r.write("src/app.py", "x = 2\n")
        sh(r.root, "git", "add", "-A")
        self.assertEqual(self.commit(r)[0], 2)


class GitHooks(unittest.TestCase):
    def test_trailers(self):
        r = Repo(GREEN)
        self.assertEqual(r.tool("install-git-hooks")[0], 0)
        r.write("src/app.py", "x = 2\n")
        sh(r.root, "git", "add", "-A")
        sh(r.root, "git", "commit", "-q", "-m", "change", env=r.env({}))
        self.assertIn("Sensei-Verified: build,test", sh(r.root, "git", "log", "-1", "--format=%B"))

        r.write("src/app.py", "x = 3\n")
        r.write("FAIL", "")
        sh(r.root, "git", "add", "src/app.py")
        with self.assertRaises(subprocess.CalledProcessError):
            sh(r.root, "git", "commit", "-q", "-m", "red", env=r.env({}))
        sh(r.root, "git", "commit", "-q", "-m", "red", env=r.env({"SENSEI_SKIP": "1"}))
        self.assertIn("Sensei-Verified: skipped", sh(r.root, "git", "log", "-1", "--format=%B"))

        status = json.loads(r.tool("status")[1])
        self.assertEqual(status["commits_30d"], {"gated": 1, "skipped": 1, "ungated": 1})
        self.assertTrue(all(status["git_hooks"].values()))

    def test_existing_hook_untouched_without_append(self):
        r = Repo(GREEN)
        r.write(".git/hooks/pre-commit", "#!/bin/sh\necho mine\n")
        self.assertEqual(r.tool("install-git-hooks")[0], 3)
        self.assertEqual(r.tool("install-git-hooks", "--append")[0], 0)
        with open(os.path.join(r.root, ".git/hooks/pre-commit")) as f:
            text = f.read()
        self.assertIn("echo mine", text)
        self.assertIn(gate.TAG, text)


class SessionStart(unittest.TestCase):
    def test_context(self):
        r = Repo(GREEN)
        r.write(".home/profile.md", "## Summary\n- Senior dev\n- Speak to them in: Turkish\n")
        principles = "".join("- P%d\n" % i for i in range(10))
        r.write(".sensei/taste.md", "## Principles\n" + principles)
        r.write(".sensei/now/main.md", "# Task\nIntent: ödeme ekranı\nDone when: x\nMust not break: y\n")
        today = datetime.date.today().isoformat()
        r.write(".sensei/audit.md", "- Date: %s\n## Top priorities\n1. [ ] open one\n2. [x] done one\n" % today)
        out = r.hook("session-start", {"source": "compact"})[1]
        self.assertIn("Speak to them in: Turkish", out)
        self.assertIn("- P9", out)
        self.assertNotIn("- P1\n", out)
        self.assertIn("Intent: ödeme ekranı", out)
        self.assertIn("open one", out)
        self.assertNotIn("done one", out)

    def test_stale_audit_and_no_config(self):
        r = Repo()
        r.write(".sensei/audit.md", "- Date: 2020-01-01\n## Top priorities\n1. old\n")
        self.assertEqual(r.hook("session-start", {})[1], "")

    def test_clip_keeps_lines_whole(self):
        text = "ğ" * 10 + "\n" + "ş" * 10
        self.assertEqual(gate.clip(text, 15), "ğ" * 10)


class Retro(unittest.TestCase):
    def test_facts_and_journal(self):
        r = Repo(GREEN)
        r.tool("install-git-hooks")
        tr = r.write(".home/t.jsonl", "\n".join(json.dumps({
            "type": "assistant", "timestamp": "2999-01-01T00:00:00Z",
            "message": {"id": "m%d" % (i % 2), "usage": {"input_tokens": 10, "output_tokens": 5,
                                                          "cache_read_input_tokens": 85}}})
            for i in range(3)) + "\n")
        r.hook("session-start", {"transcript_path": tr})
        r.write("FAIL", "")
        r.edit("src/app.py", "x = 2\n")
        r.hook("stop", {"stop_hook_active": False})
        os.remove(os.path.join(r.root, "FAIL"))
        r.hook("stop", {"stop_hook_active": True})
        sh(r.root, "git", "add", "-A")
        sh(r.root, "git", "commit", "-q", "-m", "c", env=r.env({}))

        facts = json.loads(r.tool("retro")[1])
        self.assertEqual(facts["size"], "small")
        self.assertEqual(facts["verified"], "build,test")
        self.assertEqual(facts["gate_events"], {"stop_block": 1})
        self.assertEqual(facts["tokens"]["total"], 200)  # two unique messages
        self.assertTrue(facts["clean"])

        code, row, _ = r.tool("retro", "--log", "repro test first paid off", "--type", "fix")
        self.assertEqual(code, 0)
        with open(os.path.join(r.home, "journal.md")) as f:
            line = f.read().strip()
        self.assertIn("| fix | small | build,test | 200 | repro test first paid off", line)
        self.assertEqual(json.loads(r.tool("retro")[1])["gate_events"], {})

    def test_off(self):
        r = Repo({**GREEN, "retro": "off"})
        self.assertEqual(json.loads(r.tool("retro")[1]), {"retro": "off"})


class Dogfood(unittest.TestCase):
    def test_report_fp_and_worktree_share_one_log(self):
        r = Repo(GREEN)
        r.tool("install-git-hooks")
        r.write("src/app.py", "x = 2\n")
        r.write("FAIL", "")
        sh(r.root, "git", "add", "src/app.py")
        self.assertEqual(r.hook("pre-bash", {"tool_input": {"command": "git commit -m x"}})[0], 2)
        self.assertEqual(r.tool("fp", "flaky", "test")[0], 0)
        sh(r.root, "git", "commit", "-q", "-m", "skip", env=r.env({"SENSEI_SKIP": "1"}))

        wt = os.path.join(r.root, ".home", "wt")
        sh(r.root, "git", "worktree", "add", "-q", wt, "-b", "side")
        with open(os.path.join(wt, "src", "app.py"), "w") as f:
            f.write("console.log(1)\n")
        sh(wt, "git", "add", "-A")
        p = subprocess.run([sys.executable, GATE, "pre-bash"], cwd=wt, env=r.env({}),
                           input=json.dumps({"cwd": wt, "tool_input": {"command": "git commit -m y"}}).encode(),
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.assertEqual(p.returncode, 2)

        rep = json.loads(r.tool("report")[1])
        self.assertEqual(rep["blocks"]["commit"], 2)
        self.assertEqual(rep["commit_block_kinds"], {"tests_red": 1, "debug": 1})
        self.assertEqual(rep["skips"], 1)
        self.assertEqual(rep["commits"]["skipped"], 1)
        self.assertEqual(rep["false_positives"], [{"detail": "flaky test", "kinds": ["tests_red"]}])
        self.assertEqual(rep["false_positive_rate"], 0.5)
        self.assertFalse(rep["criteria"]["no unverified commits"])
        self.assertTrue(rep["criteria"]["false positives <= 1/week"])


class TestValidity(unittest.TestCase):
    def setUp(self):
        self.r = Repo({"commands": {"test_fast": "python3 -m unittest discover -s tests -q"}})
        r = self.r
        r.write("calc.py", "def add(a, b):\n    return a - b\n")
        r.write("tests/test_app.py", "import unittest\nclass T(unittest.TestCase):\n    def test_ok(self):\n        self.assertTrue(True)\n")
        r.write("tests/__init__.py", "")
        sh(r.root, "git", "add", "-A")
        sh(r.root, "git", "commit", "-q", "-m", "base")
        self.base = sh(r.root, "git", "rev-parse", "HEAD").strip()
        r.write("calc.py", "def add(a, b):\n    return a + b\n")

    def validity(self):
        code, out, _ = self.r.tool("test-validity", "--base", self.base, PYTHONPATH=self.r.root)
        return code, json.loads(out)

    def test_valid_when_new_test_fails_on_base(self):
        self.r.write("tests/test_calc.py", "import unittest\nfrom calc import add\nclass C(unittest.TestCase):\n    def test_add(self):\n        self.assertEqual(add(2, 3), 5)\n")
        code, out = self.validity()
        self.assertEqual(out["tests"], ["tests/test_calc.py"])
        self.assertTrue(out["verdict"].startswith("valid"), out)
        self.assertEqual(code, 0)
        self.assertEqual(sh(self.r.root, "git", "worktree", "list").count("\n"), 1)

    def test_suspect_when_new_test_passes_on_base(self):
        self.r.write("tests/test_calc.py", "import unittest\nfrom calc import add\nclass C(unittest.TestCase):\n    def test_zero(self):\n        self.assertEqual(add(0, 0), 0)\n")
        code, out = self.validity()
        self.assertTrue(out["verdict"].startswith("suspect"), out)
        self.assertEqual(code, 1)


class TestValidityWithTestFiles(unittest.TestCase):
    def test_runs_only_the_new_test_files_with_the_checkouts_dependencies(self):
        r = Repo({"commands": {"test_fast": "touch FAST_RAN && false",
                               "test_files": "python3 -m unittest {files}"}})
        r.write(".gitignore", "node_modules/\nFAST_RAN\n")
        r.write("calc.py", "from helper import one\ndef add(a, b):\n    return a - b\n")
        os.makedirs(os.path.join(r.root, "node_modules"))
        r.write("node_modules/helper.py", "def one():\n    return 1\n")
        sh(r.root, "git", "add", "-A")
        sh(r.root, "git", "commit", "-q", "-m", "base")
        base = sh(r.root, "git", "rev-parse", "HEAD").strip()
        r.write("calc.py", "from helper import one\ndef add(a, b):\n    return a + b\n")
        r.write("test_calc.py", "import sys, os, unittest\nsys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'node_modules'))\n"
                "from calc import add\nclass C(unittest.TestCase):\n    def test_add(self):\n        self.assertEqual(add(2, 3), 5)\n")
        code, out, _ = r.tool("test-validity", "--base", base, PYTHONPATH=r.root)
        res = json.loads(out)
        self.assertTrue(res["verdict"].startswith("valid"), res)
        self.assertIn("AssertionError", res["base_output"])
        self.assertFalse(os.path.exists(os.path.join(r.root, "FAST_RAN")))
        self.assertTrue(os.path.exists(os.path.join(r.root, "node_modules", "helper.py")))
        self.assertEqual(sh(r.root, "git", "worktree", "list").count("\n"), 1)


class SubagentStop(unittest.TestCase):
    def test_agent_blocked_with_agent_wording(self):
        r = Repo(GREEN)
        r.write("FAIL", "")
        r.edit("src/app.py", "x = 2\n")
        msg = json.loads(r.hook("subagent-stop", {"stop_hook_active": False})[1])
        self.assertEqual(msg["decision"], "block")
        self.assertIn("final report", msg["reason"])
        self.assertEqual(json.loads(r.tool("report")[1])["blocks"]["agent"], 1)


class Metrics(unittest.TestCase):
    def test_journal_and_defects(self):
        r = Repo(GREEN)
        repo = os.path.basename(r.root)
        today = datetime.date.today().isoformat()
        r.write(".home/journal.md", "\n".join([
            "%s | %s | fix | small | build,test | 1000 | x" % (today, repo),
            "%s | %s | feature | large | ungated | 3000 | y" % (today, repo),
            "%s | %s | note | Track B | z" % (today, repo),
            "2000-01-01 | %s | fix | small | build,test | 9 | old" % repo,
            "%s | other | fix | small | build,test | 5 | other repo" % today,
        ]) + "\n")
        r.write(".sensei/defects.md", "# Defects\n\n## %s: NaN\n- Introduced: abc (gated)\n- Guard: lint rule: x\n\n## %s: crash\n- Introduced: def (ungated)\n- Guard: none\n" % (today, today))
        m = json.loads(r.tool("metrics")[1])
        self.assertEqual(m["work"], 2)
        self.assertEqual(m["verified_rate"], 0.5)
        self.assertEqual(m["tokens_per_work"], 2000)
        self.assertEqual(m["escaped_bugs"], {"gated": 1, "skipped": 0, "ungated": 1})
        self.assertEqual(m["escaped_with_new_guard"], 1)


if __name__ == "__main__":
    unittest.main()


class WindowsStatusLine(unittest.TestCase):
    """Claude Code runs a status line command in Git Bash on Windows, which eats backslashes."""

    def test_status_line_paths_suit_git_bash(self):
        from unittest import mock
        with mock.patch.object(gate.os, "name", "nt"):
            plain = gate.status_path(r"C:\Users\me\AppData\Local\Programs\Python\Python311\python.exe")
            spaced = gate.status_path(r"C:\Users\Jane Doe\.claude\sensei\statusline.py")
        self.assertEqual(plain, "C:/Users/me/AppData/Local/Programs/Python/Python311/python.exe")
        self.assertEqual(spaced, '"C:/Users/Jane Doe/.claude/sensei/statusline.py"')

    def test_git_bash_is_found_beside_git(self):
        isfile = {"/G/bin/bash.exe"}.__contains__
        for git in ("/G/cmd/git.exe", "/G/bin/git.exe", "/G/mingw64/bin/git.exe"):
            self.assertEqual(gate.git_bash({}, lambda name, g=git: g, isfile), "/G/bin/bash.exe", git)
        given = {"CLAUDE_CODE_GIT_BASH_PATH": "/D/bash.exe"}
        self.assertEqual(gate.git_bash(given, lambda name: None, {"/D/bash.exe"}.__contains__), "/D/bash.exe")
        self.assertIsNone(gate.git_bash({}, lambda name: None, isfile))


    def test_an_older_windows_install_gets_forward_slashes(self):
        from unittest import mock
        home = tempfile.mkdtemp()
        sensei = os.path.join(home, ".claude", "sensei")
        launcher = os.path.join(sensei, "statusline.py")
        os.makedirs(sensei)
        with open(launcher, "w", encoding="utf-8") as f:
            f.write("# 0.12.0 launcher\n")
        settings = os.path.join(home, ".claude", "settings.json")
        old = r"C:\Python311\python.exe " + launcher.replace("/", "\\")
        with open(settings, "w", encoding="utf-8") as f:
            json.dump({"statusLine": {"type": "command", "command": old, "padding": 0}}, f)
        with mock.patch.dict(os.environ, {"HOME": home, "SENSEI_HOME": sensei}), \
                mock.patch.object(gate.os, "name", "nt"):
            note = gate.upgrade_statusline()
        with open(settings, encoding="utf-8") as f:
            line = json.load(f)["statusLine"]
        self.assertEqual(line["command"], "C:/Python311/python.exe " + launcher)
        self.assertEqual(line["refreshInterval"], 5)
        self.assertIn("it runs on Windows", note)
        with open(launcher, encoding="utf-8") as f:
            self.assertIn("def git_bash(", f.read())
