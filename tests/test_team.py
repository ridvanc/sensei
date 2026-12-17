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


class LearnFrom(unittest.TestCase):
    def test_person_files_grouped_by_kind(self):
        r = Repo()
        env = r.env({"GIT_AUTHOR_NAME": "Ana Demir", "GIT_AUTHOR_EMAIL": "ana@example.com"})
        for i in range(3):
            r.write("web/screens/OrderList.tsx", "export const v = %d\n" % i)
            r.write("web/hooks/useListState.ts", "export const h = %d\n" % i if i < 2 else "export const h = 9\n")
            sh(r.root, "git", "add", "-A")
            sh(r.root, "git", "commit", "-q", "-m", "orders %d" % i, env=env)
        r.write("web/screens/Gone.tsx", "x\n")
        sh(r.root, "git", "add", "-A")
        sh(r.root, "git", "commit", "-q", "-m", "gone", env=env)
        sh(r.root, "git", "rm", "-q", "web/screens/Gone.tsx")
        sh(r.root, "git", "commit", "-q", "-m", "rm")
        r.write("web/screens/Mine.tsx", "x\n")
        sh(r.root, "git", "add", "-A")
        sh(r.root, "git", "commit", "-q", "-m", "mine")
        out = r.tool("learn-from", "ana")[1]
        self.assertIn("4 commits by 'ana'", out)
        self.assertIn("## component", out)
        self.assertIn("  3  web/screens/OrderList.tsx", out)
        self.assertIn("## hook", out)
        self.assertNotIn("Gone.tsx", out)
        self.assertNotIn("Mine.tsx", out)
        self.assertLess(out.index("## component"), out.index("## hook"))

    def test_non_ascii_commit_message_on_legacy_console(self):
        r = Repo()
        env = r.env({"GIT_AUTHOR_NAME": "Ana Demir", "GIT_AUTHOR_EMAIL": "ana@example.com"})
        r.write("web/screens/OrderList.tsx", "x\n")
        sh(r.root, "git", "add", "-A")
        sh(r.root, "git", "commit", "-q", "-m", "s\u0131ralama d\u00fczeltildi", env=env)
        code, out, err = r.tool("learn-from", "ana", PYTHONIOENCODING="cp1252", PYTHONUTF8="0")
        self.assertEqual(code, 0, err)
        self.assertIn("## recent commits", out)

    def test_unknown_author_lists_authors(self):
        out = Repo().tool("learn-from", "nobody")[1]
        self.assertIn("no commits by 'nobody'", out)
        self.assertIn("t <t@example.com>", out)


class PatternChecks(unittest.TestCase):
    TASTE = ("## Patterns\n"
             "- Lists keep filters in the URL. When: lists. How: useListState(). "
             "Check: `web/**/*List.tsx` ~ `useListState\\(`. Example: web/screens/OrderList.tsx (Ana).\n"
             "- Forms remember last values. When: forms. How: useLastValues().\n")

    def test_changed_file_missing_pattern_is_reported(self):
        r = Repo()
        r.write(".sensei/taste.md", self.TASTE)
        r.write("web/screens/OrderList.tsx", "const s = useListState()\n")
        r.write("web/screens/InvoiceList.tsx", "const s = useState()\n")
        r.write("web/screens/Detail.tsx", "x\n")
        out = r.tool("patterns")[1]
        self.assertIn("missing: web/screens/InvoiceList.tsx: Lists keep filters in the URL", out)
        self.assertNotIn("OrderList", out)
        self.assertNotIn("Detail", out)
        self.assertNotIn("Forms remember", out)
        self.assertEqual(r.tool("patterns", "--staged")[1].strip(), "ok")
        sh(r.root, "git", "add", "web/screens/InvoiceList.tsx")
        self.assertIn("InvoiceList", r.tool("patterns", "--staged")[1])
        self.assertEqual(r.tool("patterns", "web/screens/OrderList.tsx")[1].strip(), "ok")

    def test_bad_regex_is_named(self):
        r = Repo()
        r.write(".sensei/taste.md", "## Patterns\n- Broken. Check: `*.tsx` ~ `(`.\n")
        r.write("a.tsx", "x\n")
        self.assertIn("Broken: bad Check regex", r.tool("patterns")[1])


if __name__ == "__main__":
    unittest.main()
