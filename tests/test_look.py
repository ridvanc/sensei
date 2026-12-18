"""look.mjs: arguments and spec are checked before a browser or a dev server starts."""

import json
import os
import shutil
import subprocess
import tempfile
import unittest

LOOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts", "look.mjs")
NODE = shutil.which("node")


@unittest.skipUnless(NODE, "node is not installed")
class LookArguments(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir, True)

    def look(self, *args, spec=None):
        if spec is not None:
            with open(os.path.join(self.dir, "spec.json"), "w", encoding="utf-8") as f:
                f.write(spec if isinstance(spec, str) else json.dumps(spec))
        p = subprocess.run([NODE, LOOK, *args], cwd=self.dir, stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE, timeout=60)
        return p.returncode, p.stderr.decode()

    def test_usage(self):
        self.assertEqual(self.look()[0], 64)
        code, err = self.look("spec.json", "--only", spec={"baseUrl": "http://localhost:1"})
        self.assertEqual(code, 64)
        self.assertIn("--only needs a value", err)
        self.assertIn("unknown option --verbose", self.look("spec.json", "--verbose")[1])

    def test_every_spec_problem_at_once(self):
        spec = "\ufeff" + json.dumps({"states": [{"name": "a"}, {"name": "a"}, {"routes": []},
                                                 {"name": "b", "routes": [{"json": []}]}],
                                      "storageState": "nope.json"})
        code, err = self.look("spec.json", "--only", "a,zzz", spec=spec)
        self.assertEqual(code, 64)
        for part in ('"baseUrl" must be a full URL', '"a" is listed twice', 'every state needs a "name"',
                     'a route of "b" has no "url"', "storageState nope.json does not exist",
                     "no state named zzz"):
            self.assertIn(part, err)

    def test_broken_json_names_the_file(self):
        code, err = self.look("spec.json", spec='{"baseUrl": ')
        self.assertEqual(code, 64)
        self.assertIn("cannot read the spec spec.json", err)

    def test_missing_playwright_is_exit_3(self):
        code, err = self.look("spec.json", "--from", self.dir, spec={"baseUrl": "http://localhost:1"})
        self.assertEqual(code, 3)
        self.assertIn("Playwright not found", err)


if __name__ == "__main__":
    unittest.main()
