import json
import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from test_gate import GATE, GREEN, Repo, gate, sh  # noqa: E402


def untracked_sensei(config):
    r = Repo(config)
    sh(r.root, "git", "rm", "-r", "-q", "--cached", ".sensei")
    with open(os.path.join(r.root, ".git", "info", "exclude"), "a") as f:
        f.write(".sensei/\n")
    sh(r.root, "git", "commit", "-q", "-m", "untrack sensei")
    r.wt = os.path.join(r.root, ".home", "wt")
    sh(r.root, "git", "worktree", "add", "-q", r.wt, "-b", "side")
    return r


def write(base, rel, text):
    path = os.path.join(base, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def pre_bash(r, cwd, command):
    p = subprocess.run([sys.executable, GATE, "pre-bash"], cwd=cwd, env=r.env({}),
                       input=json.dumps({"cwd": cwd, "tool_input": {"command": command}}).encode(),
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    return p.returncode, p.stderr.decode()


def big(n=10):
    return "".join("x%d = %d\n" % (i, i) for i in range(n))


class Worktree(unittest.TestCase):
    def test_worktree_uses_main_config(self):
        r = untracked_sensei(GREEN)
        self.assertFalse(os.path.exists(os.path.join(r.wt, ".sensei", "config.json")))
        write(r.wt, "src/app.py", "x = 2\n")
        write(r.wt, "FAIL", "")
        sh(r.wt, "git", "add", "src/app.py")
        code, err = pre_bash(r, r.wt, "git commit -m y")
        self.assertEqual(code, 2)
        self.assertIn("fast tests are red", err)

    def test_git_dash_c_and_cd_judge_the_worktree(self):
        r = untracked_sensei({**GREEN, "review_threshold_lines": 5})
        r.write("src/unrelated.py", big())
        write(r.wt, "src/app.py", "x = 2\n")
        sh(r.wt, "git", "add", "src/app.py")
        self.assertEqual(pre_bash(r, r.root, 'git -C "%s" commit -m y' % r.wt)[0], 0)
        self.assertEqual(pre_bash(r, r.root, "cd %s && git commit -m y" % r.wt)[0], 0)
        self.assertEqual(pre_bash(r, r.root, "git commit -m y")[0], 2)

    def test_green_in_main_carries_to_worktree_commit(self):
        r = untracked_sensei(GREEN)
        r.tool("install-git-hooks")
        r.edit("src/app.py", "x = 2\n")
        r.write("src/other.py", "y = 1\n")
        r.hook("stop", {"stop_hook_active": False})
        self.assertTrue(r.state().get("green_files"))

        write(r.wt, "src/app.py", "x = 2\n")
        write(r.wt, "FAIL", "")
        sh(r.wt, "git", "add", "src/app.py")
        self.assertEqual(pre_bash(r, r.root, "git -C %s commit -m y" % r.wt)[0], 0)
        sh(r.wt, "git", "commit", "-q", "-m", "carried", env=r.env({}))
        self.assertIn("Sensei-Verified: build,test,carried", sh(r.wt, "git", "log", "-1", "--format=%B"))

        write(r.wt, "src/app.py", "x = 3\n")
        sh(r.wt, "git", "add", "src/app.py")
        self.assertEqual(pre_bash(r, r.wt, "git commit -m z")[0], 2)

    def test_review_in_main_carries_to_worktree_commit(self):
        r = untracked_sensei({"commands": {}, "review_threshold_lines": 5})
        r.write("src/app.py", big())
        sh(r.root, "git", "add", "src/app.py")
        self.assertEqual(r.tool("mark-review")[0], 0)
        write(r.wt, "src/app.py", big())
        sh(r.wt, "git", "add", "src/app.py")
        self.assertEqual(pre_bash(r, r.wt, "git commit -m y")[0], 0)
        write(r.wt, "src/app.py", big(12))
        sh(r.wt, "git", "add", "src/app.py")
        code, err = pre_bash(r, r.wt, "git commit -m y")
        self.assertEqual(code, 2)
        self.assertIn("review", err)


class CommitScope(unittest.TestCase):
    def test_amend_with_nothing_staged_is_not_judged(self):
        r = Repo({**GREEN, "review_threshold_lines": 5})
        r.write("src/app.py", big())
        r.write("FAIL", "")
        self.assertEqual(r.hook("pre-bash", {"tool_input": {"command": "git commit --amend -m x"}})[0], 0)
        self.assertEqual(r.hook("pre-bash", {"tool_input": {"command": "git commit --amend -a"}})[0], 2)

    def test_add_with_paths_judges_only_those(self):
        r = Repo({"commands": {}, "review_threshold_lines": 5})
        r.write("src/unrelated.py", big())
        r.write("src/app.py", "x = 2\n")
        cmd = "git add src/app.py && git commit -m x"
        self.assertEqual(r.hook("pre-bash", {"tool_input": {"command": cmd}})[0], 0)
        cmd = "git add . && git commit -m x"
        self.assertEqual(r.hook("pre-bash", {"tool_input": {"command": cmd}})[0], 2)

    def test_heredoc_message_is_not_a_path(self):
        calls = gate.git_calls("git commit -m \"$(cat <<'EOF'\nfix: a; b\nEOF\n)\"", ".")
        self.assertEqual(calls[0][1], "commit")

    def test_git_calls_follow_cd_and_dash_c(self):
        calls = gate.git_calls('cd sub && git -c a=b -C "x y" add f.py; git commit -m m', "/r")
        self.assertEqual([(os.path.normpath(d), s) for d, s, _ in calls],
                         [(os.path.normpath("/r/sub/x y"), "add"), (os.path.normpath("/r/sub"), "commit")])


class HookRepair(unittest.TestCase):
    def test_missing_hook_reinstalled_at_session_start(self):
        r = Repo(GREEN)
        r.tool("install-git-hooks")
        os.remove(os.path.join(r.root, ".git", "hooks", "prepare-commit-msg"))
        _, out, _ = r.hook("session-start", {"source": "startup"})
        self.assertIn("reinstalled: prepare-commit-msg", out)
        self.assertTrue(json.loads(r.tool("status")[1])["git_hooks"]["prepare-commit-msg"])

    def test_foreign_hook_is_reported_not_touched(self):
        r = Repo(GREEN)
        r.write(".git/hooks/pre-commit", "#!/bin/sh\necho mine\n")
        _, out, _ = r.hook("session-start", {"source": "startup"})
        self.assertIn("without sensei: pre-commit", out)
        with open(os.path.join(r.root, ".git", "hooks", "pre-commit")) as f:
            self.assertNotIn(gate.TAG, f.read())


class RetroOnce(unittest.TestCase):
    def test_second_log_for_same_commit_is_refused(self):
        r = Repo(GREEN)
        r.write("src/app.py", "x = 2\n")
        sh(r.root, "git", "add", "-A")
        sh(r.root, "git", "commit", "-q", "-m", "c")
        self.assertEqual(r.tool("retro", "--log", "one")[0], 0)
        code, out, _ = r.tool("retro", "--log", "one")
        self.assertEqual(code, 0)
        self.assertIn("already logged", out)
        with open(os.path.join(r.home, "journal.md")) as f:
            self.assertEqual(len(f.read().strip().splitlines()), 1)

    def test_ref_reads_another_commit(self):
        r = untracked_sensei(GREEN)
        write(r.wt, "src/app.py", "x = 2\ny = 3\n")
        sh(r.wt, "git", "add", "-A")
        sh(r.wt, "git", "commit", "-q", "-m", "side work")
        facts = json.loads(r.tool("retro", "--ref", "side")[1])
        self.assertEqual(facts["changed"], {"files": 1, "lines": 3})


if __name__ == "__main__":
    unittest.main()
