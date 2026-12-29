"""Tests for hooks/gate.py, the helper script the skills call. Run: python3 -m unittest discover -s tests"""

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


def sh(cwd, *args, env=None):
    return subprocess.run(args, cwd=cwd, env=env, check=True,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE).stdout.decode()


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


class Repo:
    def __init__(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = os.path.realpath(self.tmp.name)
        self.home = os.path.join(self.root, ".home")
        sh(self.root, "git", "init", "-q", "-b", "main")
        sh(self.root, "git", "config", "user.email", "t@example.com")
        sh(self.root, "git", "config", "user.name", "t")
        self.write(".gitignore", ".home/\n")
        self.write("src/app.py", "x = 1\n")
        self.commit("init")

    def write(self, rel, text):
        path = os.path.join(self.root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        return path

    def commit(self, msg, env=None):
        sh(self.root, "git", "add", "-A")
        sh(self.root, "git", "commit", "-q", "-m", msg, env=env)

    def env(self, extra):
        e = dict(os.environ)
        # HOME too: cleanup edits ~/.claude/settings.json, never the real one.
        e.update({"SENSEI_HOME": os.path.join(self.home, ".claude", "sensei"), "HOME": self.home,
                  "USERPROFILE": self.home, **extra})
        return e

    def tool(self, *args, **env):
        p = subprocess.run([sys.executable, GATE, *args], cwd=self.root, env=self.env(env),
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        return p.returncode, p.stdout.decode(), p.stderr.decode()


class Commands(unittest.TestCase):
    def test_old_hook_names_are_gone(self):
        code, _, err = Repo().tool("stop")
        self.assertEqual(code, 64)
        self.assertIn("usage", err)
        self.assertNotIn("stop", err.split("usage")[1])

    def test_detect_reads_package_scripts(self):
        r = Repo()
        r.write("package.json", json.dumps({"scripts": {"test": "vitest", "typecheck": "tsc --noEmit"},
                                            "devDependencies": {"vitest": "2"}}))
        r.commit("pkg")
        code, out, err = r.tool("detect")
        self.assertEqual(code, 0, err)
        cmds = json.loads(out)["commands"]
        self.assertEqual(cmds["test"], "npm test")
        self.assertEqual(cmds["build"], "npm run typecheck")
        self.assertIn("vitest run {files}", cmds["test_files"])


class Map(unittest.TestCase):
    FILES = {
        "src/Api/Controllers/OrdersController.cs": "public class OrdersController { }\n",
        "src/Api/Controllers/CustomersController.cs": "public class CustomersController { }\n",
        "src/Api/Controllers/InvoicesController.cs": "public class InvoicesController { }\n",
        "src/Contracts/OrderDto.cs": "public record OrderDto(int Id);\n",
        "src/Contracts/CustomerDto.cs": "public record CustomerDto(int Id);\n",
        "src/Domain/Order.cs": "public class Order { }\n",
        "src/Domain/Customer.cs": "public class Customer { }\n",
        "src/Application/Services/OrderService.cs": "public class OrderService { }\n",
        "src/Application/Services/CustomerService.cs": "public class CustomerService { }\n",
        "src/Infrastructure/Repositories/OrderRepository.cs": "public class OrderRepository { }\n",
        "src/Infrastructure/Repositories/CustomerRepository.cs": "public class CustomerRepository { }\n",
        "src/Api/Api.csproj": '<Project><ItemGroup><PackageReference Include="MediatR" Version="12" />'
                              "</ItemGroup></Project>\n",
        "web/package.json": json.dumps({"dependencies": {"react": "19"}}),
        "web/src/components/OrderTable.tsx": "export function OrderTable() { return null }\n",
        "web/src/components/DataTable.tsx": "export function DataTable() { return null }\n",
    }

    def app(self):
        r = Repo()
        for rel, text in self.FILES.items():
            r.write(rel, text)
        r.commit("app")
        code, _, err = r.tool("map", "--write")
        self.assertEqual(code, 0, err)
        return r

    def test_draft_has_layers_patterns_deps(self):
        r = self.app()
        text = read(os.path.join(r.root, ".sensei", "project.md"))
        self.assertLessEqual(len(text.splitlines()), 60)
        self.assertIn("- Api: src/Api/**", text)
        self.assertRegex(text, r"- dto: src/Contracts/\w+\.cs")
        self.assertRegex(text, r"- component: web/src/components/\w+\.tsx")
        self.assertIn("MediatR", text)
        self.assertEqual(json.loads(r.tool("map", "--check")[1])["map"], "ok")

    def test_write_never_regenerates(self):
        r = self.app()
        path = os.path.join(r.root, ".sensei", "project.md")
        with open(path, "a", encoding="utf-8") as f:
            f.write("- hand-written note\n")
        self.assertEqual(r.tool("map", "--write")[0], 3)
        self.assertIn("hand-written note", read(path))


class Taste(unittest.TestCase):
    def test_patterns_come_through_extends(self):
        api = Repo()
        api.write(".sensei/taste.md", "## Patterns\n- Lists keep filters in the URL. When: any list.\n")
        ui = Repo()
        ui.write(".sensei/taste.md", "## Extends\n- %s\n\n## Patterns\n- Forms remember last values.\n"
                 % api.root.replace("\\", "/"))
        out = ui.tool("taste")[1]
        self.assertIn("Lists keep filters in the URL", out)
        self.assertIn("Forms remember last values", out)
        self.assertNotIn("Extends", out)

    def test_without_file(self):
        self.assertIn("learn from", Repo().tool("taste")[1])


class LearnFrom(unittest.TestCase):
    def test_person_files_grouped_by_kind(self):
        r = Repo()
        env = r.env({"GIT_AUTHOR_NAME": "Ana Demir", "GIT_AUTHOR_EMAIL": "ana@example.com"})
        for i in range(3):
            r.write("web/screens/OrderList.tsx", "export const v = %d\n" % i)
            r.write("web/hooks/useListState.ts", "export const h = %d\n" % min(i, 1))
            r.commit("orders %d" % i, env=env)
        r.write("web/screens/Gone.tsx", "x\n")
        r.commit("gone", env=env)
        sh(r.root, "git", "rm", "-q", "web/screens/Gone.tsx")
        r.commit("rm")
        out = r.tool("learn-from", "ana")[1]
        self.assertIn("4 commits by 'ana'", out)
        self.assertIn("  3  web/screens/OrderList.tsx", out)
        self.assertLess(out.index("## component"), out.index("## hook"))
        self.assertNotIn("Gone.tsx", out)

    def test_non_ascii_commit_message_on_legacy_console(self):
        r = Repo()
        env = r.env({"GIT_AUTHOR_NAME": "Ana Demir", "GIT_AUTHOR_EMAIL": "ana@example.com"})
        r.write("web/screens/OrderList.tsx", "x\n")
        r.commit("s\u0131ralama d\u00fczeltildi", env=env)
        code, out, err = r.tool("learn-from", "ana", PYTHONIOENCODING="cp1252", PYTHONUTF8="0")
        self.assertEqual(code, 0, err)
        self.assertIn("## recent commits", out)

    def test_unknown_author_lists_authors(self):
        out = Repo().tool("learn-from", "nobody")[1]
        self.assertIn("no commits by 'nobody'", out)


class FollowUps(unittest.TestCase):
    def as_author(self, r, name, day):
        when = "2026-01-%02dT10:00:00+00:00" % day
        return r.env({"GIT_AUTHOR_NAME": name, "GIT_AUTHOR_EMAIL": name.lower() + "@example.com",
                      "GIT_AUTHOR_DATE": when, "GIT_COMMITTER_DATE": when})

    def history(self):
        r = Repo()
        r.write("src/lateFee.js", "total * 0.02\n")
        r.write("src/other.js", "1\n")
        r.commit("add late fee", env=self.as_author(r, "Ana", 5))
        r.write("src/lateFee.js", "(total - paid) * 0.02\n")
        r.commit("fee on the open balance only", env=self.as_author(r, "Lead", 7))
        r.write("src/lateFee.js", "Math.max(0, total - paid) * 0.02\n")
        r.write("src/own.js", "1\n")
        r.commit("never below zero", env=self.as_author(r, "Lead", 8))
        return r

    def test_a_correction_is_paired_with_the_work_before_it(self):
        out = self.history().tool("follow-ups", "lead", "--since", "2025-12-01")[1]
        self.assertIn("1 of 2 commits by 'lead'", out)
        self.assertIn("fee on the open balance only", out)
        self.assertRegex(out, r"after \w+ 2026-01-05 add late fee: src/lateFee\.js\n")

    def test_their_own_later_commits_are_not_corrections(self):
        self.assertNotIn("never below zero", self.history().tool("follow-ups", "lead", "--since", "2025-12-01")[1])

    def test_outside_the_window_is_left_out(self):
        out = self.history().tool("follow-ups", "lead", "--since", "2025-12-01", "--within", "1")[1]
        self.assertIn("none on files someone else touched up to 1 days before", out)

    def test_unknown_author_and_bad_window(self):
        r = Repo()
        self.assertIn("no commits by 'nobody'", r.tool("follow-ups", "nobody")[1])
        self.assertEqual(r.tool("follow-ups", "t", "--within", "soon")[0], 1)


class Patterns(unittest.TestCase):
    def test_changed_file_missing_pattern_is_reported(self):
        r = Repo()
        r.write(".sensei/taste.md", "## Patterns\n- Lists keep filters in the URL. "
                "Check: `web/**/*List.tsx` ~ `useListState\\(`.\n")
        r.write("web/screens/OrderList.tsx", "const s = useListState()\n")
        r.write("web/screens/InvoiceList.tsx", "const s = useState()\n")
        out = r.tool("patterns")[1]
        self.assertIn("missing: web/screens/InvoiceList.tsx: Lists keep filters in the URL", out)
        self.assertNotIn("OrderList", out)

    def test_double_star_also_matches_the_folder_itself(self):
        r = Repo()
        r.write(".sensei/taste.md", "## Patterns\n- Lists keep filters. Check: `src/lists/**/*.tsx` ~ `useListState`.\n")
        r.write("src/lists/Top.tsx", "export const Top = 1;\n")
        r.write("src/lists/orders/Deep.tsx", "export const Deep = 1;\n")
        out = r.tool("patterns")[1]
        self.assertIn("src/lists/Top.tsx", out)
        self.assertIn("src/lists/orders/Deep.tsx", out)

    def test_bad_regex_is_named(self):
        r = Repo()
        r.write(".sensei/taste.md", "## Patterns\n- Broken. Check: `*.tsx` ~ `(`.\n")
        r.write("a.tsx", "x\n")
        self.assertIn("Broken: bad Check regex", r.tool("patterns")[1])


class Cleanup(unittest.TestCase):
    OLD_BLOCK = "# sensei-gate start\npython3 gate.py git-prepare-msg \"$@\"\n# sensei-gate end\n"

    def hook(self, r, name):
        return os.path.join(r.root, ".git", "hooks", name)

    def test_sensei_blocks_go_and_the_users_hook_stays(self):
        r = Repo()
        r.write(".git/hooks/prepare-commit-msg", "#!/bin/sh\n" + self.OLD_BLOCK)
        r.write(".git/hooks/pre-commit", "#!/bin/sh\nnpm run lint\n\n" + self.OLD_BLOCK)
        code, out, err = r.tool("cleanup")
        self.assertEqual(code, 0, err)
        self.assertIn("sensei removed from pre-commit, prepare-commit-msg", out)
        self.assertFalse(os.path.exists(self.hook(r, "prepare-commit-msg")))
        self.assertEqual(read(self.hook(r, "pre-commit")), "#!/bin/sh\nnpm run lint\n")

    def test_no_trailer_after_cleanup(self):
        r = Repo()
        path = r.write(".git/hooks/prepare-commit-msg",
                       "#!/bin/sh\n# sensei-gate start\necho 'Sensei-Verified: test' >> \"$1\"\n# sensei-gate end\n")
        os.chmod(path, 0o755)
        r.write("src/app.py", "x = 2\n")
        r.commit("before")
        self.assertIn("Sensei-Verified", sh(r.root, "git", "log", "-1", "--format=%B"))
        r.tool("cleanup")
        r.write("src/app.py", "x = 3\n")
        r.commit("after")
        self.assertNotIn("Sensei-Verified", sh(r.root, "git", "log", "-1", "--format=%B"))

    def test_status_line_goes_and_the_users_comes_back(self):
        r = Repo()
        home = os.path.join(r.home, ".claude", "sensei")
        launcher = os.path.join(home, "statusline.py")
        r.write(os.path.relpath(launcher, r.root), "# launcher\n")
        r.write(os.path.relpath(os.path.join(home, "statusline-previous.json"), r.root),
                json.dumps({"previous": {"type": "command", "command": "mine.sh"}}))
        r.write(os.path.relpath(os.path.join(home, "statusline-env.json"), r.root), "{}")
        settings = r.write(".home/.claude/settings.json", json.dumps({
            "statusLine": {"type": "command", "command": "python3 " + launcher},
            "env": {"CLAUDE_CODE_ENABLE_TODO_TOOLS": "1"}, "model": "opus"}))
        code, out, err = r.tool("cleanup")
        self.assertEqual(code, 0, err)
        self.assertIn("yours is back", out)
        self.assertEqual(json.loads(read(settings)),
                         {"statusLine": {"type": "command", "command": "mine.sh"}, "model": "opus"})
        self.assertFalse(os.path.exists(launcher))

    def test_a_status_line_sensei_did_not_write_is_left_alone(self):
        r = Repo()
        settings = r.write(".home/.claude/settings.json", json.dumps({"statusLine": {"command": "mine.sh"}}))
        self.assertIn("nothing to remove", r.tool("cleanup")[1])
        self.assertEqual(json.loads(read(settings)), {"statusLine": {"command": "mine.sh"}})

    def test_an_old_launcher_still_gets_a_line(self):
        code, out, _ = Repo().tool("statusline")
        self.assertEqual(code, 0)
        self.assertIn("/sensei:setup", out)


if __name__ == "__main__":
    unittest.main()
