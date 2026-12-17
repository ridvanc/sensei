import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from test_gate import GREEN, Repo, sh  # noqa: E402
from test_worktree import untracked_sensei  # noqa: E402


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


class TeamRules(unittest.TestCase):
    def test_rule_is_added_once_and_reaches_every_session(self):
        r = Repo()
        code, out, _ = r.tool("rule", "Run related tests with --filter, never the whole suite", "--by", "ana")
        self.assertEqual(code, 0)
        self.assertIn("- Run related tests with --filter, never the whole suite (ana, ", out)
        self.assertIn("already a rule", r.tool("rule", "run related tests with --filter, never the whole suite")[1])
        r.tool("rule", "Ask before changing an API contract")
        body = read(os.path.join(r.root, ".sensei", "team.md"))
        self.assertEqual(body.count("- Run related tests"), 1)
        self.assertLess(body.index("Run related"), body.index("Ask before"))

        out = r.hook("session-start", {"source": "startup"})[1]
        self.assertIn("Team rules (.sensei/team.md)", out)
        self.assertIn("never the whole suite", out)
        self.assertIn("Ask before changing an API contract", out)

    def test_extends_brings_rules_from_another_repo(self):
        api = Repo()
        api.tool("rule", "API first, then regenerate the client types")
        ui = Repo()
        ui.write(".sensei/team.md", "# Team rules\n\n## Extends\n- %s\n\n## Rules\n- Strings go through t()\n"
                 % api.root.replace("\\", "/"))
        out = ui.hook("session-start", {"source": "startup"})[1]
        self.assertIn("API first, then regenerate the client types", out)
        self.assertIn("Strings go through t()", out)
        self.assertLess(out.index("API first"), out.index("Strings go"))
        self.assertIn("already a rule", ui.tool("rule", "API first, then regenerate the client types")[1])

    def test_taste_extends_too(self):
        api = Repo()
        api.write(".sensei/taste.md", "## Principles\n- Status says what is missing\n")
        ui = Repo(GREEN)
        ui.write(".sensei/taste.md", "## Extends\n- %s\n\n## Principles\n- Own principle\n"
                 % api.root.replace("\\", "/"))
        out = ui.hook("session-start", {"source": "startup"})[1]
        self.assertIn("Status says what is missing", out)
        self.assertIn("Own principle", out)

    def test_teammate_patterns_reach_another_repo(self):
        api = Repo()
        api.write(".sensei/taste.md", "## Patterns\n- Lists keep filters in the URL. When: any list. "
                  "How: useListState(). Example: screens/Orders.tsx (Ana).\n")
        ui = Repo(GREEN)
        ui.write(".sensei/taste.md", "## Extends\n- %s\n\n## Patterns\n- Forms remember last values. "
                 "When: create forms. How: useLastValues().\n" % api.root.replace("\\", "/"))
        out = ui.tool("taste")[1]
        self.assertIn("## Patterns", out)
        self.assertIn("Lists keep filters in the URL", out)
        self.assertIn("Forms remember last values", out)
        self.assertNotIn("Extends", out)
        self.assertIn("2 UX patterns", ui.hook("session-start", {"source": "startup"})[1])

    def test_taste_without_file(self):
        self.assertIn("craft learn", Repo().tool("taste")[1])

    def test_unshared_files_are_reported(self):
        r = Repo(GREEN)
        r.tool("rule", "One rule")
        out = r.hook("session-start", {"source": "startup"})[1]
        self.assertIn(".sensei/team.md not in git", out)
        sh(r.root, "git", "add", ".sensei/team.md")
        sh(r.root, "git", "commit", "-q", "-m", "team rules", env=r.env({"SENSEI_SKIP": "1"}))
        self.assertNotIn("not in git", r.hook("session-start", {"source": "startup"})[1])

    def test_worktree_reads_main_team_rules(self):
        r = untracked_sensei(GREEN)
        r.tool("rule", "Commit from a fresh branch")
        p_out = r.hook("session-start", {"source": "startup", "cwd": r.wt})[1]
        self.assertIn("Commit from a fresh branch", p_out)
        self.assertIn(".sensei/config.json", p_out)


if __name__ == "__main__":
    unittest.main()
