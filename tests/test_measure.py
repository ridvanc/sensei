"""Measurement: flaky tests, gate time, slow fast tests, escaped-bug records."""

import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from test_gate import Repo, gate, sh  # noqa: E402

FLAKY = {"commands": {"test_fast": "test ! -f .home/FLAKY"}}


class Flaky(unittest.TestCase):
    def test_red_then_green_on_the_same_tree_is_counted(self):
        r = Repo(FLAKY)
        os.makedirs(os.path.join(r.root, ".home"), exist_ok=True)
        r.write(".home/FLAKY", "")
        r.edit("src/app.py", "x = 2\n")
        self.assertEqual(json.loads(r.hook("stop", {})[1])["decision"], "block")
        os.remove(os.path.join(r.root, ".home", "FLAKY"))
        self.assertNotIn("decision", r.hook("stop", {"stop_hook_active": True})[1])
        self.assertEqual(r.state()["events"].get("flaky"), 1)
        self.assertEqual(json.loads(r.tool("report")[1])["flaky_tests"], 1)
        self.assertEqual(json.loads(r.tool("status")[1])["flaky_30d"], 1)

    def test_a_fix_is_not_flaky(self):
        r = Repo(FLAKY)
        os.makedirs(os.path.join(r.root, ".home"), exist_ok=True)
        r.write(".home/FLAKY", "")
        r.edit("src/app.py", "x = 2\n")
        r.hook("stop", {})
        os.remove(os.path.join(r.root, ".home", "FLAKY"))
        r.edit("src/app.py", "x = 3\n")
        r.hook("stop", {"stop_hook_active": True})
        self.assertNotIn("flaky", r.state().get("events", {}))


class GateTime(unittest.TestCase):
    def test_time_and_durations_are_recorded(self):
        r = Repo({"commands": {"test_fast": "sleep 0.2"}})
        r.edit("src/app.py", "x = 2\n")
        r.hook("stop", {})
        st = r.state()
        self.assertGreaterEqual(st["gate_seconds"], 0.2)
        self.assertEqual(len(st["timings"]["test_fast"]), 1)
        sh(r.root, "git", "add", "-A")
        sh(r.root, "git", "commit", "-q", "-m", "c")
        self.assertGreaterEqual(json.loads(r.tool("retro")[1])["gate_seconds"], 0)
        r.tool("retro", "--log", "ok")
        self.assertNotIn("gate_seconds", r.state())

    def test_slow_fast_test_gets_one_hint(self):
        cfg = {"commands": {"test_fast": "x"}}
        slow = {"timings": {"test_fast": [200, 190, 210]}}
        self.assertIn("test_files", gate.slow_test_note(cfg, slow))
        self.assertEqual(gate.slow_test_note(cfg, {"timings": {"test_fast": [20, 30, 25]}}), "")
        self.assertEqual(gate.slow_test_note(cfg, {"timings": {"test_fast": [200, 300]}}), "")
        with_files = {"commands": {"test_fast": "x", "test_files": "y {files}"}}
        self.assertEqual(gate.slow_test_note(with_files, slow), "")

    def test_status_shows_the_median(self):
        r = Repo({"commands": {"test_fast": "true"}})
        gate.save_state(r.root, {"timings": {"test_fast": [10, 50, 30]}})
        self.assertEqual(json.loads(r.tool("status")[1])["fast_test_seconds"], 30)


class Defects(unittest.TestCase):
    def repo(self):
        r = Repo({"commands": {"test_fast": "true"}})
        r.tool("install-git-hooks")
        r.write("src/calc.py", "def ratio(a, b):\n    return a / b\n")
        sh(r.root, "git", "add", "-A")
        sh(r.root, "git", "commit", "-q", "-m", "feat: ratio", env=r.env({}))
        r.write("src/other.py", "y = 1\n")
        sh(r.root, "git", "add", "-A")
        sh(r.root, "git", "commit", "-q", "-m", "skipped one", env=r.env({"SENSEI_SKIP": "1"}))
        return r

    def test_origin_names_the_commit_and_its_gate(self):
        r = self.repo()
        out = r.tool("origin", "src/calc.py:2")[1]
        self.assertIn("feat: ratio", out)
        self.assertIn("[gated: build,test]", out)
        self.assertIn("[skipped]", r.tool("origin", "src/other.py:1")[1])
        self.assertIn("[ungated]", r.tool("origin", "src/app.py:1")[1])
        self.assertEqual(r.tool("origin", "src/calc.py")[0], 64)

    def test_defect_entries_are_newest_first_and_counted(self):
        r = self.repo()
        code, out, err = r.tool("defect", "ratio is NaN for an empty partner", "--at", "src/calc.py:2",
                                "--test", "test_ratio_empty")
        self.assertEqual(code, 0, err)
        self.assertIn("(gated: build,test)", out)
        self.assertIn("Missed by: no test for this case", out)
        sha = sh(r.root, "git", "rev-parse", "--short=7", "HEAD").strip()
        r.tool("defect", "crash on save", "--introduced", sha, "--guard", "check: ruff")
        with open(os.path.join(r.root, ".sensei", "defects.md"), encoding="utf-8") as f:
            text = f.read()
        self.assertTrue(text.startswith("# Defects\n"))
        self.assertLess(text.index("crash on save"), text.index("ratio is NaN"))
        self.assertIn("- Missed by: gate skipped", text)
        m = json.loads(r.tool("metrics")[1])
        self.assertEqual(m["escaped_bugs"], {"gated": 1, "skipped": 1, "ungated": 0})
        self.assertEqual(m["escaped_with_new_guard"], 1)

    def test_origin_reads_the_working_tree_and_defect_reads_head(self):
        r = self.repo()
        r.write("src/calc.py", "def ratio(a, b):\n    return a / b if b else 0\n# new\n")
        self.assertIn("uncommitted", r.tool("origin", "src/calc.py:3")[1])
        self.assertIn("uncommitted", r.tool("origin", "src/calc.py:2")[1])
        code, out, err = r.tool("defect", "division by zero", "--at", "src/calc.py:2")
        self.assertEqual(code, 0, err)
        self.assertIn("(gated: build,test)", out)
        sub = os.path.join(r.root, "src")
        out = sh(sub, sys.executable, gate.__file__, "origin", "calc.py:1")
        self.assertIn("feat: ratio", out)

    def test_unknown_commit_is_refused(self):
        r = self.repo()
        self.assertEqual(r.tool("defect", "x", "--introduced", "deadbeef")[0], 1)
        self.assertEqual(r.tool("defect", "no source given")[0], 64)


class ReviewMarks(unittest.TestCase):
    def test_old_marks_are_pruned(self):
        import tempfile
        d = tempfile.mkdtemp()
        old, fresh = os.path.join(d, "a" * 40), os.path.join(d, "b" * 40)
        for path in (old, fresh):
            open(path, "w").close()
        past = gate.time.time() - (gate.REVIEW_KEEP_DAYS + 1) * 86400
        os.utime(old, (past, past))
        gate.prune_reviews(d)
        self.assertFalse(os.path.exists(old))
        self.assertTrue(os.path.exists(fresh))
        gate.prune_reviews(os.path.join(d, "missing"))


if __name__ == "__main__":
    unittest.main()
