import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from test_gate import Repo, gate  # noqa: E402

FILES = {"commands": {"test_fast": "echo full>> .home/RUNS", "test": "echo all>> .home/RUNS",
                      "test_files": "echo {files}>> .home/RUNS && test ! -f FAIL"}}


def repo():
    r = Repo(FILES)
    os.makedirs(os.path.join(r.root, ".home"), exist_ok=True)
    return r


def runs(r):
    path = os.path.join(r.root, ".home", "RUNS")
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        return [l.strip() for l in f.read().splitlines()]


class NewTestsOnly(unittest.TestCase):
    def test_code_change_without_tests_runs_nothing(self):
        r = repo()
        r.edit("src/app.py", "x = 2\n")
        self.assertEqual(r.hook("stop", {}), (0, "", ""))
        self.assertEqual(runs(r), [])
        self.assertEqual(r.state()["touched"], ["src/app.py"])

    def test_only_touched_tests_run_and_once_per_tree(self):
        r = repo()
        r.edit("src/app.py", "x = 2\n")
        r.edit("tests/test_new.py", "def test_n():\n    assert 1\n")
        r.hook("stop", {})
        self.assertEqual(runs(r), ["tests/test_new.py"])
        r.hook("stop", {})
        self.assertEqual(runs(r), ["tests/test_new.py"])
        self.assertNotIn("green", r.state())

    def test_red_new_test_blocks_with_its_command(self):
        r = repo()
        r.write("FAIL", "")
        r.edit("tests/test_new.py", "def test_n():\n    assert 0\n")
        out = json.loads(r.hook("stop", {})[1])
        self.assertEqual(out["decision"], "block")
        self.assertIn("echo tests/test_new.py>> .home/RUNS", out["reason"])

    def test_deleted_test_is_skipped(self):
        r = repo()
        r.edit("tests/test_gone.py", "x\n")
        os.remove(os.path.join(r.root, "tests", "test_gone.py"))
        r.hook("stop", {})
        self.assertEqual(runs(r), [])

    def test_names_and_dirs(self):
        cmd = gate.test_files_command('dotnet test --filter "{names}" && go test {dirs}', "/r",
                                      ["A.Tests/OrderTests.cs", "A.Tests/sub/PriceTests.cs"])
        self.assertIn('--filter "OrderTests|PriceTests"', cmd)
        self.assertIn("./A.Tests ./A.Tests/sub", cmd)


class LockedFiles(unittest.TestCase):
    def test_locked_build_output_is_environment(self):
        line = ('error MSB3027: Could not copy "a.dll" to "bin/a.dll". Exceeded retry count of 10. '
                'The file is locked by: "App (4776)"')
        self.assertTrue(gate.ENV_BROKEN.search(line))
        self.assertTrue(gate.ENV_BROKEN.search("The process cannot access the file because it is being used by another process."))
        self.assertFalse(gate.ENV_BROKEN.search("error CS0103: The name 'x' does not exist"))


class RunRecordsGreen(unittest.TestCase):
    def test_full_test_green_is_reused_by_commit_gate(self):
        r = repo()
        r.edit("src/app.py", "x = 2\n")
        code, out, _ = r.tool("run", "test")
        self.assertEqual(code, 0)
        self.assertIn("test: green", out)
        self.assertEqual(runs(r), ["all"])
        self.assertIn("green already", r.tool("run", "test")[1])
        self.assertIn("green already", r.tool("run", "test_fast")[1])
        self.assertEqual(runs(r), ["all"])
        self.assertEqual(r.state()["touched"], [])

    def test_unknown_key(self):
        self.assertEqual(repo().tool("run", "nope")[0], 1)


if __name__ == "__main__":
    unittest.main()
