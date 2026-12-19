"""Several Claude sessions in one checkout: nobody edits, is blocked by, or commits another
session's uncommitted work. Plus the status line the person sees while the work runs."""

import json
import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from test_gate import GREEN, Repo, gate, sh  # noqa: E402

A = "aaaaaaaa-1111-4111-8111-111111111111"
B = "bbbbbbbb-2222-4222-8222-222222222222"


class Sessions(Repo):
    def transcript(self, sid, first):
        path = self.write(".home/%s.jsonl" % sid, "\n".join(json.dumps(x) for x in [
            {"type": "user", "isMeta": True, "message": {"role": "user", "content": "Caveat: ignore"}},
            {"type": "user", "message": {"role": "user", "content": first}},
        ]) + "\n")
        return path

    def payload(self, sid, **extra):
        return {"session_id": sid, "transcript_path": os.path.join(self.root, ".home", "%s.jsonl" % sid), **extra}

    def edit_as(self, sid, rel, text):
        path = self.write(rel, text)
        return self.hook("check-edit", self.payload(sid, tool_name="Edit", tool_input={"file_path": path}))

    def try_edit(self, sid, rel):
        out = self.hook("pre-edit", self.payload(sid, tool_name="Edit",
                                                 tool_input={"file_path": os.path.join(self.root, rel)}))[1]
        return json.loads(out)["hookSpecificOutput"]["permissionDecisionReason"] if out.strip() else ""

    def as_session(self, sid, *args):
        return self.tool(*args, CLAUDE_CODE_SESSION_ID=sid)


def two_sessions(config=None):
    r = Sessions(GREEN if config is None else config)
    r.transcript(A, "/sensei:do add the invoice export")
    r.transcript(B, "fix the login redirect")
    return r


class EditGuard(unittest.TestCase):
    def test_a_session_keeps_out_of_anothers_uncommitted_file(self):
        r = two_sessions()
        r.edit_as(A, "src/invoice.py", "x = 1\n")
        reason = r.try_edit(B, "src/invoice.py")
        self.assertIn("another Claude session", reason)
        self.assertIn("'/sensei:do add the invoice export'", reason)
        self.assertIn("claim src/invoice.py", reason)
        self.assertEqual(r.try_edit(A, "src/invoice.py"), "")  # its own file
        self.assertEqual(r.try_edit(B, "src/other.py"), "")    # any other file
        self.assertEqual(r.try_edit("", "src/invoice.py"), "")  # no session id: a person, or an old client

    def test_committed_or_ended_work_is_free_again(self):
        r = two_sessions()
        r.edit_as(A, "src/invoice.py", "x = 1\n")
        sh(r.root, "git", "add", "src/invoice.py")
        sh(r.root, "git", "commit", "-q", "-m", "invoice", env=r.env({"SENSEI_SKIP": "1"}))
        self.assertEqual(r.try_edit(B, "src/invoice.py"), "")
        r.edit_as(A, "src/invoice.py", "x = 2\n")
        self.assertNotEqual(r.try_edit(B, "src/invoice.py"), "")
        r.hook("session-end", r.payload(A, reason="exit"))
        self.assertEqual(r.try_edit(B, "src/invoice.py"), "")

    def test_claim_moves_a_file_on_the_users_word(self):
        r = two_sessions()
        r.edit_as(A, "src/invoice.py", "x = 1\n")
        self.assertEqual(r.as_session(B, "claim", "src/invoice.py")[0], 0)
        self.assertEqual(r.try_edit(B, "src/invoice.py"), "")
        self.assertNotEqual(r.try_edit(A, "src/invoice.py"), "")
        self.assertEqual(r.tool("claim", "src/invoice.py")[0], 64)  # no session: nothing to claim for

    def test_clear_hands_the_work_to_the_next_conversation(self):
        pid = str(os.getpid())  # one Claude process: /clear swaps the conversation, not the process
        for end_first in (True, False):
            r = two_sessions()
            C = "cccccccc-3333-4333-8333-333333333333"
            r.hook("session-start", r.payload(A, source="startup"), CLAUDE_PID=pid)
            r.edit_as(A, "src/invoice.py", "x = 1\n")
            r.write(".sensei/now/main@aaaaaaaa.md", "# Task\nIntent: invoice export\n")
            if end_first:
                r.hook("session-end", r.payload(A, reason="clear"), CLAUDE_PID=pid)
            ctx = r.hook("session-start", r.payload(C, source="clear"), CLAUDE_PID=pid)[1]
            r.hook("session-end", r.payload(A, reason="clear"), CLAUDE_PID=pid)
            self.assertIn("Intent: invoice export", ctx)
            self.assertNotIn("Another Claude session", ctx)
            self.assertIn("this session (1): src/invoice.py", r.as_session(C, "mine")[1])
            self.assertIn("session cccccccc", r.try_edit(B, "src/invoice.py"))
            self.assertEqual(r.state()["sessions"][C]["touched"], ["src/invoice.py"])

    def test_the_session_asking_owns_its_files_even_after_it_ended(self):
        r = two_sessions()
        r.edit_as(A, "src/invoice.py", "x = 1\n")
        r.hook("session-end", r.payload(A, reason="prompt_input_exit"))
        self.assertIn("this session (1): src/invoice.py", r.as_session(A, "mine")[1])
        self.assertEqual(r.try_edit(B, "src/invoice.py"), "")  # for everyone else it is free

    def test_the_guard_can_be_turned_off(self):
        r = two_sessions({**GREEN, "gates": {"sessions": False}})
        r.edit_as(A, "src/invoice.py", "x = 1\n")
        self.assertEqual(r.try_edit(B, "src/invoice.py"), "")

    def test_task_cards_are_per_session_on_one_branch(self):
        r = two_sessions()
        r.edit_as(A, ".sensei/now/main.md", "# Task\nIntent: invoice export\n")
        self.assertNotEqual(r.try_edit(B, ".sensei/now/main.md"), "")  # git ignores it, sensei does not
        own = json.loads(r.as_session(B, "status")[1])["task_card_path"]
        self.assertEqual(own, ".sensei/now/main@bbbbbbbb.md")
        self.assertEqual(json.loads(r.as_session(A, "status")[1])["task_card_path"], ".sensei/now/main.md")
        ctx = r.hook("session-start", r.payload(B, source="startup"))[1]
        self.assertNotIn("Active task card", ctx)  # A's card is not B's task
        self.assertIn("Another Claude session is working in this checkout", ctx)


class StopPerSession(unittest.TestCase):
    def test_a_turn_without_edits_runs_nothing(self):
        r = two_sessions({"commands": {"test_fast": "touch RAN"}})
        r.edit_as(A, "src/invoice.py", "x = 1\n")
        r.hook("stop", r.payload(B))
        self.assertFalse(os.path.exists(os.path.join(r.root, "RAN")))
        r.hook("stop", r.payload(A))
        self.assertTrue(os.path.exists(os.path.join(r.root, "RAN")))

    def test_red_from_another_session_is_named_not_fixed(self):
        r = two_sessions()
        r.edit_as(A, "src/invoice.py", "x = 1\n")
        r.edit_as(B, "FAIL", "half-done\n")  # B's work in progress breaks the fast test
        msg = json.loads(r.hook("stop", r.payload(A))[1])
        self.assertEqual(msg["decision"], "block")
        self.assertIn("Another Claude session is changing this checkout too", msg["reason"])
        self.assertIn("'fix the login redirect' (1 file: FAIL)", msg["reason"])
        self.assertIn("do not edit them", msg["reason"])
        self.assertIn("❌", msg["systemMessage"])

    def test_block_counts_are_per_session(self):
        r = two_sessions()
        r.edit_as(A, "src/invoice.py", "x = 1\n")
        r.edit_as(B, "FAIL", "half-done\n")
        r.hook("stop", r.payload(A))
        r.hook("stop", r.payload(A, stop_hook_active=True))
        third = json.loads(r.hook("stop", r.payload(A, stop_hook_active=True))[1])
        self.assertNotIn("decision", third)  # A gave up: unverified
        self.assertEqual(json.loads(r.hook("stop", r.payload(B, stop_hook_active=True))[1])["decision"], "block")

    def test_a_green_tree_verifies_every_session(self):
        r = two_sessions()
        r.edit_as(A, "src/invoice.py", "x = 1\n")
        r.edit_as(B, "src/login.py", "y = 1\n")
        self.assertIn("1 file verified", json.loads(r.hook("stop", r.payload(A))[1])["systemMessage"])
        self.assertEqual(r.hook("stop", r.payload(B)), (0, "", ""))  # B's file was in that green tree


class CommitPerSession(unittest.TestCase):
    def setUp(self):
        self.r = r = two_sessions()
        r.tool("install-git-hooks")
        r.edit_as(A, "src/invoice.py", "x = 1\n")
        r.hook("stop", r.payload(A))  # green: the invoice diff is verified
        r.edit_as(B, "FAIL", "half-done\n")  # then B's half-done work turns the tree red

    def commit(self, sid, *paths):
        r = self.r
        sh(r.root, "git", "add", "--", *paths)
        return r.hook("pre-bash", r.payload(sid, tool_name="Bash", tool_input={"command": "git commit -m x"}))

    def test_own_verified_files_commit_while_another_session_is_red(self):
        code, _, err = self.commit(A, "src/invoice.py")
        self.assertEqual(code, 0, err)
        env = self.r.env({"CLAUDE_CODE_SESSION_ID": A})
        sh(self.r.root, "git", "commit", "-q", "-m", "feat: invoice export", env=env)
        msg = sh(self.r.root, "git", "log", "-1", "--format=%B")
        self.assertIn("Sensei-Verified: build,test,carried", msg)
        # The carried check vouched for that commit only: B's red tree is still not green.
        self.assertFalse(gate.is_green(gate.load_state(self.r.root), gate.fingerprint(self.r.root)))

    def test_another_sessions_file_is_never_staged(self):
        code, _, err = self.commit(A, "src/invoice.py", "FAIL")
        self.assertEqual(code, 2)
        self.assertIn("another session's work is staged: 'fix the login redirect' (1 file: FAIL)", err)
        self.assertIn("git restore --staged -- FAIL", err)

    def test_unverified_own_files_still_need_green(self):
        self.r.edit_as(A, "src/invoice.py", "x = 2\n")  # changed after the green run
        code, _, err = self.commit(A, "src/invoice.py")
        self.assertEqual(code, 2)
        self.assertIn("fast tests are red", err)
        self.assertIn("another session's uncommitted work", err)

    def test_mine_splits_the_tree(self):
        r = self.r
        r.write("src/generated.py", "z = 1\n")  # no session's edit explains it
        out = r.as_session(A, "mine")[1]
        self.assertIn("this session (1): src/invoice.py", out)
        self.assertIn("another session, 'fix the login redirect' (1): FAIL. Leave these out.", out)
        self.assertIn("not from any session's edits (1): src/generated.py", out)


class StatusLine(unittest.TestCase):
    def line(self, r, sid="", **inp):
        return r.hook("statusline", {"session_id": sid, "workspace": {"current_dir": r.root}, **inp},
                      NO_COLOR="1")[1].strip()

    def test_states(self):
        r = two_sessions()
        self.assertEqual(self.line(Repo()), "🥋 sensei off")
        self.assertIn("✏️ 1 to verify", (r.edit_as(A, "src/invoice.py", "x = 1\n"), self.line(r, A))[1])
        r.hook("stop", r.payload(A))
        line = self.line(r, A, model={"display_name": "Opus"})
        self.assertIn("✅ verified just now", line)
        self.assertTrue(line.startswith("🥋 sensei │"), line)
        self.assertTrue(line.endswith("│ Opus"), line)
        r.edit_as(B, "src/login.py", "y = 1\n")
        self.assertIn("👥 1 more session here", self.line(r, A))
        r.edit_as(A, ".sensei/now/main.md", "# Task\nIntent: invoice export for accountants\n")
        self.assertIn("📋 invoice export for accountants", self.line(r, A))

    def test_back_to_a_green_tree_leaves_nothing_to_verify(self):
        r = two_sessions({"commands": {"test_fast": "touch RAN"}, "ignore": ["RAN"]})
        r.edit_as(A, "src/invoice.py", "x = 1\n")
        r.hook("stop", r.payload(A))
        r.edit_as(A, "src/invoice.py", "x = 2\n")
        r.edit_as(A, "src/invoice.py", "x = 1\n")  # undone: the tree that passed
        os.remove(os.path.join(r.root, "RAN"))
        self.assertEqual(r.hook("stop", r.payload(A)), (0, "", ""))
        self.assertFalse(os.path.exists(os.path.join(r.root, "RAN")))  # no second run
        self.assertIn("✅ verified", self.line(r, A))

    def test_running_tests_show(self):
        r = two_sessions()
        gate.save_state(r.root, {"running": {str(os.getpid()): {"what": "test_fast", "since": 0}}})
        self.assertIn("⏳ test_fast", self.line(r, A))

    def test_install_keeps_a_status_line_the_user_has(self):
        r = two_sessions()
        home = os.path.join(r.root, ".home", "user")
        settings = os.path.join(home, ".claude", "settings.json")
        env = {"HOME": home, "USERPROFILE": home}

        def read():
            with open(settings, encoding="utf-8") as f:
                return json.load(f)

        def show(cwd):
            cmd = read()["statusLine"]["command"]
            p = subprocess.run(cmd, shell=True, cwd=r.root, env=r.env({**env, "NO_COLOR": "1"}),
                               input=json.dumps({"session_id": A, "workspace": {"current_dir": cwd}}).encode(),
                               stdout=subprocess.PIPE)
            return p.stdout.decode().strip()

        self.assertEqual(r.tool("statusline", "--install", **env)[0], 0)
        self.assertIn("statusline.py", read()["statusLine"]["command"])
        self.assertTrue(show(r.root).startswith("🥋 sensei"))
        self.assertEqual(r.tool("statusline", "--install", **env)[0], 0)  # again: same line, no harm
        self.assertEqual(r.tool("statusline", "--remove", **env)[0], 0)
        self.assertNotIn("statusLine", read())

        mine = {"type": "command", "command": "printf mine", "padding": 1}
        with open(settings, "w", encoding="utf-8") as f:
            json.dump({"statusLine": mine, "theme": "dark"}, f)
        code, out, _ = r.tool("statusline", "--install", **env)
        self.assertEqual(code, 3)
        self.assertIn("sensei left it alone", out)
        self.assertEqual(read()["statusLine"], mine)

        self.assertEqual(r.tool("statusline", "--install", "--combine", **env)[0], 0)
        self.assertTrue(show(r.root).startswith("mine │ 🥋 sensei"), show(r.root))
        plain = Repo()  # no sensei in this repo: their line alone
        self.assertEqual(show(plain.root), "mine")
        self.assertEqual(r.tool("statusline", "--install", **env)[0], 0)  # reinstall keeps theirs
        self.assertTrue(show(r.root).startswith("mine │ "))
        self.assertEqual(r.tool("statusline", "--remove", **env)[0], 0)
        self.assertEqual(read(), {"statusLine": mine, "theme": "dark"})


class Banner(unittest.TestCase):
    def test_session_start_greets_the_person(self):
        r = two_sessions()
        out = r.hook("session-start", r.payload(A, source="startup"))[1]
        banner = out.splitlines()[-1]
        self.assertTrue(banner.startswith("🥋 sensei · 🛡️ gates on"), banner)
        self.assertIn("put the plan in your task list first", out)

    def test_no_profile_no_gates_says_nothing(self):
        r = Repo()
        self.assertEqual(r.hook("session-start", {"session_id": A, "source": "startup"}), (0, "", ""))


class PlanProgress(unittest.TestCase):
    def test_status_line_shows_the_task_list(self):
        r = two_sessions()
        home = os.path.join(r.root, ".home", "user")
        todos = os.path.join(home, ".claude", "todos")
        os.makedirs(todos)
        with open(os.path.join(todos, "%s-agent-%s.json" % (A, A)), "w", encoding="utf-8") as f:
            json.dump([{"content": "Read code", "status": "completed", "activeForm": "Reading code"},
                       {"content": "Write tests", "status": "in_progress", "activeForm": "Writing tests"},
                       {"content": "Ship", "status": "pending", "activeForm": "Shipping"}], f)
        line = r.hook("statusline", {"session_id": A, "cwd": r.root}, HOME=home, NO_COLOR="1")[1]
        self.assertIn("▶ 2/3 Writing tests", line)  # the step it is on, not the steps done
        line = r.hook("statusline", {"session_id": B, "cwd": r.root}, HOME=home, NO_COLOR="1")[1]
        self.assertNotIn("▶", line)  # another session's list is not this one's


if __name__ == "__main__":
    unittest.main()
