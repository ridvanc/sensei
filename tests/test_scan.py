"""Commit scan rules on synthetic diffs: no git, milliseconds per case."""

import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "hooks"))
import gate  # noqa: E402


def diff(path, added=(), removed=(), hunks=None):
    """A -U0 diff for one file. `hunks` is a list of added-line lists, one per hunk."""
    out = ["diff --git a/%s b/%s" % (path, path), "--- a/%s" % path, "+++ b/%s" % path]
    if hunks is None:
        out.append("@@ -1,%d +1,%d @@" % (len(removed), len(added)))
        out += ["-" + l for l in removed] + ["+" + l for l in added]
    else:
        for i, block in enumerate(hunks):
            out.append("@@ -%d,0 +%d,%d @@" % (i * 10, i * 10, len(block)))
            out += ["+" + l for l in block]
    return "\n".join(out) + "\n"


def problems(*diffs, cfg=None):
    return gate.scan("".join(diffs), cfg or {})


class ConflictMarkers(unittest.TestCase):
    def test_markers_block(self):
        p = problems(diff("src/a.ts", ["<<<<<<< HEAD", "const a = 1;", "=======", "const a = 2;", ">>>>>>> main"]))
        self.assertEqual(sum("merge conflict marker" in x for x in p), 2, p)

    def test_lookalikes_pass(self):
        self.assertEqual(problems(diff("docs/a.md", ["Title", "=======", "<<<<<<<< not a marker"])), [])


class Secrets(unittest.TestCase):
    CASES = {
        "google": "const key = 'AIza" + "B" * 35 + "'",
        "stripe live": "stripe(" + "'sk_live_" + "a1" * 12 + "')",
        "slack webhook": "url = 'https://hooks.slack.com/services/T0123ABC/B0456DEF/" + "x" * 24 + "'",
        "npm token": "token: npm_" + "A" * 36,
        "npmrc": "//registry.npmjs.org/:_authToken=" + "f" * 36,
        "github fine-grained": "pat = github_pat_" + "a" * 70,
        "azure": "DefaultEndpointsProtocol=https;AccountName=x;AccountKey=" + "A" * 86 + "==",
        "aws secret": "aws_secret_access_key = " + "a" * 40,
    }

    def test_each_kind_is_caught_and_never_printed_whole(self):
        for name, line in self.CASES.items():
            p = problems(diff("src/config.ts", [line]))
            self.assertTrue(any("possible secret" in x for x in p), name)
            self.assertFalse(any(line in x for x in p), name)

    def test_placeholders_and_test_keys_pass(self):
        for line in ("//registry.npmjs.org/:_authToken=${NPM_TOKEN}", "stripe('sk_test_" + "a" * 24 + "')",
                     "const key = process.env.GOOGLE_KEY"):
            self.assertEqual(problems(diff("src/config.ts", [line])), [], line)

    def test_sensei_allow_passes_a_fixture_key(self):
        line = "const key = 'AIza" + "B" * 35 + "' // sensei-allow: public demo key"
        self.assertEqual(problems(diff("src/demo.ts", [line])), [])


    def test_the_storage_emulator_key_is_public(self):
        azurite = ("Eby8vdM02xNOcqFlqUwJPLlmEtlCDXJ1OUzFT50uSRZ6IFsuFq2UVErCz4I6tq/"
                   "K1SZFPTOtr/KBHBeksoGMGw==")
        line = '"Storage": "DefaultEndpointsProtocol=http;AccountName=devstoreaccount1;AccountKey=%s;"' % azurite
        self.assertEqual(problems(diff("src/Api/appsettings.Development.json", [line])), [])
        self.assertEqual(problems(diff(".env", ["AZURE_STORAGE_ACCESS_KEY=" + azurite])), [])
        real = line.replace(azurite, "Zq" + "x9Lk3" * 17 + "==")
        self.assertEqual(len(problems(diff("src/Api/appsettings.json", [real]))), 1)


class Docs(unittest.TestCase):
    def test_code_samples_in_docs_are_not_leftovers(self):
        sample = ["```js", "console.log(result)", "// eslint-disable-next-line", "try { run() } catch {}",
                  "breakpoint()", "except:", "pass", "```"]
        self.assertEqual(problems(diff("README.md", sample), diff("docs/debugging.rst", sample)), [])

    def test_docs_still_leak_secrets_and_conflicts(self):
        p = problems(diff("docs/setup.md", ["key: AKIA" + "Q" * 16, "<<<<<<< HEAD"]))
        self.assertEqual(len(p), 2, p)
        self.assertEqual(len(problems(diff("src/run.js", ["console.log(result)"]))), 1)


class EnvFiles(unittest.TestCase):
    def test_secret_values_in_env_files(self):
        p = problems(diff(".env", ["DB_PASSWORD=Sup3rSecretValue!", "PORT=8080", "LOG_LEVEL=debug"]))
        self.assertEqual(p, ["possible secret: .env: DB_PASSWORD=..."])
        self.assertEqual(len(problems(diff("api/.env.production", ["export API_TOKEN=abcdef1234567890"]))), 1)

    def test_templates_public_keys_placeholders_and_dev_defaults_pass(self):
        self.assertEqual(problems(diff(".env.example", ["DB_PASSWORD=Sup3rSecretValue!"])), [])
        self.assertEqual(problems(diff(".env", ["VITE_API_KEY=abcdef1234567890",
                                                "API_TOKEN=${API_TOKEN}", "DB_PASSWORD=postgres",
                                                "JWT_SECRET=<your-secret-here>", "SECRET_KEY=changeme-in-prod"])), [])


class TestFrameworks(unittest.TestCase):
    def test_more_test_paths(self):
        for path in ("cypress/e2e/login.cy.ts", "web/login.cy.tsx", "src/test/java/a/FooTest.java",
                     "app/FooTests.swift", "lib/FooTest.kt", "tests/FooTest.php", "test/app_test.exs"):
            self.assertTrue(gate.TEST_PATH.search(path), path)
        for path in ("src/Contest.ts", "src/latest.py", "src/attest/Foo.java"):
            self.assertFalse(gate.TEST_PATH.search(path), path)

    def test_more_skips(self):
        cases = {
            "web/login.cy.ts": "it.only('logs in', () => {})",
            "src/test/java/FooTest.java": "@Ignore",
            "tests/it.rs": "#[ignore]",
            "web/a.test.ts": "it.skipIf(isCI)('slow', () => {})",
            "pkg/a_test.go": "t.SkipNow()",
            "Tests/FooTests.cs": "[Explicit]",
            "tests/test_a.py": "@unittest.expectedFailure",
            "e2e/a.spec.ts": "test.fixme('flaky', async () => {})",
        }
        for path, line in cases.items():
            p = problems(diff(path, [line]))
            self.assertTrue(any("test weakened" in x for x in p), (path, p))

    def test_more_assertions_are_counted(self):
        for path, line in (("tests/math.rs", "    assert_eq!(add(2, 2), 4);"),
                           ("AppTests/AppTests.swift", "XCTAssertEqual(total, 4)"),
                           ("src/test/kotlin/FooTest.kt", "result shouldBe 4"),
                           ("src/test/java/FooTest.java", "verify(repo).save(order);")):
            p = problems(diff(path, removed=[line]))
            self.assertTrue(any("loses 1 assertion" in x for x in p), (path, p))


class DebugLeftovers(unittest.TestCase):
    def test_python_and_ruby_debuggers(self):
        for line in ("    breakpoint()", "import pdb; pdb.set_trace()", "    ipdb.set_trace()", "  binding.irb"):
            self.assertTrue(any("debug leftover" in x for x in problems(diff("src/a.py", [line]))), line)

    def test_tests_and_allowed_paths_may_print(self):
        self.assertEqual(problems(diff("tests/test_a.py", ["    breakpoint()"])), [])
        self.assertEqual(problems(diff("scripts/a.py", ["breakpoint()"]), cfg={"allow_debug": ["scripts/**"]}), [])


class EmptyCatch(unittest.TestCase):
    def test_python_two_line_except_pass(self):
        p = problems(diff("src/a.py", ["try:", "    run()", "except Exception:", "    pass"]))
        self.assertEqual(sum("empty catch" in x for x in p), 1, p)

    def test_a_reason_comment_lets_it_pass(self):
        for lines in (["except OSError:", "    pass  # the file may be gone already"],
                      ["except OSError:  # cleanup is best effort here", "    pass"],
                      ["} catch {} // retry happens on the next poll"]):
            self.assertEqual(problems(diff("src/a.py", lines)), [], lines)

    def test_lines_from_different_hunks_are_not_joined(self):
        self.assertEqual(problems(diff("src/a.ts", hunks=[["try { run() } catch (e) {"], ["}"]])), [])
        self.assertEqual(len(problems(diff("src/a.ts", hunks=[["try { run() } catch (e) {", "}"]]))), 1)


if __name__ == "__main__":
    unittest.main()
