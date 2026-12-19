"""Regression tests for 0.11 hardening: parallel hooks, broken config, git hooks that outlive
the plugin, test runs that leave files behind, and commit command parsing."""

import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from test_gate import GATE, GREEN, Repo, gate, sh  # noqa: E402


def trailer(r):
    return sh(r.root, "git", "log", "-1", "--format=%(trailers:key=Sensei-Verified,valueonly)").strip()


class ParallelHooks(unittest.TestCase):
    def test_parallel_edits_lose_nothing(self):
        r = Repo({**GREEN, "checks": [{"glob": "*.py", "run": "sleep 0.3; exit 1"}]})
        procs = []
        for i in range(8):
            path = r.write("src/f%d.py" % i, "v = %d\n" % i)
            payload = json.dumps({"cwd": r.root, "tool_input": {"file_path": path}}).encode()
            procs.append(subprocess.Popen([sys.executable, GATE, "check-edit"], cwd=r.root, env=r.env({}),
                                          stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                          stderr=subprocess.PIPE))
            procs[-1].stdin.write(payload)
            procs[-1].stdin.close()
        errors = []
        for p in procs:
            p.wait()
            errors.append(p.stderr.read().decode())
            p.stdout.close()
            p.stderr.close()
        self.assertEqual([e for e in errors if e], [])
        st = r.state()
        self.assertEqual(sorted(st["touched"]), sorted("src/f%d.py" % i for i in range(8)))
        self.assertEqual(st["events"]["edit_red"], 8)

    def test_save_state_uses_its_own_temp_file(self):
        r = Repo(GREEN)
        gate.save_state(r.root, {"a": 1})
        names = os.listdir(os.path.join(r.root, ".sensei", "state"))
        self.assertEqual([n for n in names if n.endswith(".tmp")], [])
        self.assertEqual(gate.load_state(r.root), {"a": 1})


class BrokenConfig(unittest.TestCase):
    def broken(self):
        r = Repo(GREEN)
        r.write(".sensei/config.json", '{"commands": {"test_fast": "true",}}')
        return r

    def test_session_start_says_gates_are_off(self):
        out = self.broken().hook("session-start", {"source": "startup"})[1]
        self.assertIn("not valid JSON", out)
        self.assertIn("gates are OFF", out)

    def test_status_names_the_problem(self):
        st = json.loads(self.broken().tool("status")[1])
        self.assertFalse(st["setup"])
        self.assertIn("not valid JSON", st["config_problems"][0])

    def test_editing_it_badly_is_reported_at_once(self):
        r = self.broken()
        code, out, _ = r.hook("check-edit", {"tool_input": {"file_path": os.path.join(r.root, ".sensei/config.json")}})
        self.assertEqual(code, 0)
        msg = json.loads(out)
        self.assertEqual(msg["decision"], "block")
        self.assertIn("not valid JSON", msg["reason"])
        r.write(".sensei/config.json", json.dumps(GREEN))
        self.assertEqual(r.hook("check-edit", {"tool_input": {"file_path": os.path.join(r.root, ".sensei/config.json")}})[1], "")

    def test_commit_is_not_checked_and_says_so(self):
        r = self.broken()
        r.write("src/app.py", "x = 2\n")
        sh(r.root, "git", "add", "-A")
        code, out, _ = r.hook("pre-bash", {"tool_input": {"command": "git commit -m x"}})
        self.assertEqual(code, 0)
        self.assertIn("commit not checked", json.loads(out)["systemMessage"])

    def test_git_hook_lets_the_commit_through_with_a_note(self):
        r = Repo(GREEN)
        r.tool("install-git-hooks")
        r.write(".sensei/config.json", "{oops")
        r.write("src/app.py", "x = 2\n")
        sh(r.root, "git", "add", "-A")
        p = subprocess.run(["git", "commit", "-q", "-m", "c"], cwd=r.root, env=r.env({}),
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.assertEqual(p.returncode, 0)
        self.assertIn("commit not checked", p.stderr.decode())

    def test_byte_order_mark_is_fine(self):
        r = Repo()
        os.makedirs(os.path.join(r.root, ".sensei"))
        with open(os.path.join(r.root, ".sensei", "config.json"), "w", encoding="utf-8-sig") as f:
            json.dump(GREEN, f)
        self.assertEqual(gate.read_config(r.root), (GREEN, []))

    def test_wrong_types_are_dropped_and_named(self):
        cfg, problems = gate.clean_config({
            "comands": {}, "commands": {"test_fast": 5, "test": "pytest"},
            "checks": [{"glob": "*.py"}, {"glob": "*.ts", "run": "eslint {file}"}],
            "shared_paths": "src/Shared/**", "timeouts": {"test_fast": 1200, "check": "x"},
            "gates": {"stopp": False, "commit": "no"}, "review_threshold_lines": "many",
            "consistency": "loud",
        })
        text = "\n".join(problems)
        self.assertIn("did you mean `commands`", text)
        self.assertIn("`commands.test_fast`", text)
        self.assertIn("`checks[0]`", text)
        self.assertIn("hook stops at 900s", text)
        self.assertIn("`timeouts.check`", text)
        self.assertIn("unknown gate `gates.stopp`", text)
        self.assertIn("`gates.commit` must be true or false", text)
        self.assertIn("`review_threshold_lines`", text)
        self.assertIn("`consistency`", text)
        self.assertEqual(cfg["commands"], {"test": "pytest"})
        self.assertEqual(cfg["checks"], [{"glob": "*.ts", "run": "eslint {file}"}])
        self.assertEqual(cfg["shared_paths"], ["src/Shared/**"])
        self.assertEqual(cfg["timeouts"], {"test_fast": 1200})
        self.assertEqual(cfg["gates"], {})
        self.assertNotIn("review_threshold_lines", cfg)

    def test_bad_checks_do_not_crash_the_edit_hook(self):
        r = Repo({**GREEN, "checks": {"glob": "*.py", "run": "false"}})
        code, out, err = r.edit("src/app.py", "x = 2\n")
        self.assertEqual((code, err), (0, ""))
        self.assertIn("`checks` must be a list", r.hook("session-start", {"source": "startup"})[1])

    def test_edit_gate_can_be_turned_off(self):
        r = Repo({**GREEN, "gates": {"edit": False}, "checks": [{"glob": "*.py", "run": "false"}]})
        self.assertEqual(r.edit("src/app.py", "x = 2\n")[1], "")


class GitHooksOutliveThePlugin(unittest.TestCase):
    def test_commit_goes_through_when_gate_py_is_gone(self):
        r = Repo(GREEN)
        tmp = tempfile.mkdtemp()
        copy = os.path.join(tmp, "gate.py")
        shutil.copy(GATE, copy)
        env = {k: v for k, v in r.env({"HOME": tmp}).items() if k != "SENSEI_GATE"}
        subprocess.run([sys.executable, copy, "install-git-hooks"], cwd=r.root, env=env, check=True,
                       stdout=subprocess.PIPE)
        shutil.rmtree(tmp)
        r.write("src/app.py", "x = 2\n")
        sh(r.root, "git", "add", "-A")
        p = subprocess.run(["git", "commit", "-q", "-m", "after uninstall"], cwd=r.root, env=env,
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.assertEqual(p.returncode, 0, p.stderr.decode())
        self.assertIn("commit not checked", p.stderr.decode())

    def test_outdated_block_is_updated_at_session_start(self):
        r = Repo(GREEN)
        r.write(".git/hooks/pre-commit", "#!/bin/sh\necho mine\n\n%s start\nold body\n%s end\n" % (gate.TAG, gate.TAG))
        self.assertEqual(json.loads(r.tool("status")[1])["git_hooks_outdated"], ["pre-commit"])
        out = r.hook("session-start", {"source": "startup"})[1]
        self.assertNotIn("reinstalled: pre-commit", out)
        with open(os.path.join(r.root, ".git/hooks/pre-commit"), encoding="utf-8") as f:
            text = f.read()
        self.assertIn("echo mine", text)
        self.assertNotIn("old body", text)
        self.assertEqual(text.count(gate.TAG + " start"), 1)
        self.assertNotIn("git_hooks_outdated", json.loads(r.tool("status")[1]))

    def test_committed_hooks_folder_is_left_alone(self):
        r = Repo(GREEN)
        r.write(".githooks/pre-commit", "#!/bin/sh\n%s start\nold body\n%s end\n" % (gate.TAG, gate.TAG))
        sh(r.root, "git", "config", "core.hooksPath", ".githooks")
        sh(r.root, "git", "add", "-A")
        sh(r.root, "git", "commit", "-q", "-m", "hooks", env=r.env({"SENSEI_SKIP": "1"}))
        r.hook("session-start", {"source": "startup"})
        with open(os.path.join(r.root, ".githooks/pre-commit"), encoding="utf-8") as f:
            self.assertIn("old body", f.read())
        self.assertFalse(os.path.exists(os.path.join(r.root, ".githooks/prepare-commit-msg")))

    def test_remove_takes_out_only_sensei(self):
        r = Repo(GREEN)
        r.write(".git/hooks/pre-commit", "#!/bin/sh\necho mine\n")
        r.tool("install-git-hooks", "--append")
        code, out, _ = r.tool("install-git-hooks", "--remove")
        self.assertEqual(code, 0)
        self.assertIn("pre-commit", out)
        with open(os.path.join(r.root, ".git/hooks/pre-commit"), encoding="utf-8") as f:
            self.assertEqual(f.read(), "#!/bin/sh\necho mine\n")
        self.assertFalse(os.path.exists(os.path.join(r.root, ".git/hooks/prepare-commit-msg")))

    def test_internal_error_in_git_hook_fails_open(self):
        saved = gate.TOOLS["git-pre-commit"]
        gate.TOOLS["git-pre-commit"] = lambda _a: 1 // 0
        err = io.StringIO()
        try:
            with contextlib.redirect_stderr(err):
                self.assertEqual(gate.main(["gate.py", "git-pre-commit"]), 0)
        finally:
            gate.TOOLS["git-pre-commit"] = saved
        self.assertIn("commit not checked", err.getvalue())


class TreeAfterTheRun(unittest.TestCase):
    def test_log_left_by_the_tests_keeps_the_trailer(self):
        r = Repo({"commands": {"test_fast": "date > test-output.log"}})
        r.tool("install-git-hooks")
        r.write("src/app.py", "x = 2\n")
        sh(r.root, "git", "add", "src/app.py")
        sh(r.root, "git", "commit", "-q", "-m", "one", env=r.env({}))
        self.assertEqual(trailer(r), "build,test")
        self.assertEqual(json.loads(r.tool("status")[1])["test_leftovers"], ["test-output.log"])
        r.write("src/app.py", "x = 3\n")
        sh(r.root, "git", "add", "src/app.py")
        sh(r.root, "git", "commit", "-q", "-m", "two", env=r.env({}))
        self.assertEqual(trailer(r), "build,test")

    def test_code_written_by_the_run_is_not_counted_as_verified(self):
        r = Repo({"commands": {"test_fast": "echo 'y = 1' > src/generated.py"}})
        r.tool("install-git-hooks")
        r.write("src/app.py", "x = 2\n")
        sh(r.root, "git", "add", "src/app.py")
        sh(r.root, "git", "commit", "-q", "-m", "one", env=r.env({}))
        self.assertEqual(trailer(r), "")
        self.assertEqual(json.loads(r.tool("status")[1])["changed_during_test"], ["src/generated.py"])

    def test_state_files_do_not_change_the_tree(self):
        r = Repo(GREEN)
        os.remove(os.path.join(r.root, ".sensei", ".gitignore"))
        before = gate.fingerprint(r.root)
        gate.save_state(r.root, {"x": 1})
        r.write(".sensei/now/main.md", "# Task\n")
        self.assertEqual(gate.fingerprint(r.root), before)

    def test_edit_during_the_run_keeps_the_file_unverified(self):
        r = Repo({"commands": {"test_fast": "echo 'x = 9' > src/app.py"}})
        r.edit("src/app.py", "x = 2\n")
        self.assertNotIn("decision", r.hook("stop", {})[1])
        self.assertEqual(r.state()["touched"], ["src/app.py"])


class CommitParsing(unittest.TestCase):
    def red(self):
        r = Repo(GREEN)
        r.write("src/app.py", "x = 2\n")
        r.write("FAIL", "")
        sh(r.root, "git", "add", "src/app.py")
        return r

    def code(self, r, cmd):
        return r.hook("pre-bash", {"tool_input": {"command": cmd}})[0]

    def test_words_that_are_not_a_commit(self):
        r = self.red()
        self.assertEqual(self.code(r, 'echo "remember to git commit -m x"'), 0)
        self.assertEqual(self.code(r, "git commit-tree HEAD^{tree} -m x"), 0)
        self.assertEqual(self.code(r, "grep -r 'git commit' docs/"), 0)

    def test_commits_behind_prefixes_and_shells(self):
        r = self.red()
        for cmd in ('bash -c "git commit -m x"', "if git commit -m x; then echo ok; fi",
                    "(cd src && git commit -m x)", "time git commit -m x", "env GIT_TRACE=0 git commit -m x"):
            self.assertEqual(self.code(r, cmd), 2, cmd)


class CheckEditRobustness(unittest.TestCase):
    def test_check_that_cannot_run_is_reported_once_per_session(self):
        r = Repo({**GREEN, "checks": [{"glob": "*.py", "run": "no-such-linter-xyz {file}"}]})
        msg = json.loads(r.edit("src/app.py", "x = 2\n")[1])
        self.assertIn("could not run", msg["systemMessage"])
        self.assertEqual(r.edit("src/app.py", "x = 3\n")[1], "")
        r.hook("session-start", {"source": "startup"})
        self.assertIn("could not run", json.loads(r.edit("src/app.py", "x = 4\n")[1])["systemMessage"])

    def test_checks_stop_before_the_hook_would_be_killed(self):
        r = Repo({**GREEN, "checks": [{"glob": "*.py", "run": "sleep 2; touch .home/ONE"},
                                      {"glob": "*.py", "run": "touch .home/TWO"}]})
        os.makedirs(os.path.join(r.root, ".home"), exist_ok=True)
        path = r.write("src/app.py", "x = 2\n")
        saved = gate.EDIT_BUDGET
        gate.EDIT_BUDGET = 3
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                gate.cmd_check_edit({"cwd": r.root, "tool_input": {"file_path": path}})
        finally:
            gate.EDIT_BUDGET = saved
        self.assertTrue(os.path.exists(os.path.join(r.root, ".home", "ONE")))
        self.assertFalse(os.path.exists(os.path.join(r.root, ".home", "TWO")))

    def test_notebook_edits_count(self):
        r = Repo(GREEN)
        path = r.write("nb/analysis.ipynb", "{}\n")
        r.hook("check-edit", {"tool_name": "NotebookEdit", "tool_input": {"notebook_path": path}})
        self.assertEqual(r.state()["touched"], ["nb/analysis.ipynb"])

    def test_missing_cwd_is_an_environment_problem(self):
        r = Repo({**GREEN, "checks": [{"glob": "*.py", "cwd": "nope", "run": "false"}]})
        msg = json.loads(r.edit("src/app.py", "x = 2\n")[1])
        self.assertNotIn("decision", msg)
        self.assertIn("does not exist", msg["systemMessage"])


class Hygiene(unittest.TestCase):
    def test_event_log_is_rotated(self):
        r = Repo(GREEN)
        saved = gate.EVENTS_MAX_BYTES
        gate.EVENTS_MAX_BYTES = 2000
        try:
            for i in range(60):
                gate.log_event(r.root, "stop_block", "x" * 40)
        finally:
            gate.EVENTS_MAX_BYTES = saved
        path = os.path.join(r.root, ".sensei", "state", "events.jsonl")
        self.assertLess(os.path.getsize(path), 2200)
        self.assertTrue(all(json.loads(l)["event"] == "stop_block" for l in open(path, encoding="utf-8")))

    def test_windows_quoting(self):
        saved = gate.os.name
        try:
            gate.os.name = "nt"
            self.assertEqual(gate.quote_arg("src/My File.cs"), '"src/My File.cs"')
            self.assertEqual(gate.quote_arg("src/a.cs"), "src/a.cs")
        finally:
            gate.os.name = saved
        self.assertEqual(gate.quote_arg("src/My File.cs"), "'src/My File.cs'")

    def test_retro_in_a_worktree_logs_the_main_repo(self):
        from test_worktree import untracked_sensei
        r = untracked_sensei(GREEN)
        with open(os.path.join(r.wt, "src", "app.py"), "w") as f:
            f.write("x = 5\n")
        sh(r.wt, "git", "add", "-A")
        sh(r.wt, "git", "commit", "-q", "-m", "side")
        p = subprocess.run([sys.executable, GATE, "retro", "--log", "ok"], cwd=r.wt, env=r.env({}),
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.assertEqual(p.returncode, 0, p.stderr.decode())
        self.assertIn("| %s |" % os.path.basename(r.root), p.stdout.decode())


if __name__ == "__main__":
    unittest.main()
