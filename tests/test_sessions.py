"""Several Claude sessions in one checkout: nobody edits, is blocked by, or commits another
session's uncommitted work. Plus the status line the person sees while the work runs."""

import json
import time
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

    def bash_check(self, sid, command):
        out = self.hook("pre-bash", self.payload(sid, tool_name="Bash", tool_use_id="toolu_chk",
                                                 tool_input={"command": command}))[1]
        return json.loads(out)["hookSpecificOutput"]["permissionDecisionReason"] if out.strip() else ""

    def bash_as(self, sid, tid, during=None):
        call = self.payload(sid, tool_name="Bash", tool_use_id=tid, tool_input={"command": "python3 gen.py"})
        self.hook("pre-bash", call)
        if during:
            during()
        return self.hook("post-bash", call)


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


class BashEdits(unittest.TestCase):
    def test_what_a_command_changes_is_the_sessions_edit(self):
        r = two_sessions({"commands": {"test_fast": "touch RAN"}, "ignore": ["RAN"]})
        r.bash_as(A, "toolu_1", lambda: r.write("src/gen.py", "y = 1\n"))
        rec = r.state()["sessions"][A]
        self.assertIn("src/gen.py", rec["files"])
        self.assertEqual(rec["touched"], ["src/gen.py"])
        self.assertIn("this session (1): src/gen.py", r.as_session(A, "mine")[1])
        self.assertIn("another Claude session", r.try_edit(B, "src/gen.py"))
        r.hook("stop", r.payload(A))  # the end of the turn verifies it, as for Edit
        self.assertTrue(os.path.exists(os.path.join(r.root, "RAN")))

    def test_files_changed_before_the_command_are_not_taken(self):
        r = two_sessions()
        path = r.write("src/old.py", "z = 1\n")
        then = os.path.getmtime(path) - 100
        os.utime(path, (then, then))
        r.bash_as(A, "toolu_2")
        self.assertNotIn("src/old.py", r.state().get("sessions", {}).get(A, {}).get("files", {}))
        self.assertIn("not from any session's edits (1): src/old.py", r.as_session(A, "mine")[1])

    def test_another_sessions_edit_while_it_ran_stays_theirs(self):
        r = two_sessions()
        r.bash_as(A, "toolu_3", lambda: r.edit_as(B, "src/login.py", "y = 2\n"))
        self.assertNotIn("src/login.py", r.state().get("sessions", {}).get(A, {}).get("files", {}))
        self.assertIn("fix the login redirect", r.try_edit(A, "src/login.py"))

    def test_a_command_that_never_finished_leaves_no_mark_behind(self):
        r = two_sessions()
        stale = os.path.join(r.root, ".sensei", "state", "bash", "toolu_old")
        os.makedirs(os.path.dirname(stale), exist_ok=True)
        open(stale, "w").write("1")
        os.utime(stale, (1, 1))
        r.hook("pre-bash", r.payload(A, tool_name="Bash", tool_use_id="toolu_new", tool_input={"command": "ls"}))
        self.assertFalse(os.path.exists(stale))
        self.assertTrue(os.path.exists(os.path.join(os.path.dirname(stale), "toolu_new")))

    def test_no_sensei_no_marks(self):
        r = Sessions()
        r.hook("pre-bash", {"session_id": A, "tool_use_id": "toolu_x", "tool_input": {"command": "ls"}})
        self.assertFalse(os.path.exists(os.path.join(r.root, ".sensei")))


class BashGuard(unittest.TestCase):
    def setUp(self):
        self.r = r = two_sessions()
        r.edit_as(A, "src/invoice.py", "x = 1\n")  # A holds it
        r.edit_as(B, "src/login.py", "y = 1\n")    # B holds this one

    def test_writes_to_another_sessions_file_are_refused(self):
        r = self.r
        for cmd in ["sed -i 's/1/2/' src/invoice.py",
                    "echo 'x = 3' > src/invoice.py",
                    "printf x >> ./src/invoice.py",
                    "cat new.py | tee src/invoice.py",
                    "cp /tmp/new.py src/invoice.py",
                    "rm -f src/invoice.py",
                    "git checkout -- src/invoice.py",
                    "cd src && perl -pi -e 's/1/2/' invoice.py" if False else "perl -pi -e 's/1/2/' src/invoice.py",
                    "python3 - <<'EOF'\np = 'src/invoice.py'\nopen(p, 'w').write('x = 9')\nEOF",
                    "python3 -c \"open('%s/src/invoice.py', 'a').write('#')\"" % r.root]:
            self.assertIn("another Claude session", r.bash_check(B, cmd), cmd)
        self.assertIn("'/sensei:do add the invoice export'", r.bash_check(B, "rm src/invoice.py"))

    def test_reading_or_own_files_pass(self):
        r = self.r
        for cmd in ["cat src/invoice.py", "grep -n x src/invoice.py > /tmp/out.txt", "git diff src/invoice.py",
                    "cp src/invoice.py /tmp/copy.py", "python3 -m unittest", "sed -i 's/1/2/' src/login.py",
                    "python3 - <<'EOF'\nprint(open('src/invoice.py').read())\nEOF", "git add src/login.py",
                    "git restore --staged src/invoice.py"]:
            self.assertEqual(r.bash_check(B, cmd), "", cmd)
        self.assertEqual(r.bash_check(A, "sed -i 's/1/2/' src/invoice.py"), "")  # A's own
        self.assertEqual(r.bash_check("", "rm src/invoice.py"), "")  # a person at a terminal

    def test_git_that_takes_everyones_work_is_refused(self):
        r = self.r
        sh(r.root, "git", "branch", "feature")
        for cmd in ["git stash", "git stash -u", "git stash push -m wip", "git stash save wip", "git reset --hard",
                    "git reset --hard HEAD~1", "git checkout -- .", "git checkout .", "git restore .",
                    "git restore src", "git clean -fd", "git switch -c other", "git checkout -b other",
                    "git checkout feature", "cd src && git stash", "git -C %s stash" % r.root]:
            self.assertIn("another Claude session's uncommitted work", r.bash_check(B, cmd), cmd)
        for cmd in ["git stash push -- src/login.py", "git stash list", "git restore src/login.py",
                    "git reset", "git reset src/login.py", "git clean -n", "git status", "git log --oneline",
                    "git checkout -- src/login.py"]:
            self.assertEqual(r.bash_check(B, cmd), "", cmd)

    def test_nobody_else_no_guard(self):
        r = two_sessions()
        r.edit_as(B, "src/login.py", "y = 1\n")
        self.assertEqual(r.bash_check(B, "git stash"), "")
        self.assertEqual(r.bash_check(B, "git reset --hard"), "")

    def test_a_command_that_got_through_is_named_and_the_file_stays_theirs(self):
        r = self.r
        path = os.path.join(r.root, "src", "invoice.py")
        then = os.path.getmtime(path) - 30
        os.utime(path, (then, then))
        with open(os.path.join(r.root, ".sensei", "state", "gate.json"), encoding="utf-8") as f:
            st = json.load(f)
        st["sessions"][A]["files"]["src/invoice.py"] = int(then)  # A wrote it before B's command
        with open(os.path.join(r.root, ".sensei", "state", "gate.json"), "w", encoding="utf-8") as f:
            json.dump(st, f)
        out = r.bash_as(B, "toolu_9", lambda: r.write("src/invoice.py", "x = 1\nhack = 1\n"))[1]
        msg = json.loads(out)
        self.assertEqual(msg["decision"], "block")
        self.assertIn("src/invoice.py", msg["reason"])
        self.assertIn("Do not undo that with git checkout", msg["reason"])
        self.assertIn("⚠️", msg["systemMessage"])
        self.assertIn("'/sensei:do add the invoice export'", r.try_edit(B, "src/invoice.py"))  # still A's


class PlanLate(unittest.TestCase):
    def note(self, out):
        if not out.strip():
            return ""
        msg = json.loads(out)
        return msg.get("reason") or (msg.get("hookSpecificOutput") or {}).get("additionalContext", "")

    def say(self, r, sid, *lines):
        with open(os.path.join(r.root, ".home", "%s.jsonl" % sid), "a", encoding="utf-8") as f:
            for line in lines:
                f.write(json.dumps(line) + "\n")

    def ask(self, r, sid, text="add the invoice export with a test"):
        self.say(r, sid, {"type": "user", "uuid": "u%d" % time.time_ns(), "message": {"role": "user", "content": text}})
        return self.note(r.hook("prompt", r.payload(sid, prompt=text, cwd=r.root))[1])

    def tool(self, name):
        return {"type": "assistant", "message": {"role": "assistant", "content": [
            {"type": "tool_use", "id": "toolu_x", "name": name, "input": {}}]}}

    def test_once_per_request_when_the_list_was_not_touched(self):
        r = two_sessions()
        self.ask(r, B)
        self.assertIn("No task list for this request", self.note(r.edit_as(B, "src/a.py", "a = 1\n")[1]))
        self.assertEqual(self.note(r.edit_as(B, "src/b.py", "b = 1\n")[1]), "")  # once per request
        self.ask(r, B, "now write the docs for it")
        self.assertIn("No task list", self.note(r.edit_as(B, "src/c.py", "c = 1\n")[1]))  # a new request

    def test_a_kept_plan_gets_no_note(self):
        for name in ("TaskCreate", "TodoWrite", "mcp__ccd_turn__update_plan"):
            r = two_sessions()
            self.ask(r, B)
            self.say(r, B, self.tool(name), {"type": "user", "message": {"role": "user", "content": [
                {"type": "tool_result", "tool_use_id": "toolu_x", "content": "ok"}]}})
            self.assertEqual(self.note(r.edit_as(B, "src/a.py", "a = 1\n")[1]), "", name)

    def test_a_request_of_several_steps_gets_orders_and_a_reminder_after_its_first_command(self):
        r = two_sessions()
        said = self.ask(r, B, "1) add export_csv 2) add a test for it 3) add a script that prints the CSV")
        self.assertIn('ToolSearch "select:TaskCreate,TaskUpdate"', said)
        self.assertIn("No task list", self.note(r.bash_as(B, "toolu_r")[1]))  # read only, before any change
        self.assertEqual(self.note(r.bash_as(B, "toolu_s")[1]), "")

    def test_a_short_request_hears_nothing_before_a_change(self):
        r = two_sessions()
        self.assertNotIn("select:", self.ask(r, B, "why is the login page slow?"))
        self.assertEqual(self.note(r.bash_as(B, "toolu_r")[1]), "")
        out = r.bash_as(B, "toolu_w", lambda: r.write("src/gen.py", "x = 1\n"))[1]
        self.assertIn("No task list", self.note(out))  # a change without a plan

    def test_off_for_subagents_and_when_turned_off(self):
        r = two_sessions({**GREEN, "gates": {"plan": False}})
        self.assertEqual(self.ask(r, B), "")
        self.assertEqual(self.note(r.edit_as(B, "src/a.py", "a = 1\n")[1]), "")
        r = two_sessions()
        self.ask(r, B)
        path = r.write("src/a.py", "a = 1\n")
        out = r.hook("check-edit", r.payload(B, agent_id="agent_1", tool_name="Edit", tool_input={"file_path": path}))[1]
        self.assertEqual(self.note(out), "")


class Dashboard(unittest.TestCase):
    def test_one_call_has_everything_the_status_view_shows(self):
        r = two_sessions()
        code, out, _ = r.tool("dashboard")
        self.assertEqual(code, 0)
        board = json.loads(out)
        for key in ("status", "report", "metrics", "profile", "coach_mode", "journal", "git_status"):
            self.assertIn(key, board)
        self.assertTrue(board["status"]["setup"])
        self.assertIsInstance(board["git_status"], list)


class PlanNudge(unittest.TestCase):
    def nudge(self, r, prompt):
        out = r.hook("prompt", {"session_id": A, "prompt": prompt})[1]
        return json.loads(out)["hookSpecificOutput"]["additionalContext"] if out.strip() else ""

    def test_each_request_gets_the_plan_note(self):
        r = two_sessions()
        self.assertIn("task list", self.nudge(r, "add a CSV export with a test and a permission check"))
        self.assertEqual(self.nudge(r, "yes, go on"), "")       # short: an answer, not a request
        self.assertEqual(self.nudge(r, "/sensei:do add the export"), "")  # the skill has its own plan step
        self.assertEqual(self.nudge(Sessions(), "add a CSV export with a test"), "")  # no sensei here
        off = two_sessions({**GREEN, "gates": {"plan": False}})
        self.assertEqual(self.nudge(off, "add a CSV export with a test"), "")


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
        self.assertIn("✅ tests green", json.loads(r.hook("stop", r.payload(A))[1])["systemMessage"])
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
        line = (r.edit_as(A, "src/invoice.py", "x = 1\n"), self.line(r, A))[1]
        self.assertNotIn("invoice.py", line)  # no single files, no counts: progress and the tests only
        self.assertNotIn("✅", line)
        r.hook("stop", r.payload(A))
        line = self.line(r, A, model={"display_name": "Opus"})
        self.assertIn("✅ tests green", line)
        self.assertTrue(line.startswith("🥋 sensei │"), line)
        self.assertNotIn("Opus", line)  # sensei's part only: short enough next to the user's own line
        r.edit_as(B, "src/login.py", "y = 1\n")
        self.assertIn("👥 +1 session", self.line(r, A))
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
        self.assertIn("✅ tests green", self.line(r, A))

    def test_running_tests_show(self):
        r = two_sessions()
        gate.save_state(r.root, {"running": {str(os.getpid()): {"what": "test_fast", "since": 0}}})
        self.assertIn("⏳ tests running", self.line(r, A))

    def test_launcher_writes_utf8_to_a_legacy_console_pipe(self):
        r = two_sessions()
        launcher = os.path.join(r.root, ".launcher", "statusline.py")
        os.makedirs(os.path.dirname(launcher))
        with open(launcher, "w", encoding="utf-8") as f:
            f.write(gate.launcher_text(None))
        env = {**os.environ, "PYTHONIOENCODING": "cp1252", "PYTHONUTF8": "0", "NO_COLOR": "1"}
        p = subprocess.run([sys.executable, launcher], cwd=r.root, env=env, stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE,
                           input=json.dumps({"session_id": A, "workspace": {"current_dir": r.root}}).encode())
        self.assertEqual(p.returncode, 0, p.stderr.decode("utf-8", "replace"))
        self.assertTrue(p.stdout.decode("utf-8").startswith("🥋 sensei"), p.stdout)

    def test_install_turns_on_the_task_list_and_remove_takes_back_only_that(self):
        r = two_sessions()
        home = os.path.join(r.root, ".home", "user")
        settings = os.path.join(home, ".claude", "settings.json")
        env = {"HOME": home, "USERPROFILE": home}
        os.makedirs(os.path.dirname(settings))

        def write(obj):
            with open(settings, "w", encoding="utf-8") as f:
                json.dump(obj, f)

        def read():
            with open(settings, encoding="utf-8") as f:
                return json.load(f)

        write({"env": {"OTHER": "x"}})
        code, out, _ = r.tool("statusline", "--install", **env)
        self.assertEqual(code, 0)
        self.assertIn("task list turned on", out)
        self.assertEqual(read()["env"], {"OTHER": "x", "CLAUDE_CODE_ENABLE_TODO_TOOLS": "1"})
        r.tool("statusline", "--remove", **env)
        self.assertEqual(read(), {"env": {"OTHER": "x"}})
        write({"env": {"CLAUDE_CODE_ENABLE_TODO_TOOLS": "0"}})  # the user's own choice stays
        r.tool("statusline", "--install", **env)
        self.assertEqual(read()["env"], {"CLAUDE_CODE_ENABLE_TODO_TOOLS": "0"})
        r.tool("statusline", "--remove", **env)
        self.assertEqual(read(), {"env": {"CLAUDE_CODE_ENABLE_TODO_TOOLS": "0"}})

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
        self.assertEqual(read()["statusLine"]["refreshInterval"], 5)  # current during a long run too
        self.assertEqual(read()["env"], {"CLAUDE_CODE_ENABLE_TODO_TOOLS": "1"})  # the plan bar needs it
        self.assertTrue(show(r.root).startswith("🥋 sensei"))
        self.assertEqual(r.tool("statusline", "--install", **env)[0], 0)  # again: same line, no harm
        self.assertEqual(r.tool("statusline", "--remove", **env)[0], 0)
        self.assertNotIn("statusLine", read())
        self.assertNotIn("env", read())

        mine = {"type": "command", "command": "printf mine", "padding": 1, "refreshInterval": 2}
        with open(settings, "w", encoding="utf-8") as f:
            json.dump({"statusLine": mine, "theme": "dark"}, f)
        code, out, _ = r.tool("statusline", "--install", **env)
        self.assertEqual(code, 3)
        self.assertIn("sensei left it alone", out)
        self.assertEqual(read()["statusLine"], mine)

        self.assertEqual(r.tool("statusline", "--install", "--combine", **env)[0], 0)
        self.assertTrue(show(r.root).startswith("mine │ 🥋 sensei"), show(r.root))
        self.assertEqual(read()["statusLine"]["refreshInterval"], 2)  # theirs asked for more often
        plain = Repo()  # no sensei in this repo: their line alone
        self.assertEqual(show(plain.root), "mine")
        self.assertEqual(r.tool("statusline", "--install", **env)[0], 0)  # reinstall keeps theirs
        self.assertTrue(show(r.root).startswith("mine │ "))
        self.assertEqual(r.tool("statusline", "--remove", **env)[0], 0)
        self.assertEqual(read(), {"statusLine": mine, "theme": "dark"})


    def test_an_older_install_is_brought_up_to_date_once_at_session_start(self):
        r = two_sessions()
        home = os.path.join(r.root, ".home", "user")
        settings = os.path.join(home, ".claude", "settings.json")
        env = {"HOME": home, "USERPROFILE": home}
        mark = os.path.join(r.home, "statusline-version")

        def read():
            with open(settings, encoding="utf-8") as f:
                return json.load(f)

        def write(obj):
            with open(settings, "w", encoding="utf-8") as f:
                json.dump(obj, f)

        def start():
            return r.hook("session-start", r.payload(A, source="startup"), **env)[1]

        self.assertEqual(r.tool("statusline", "--install", **env)[0], 0)
        self.assertNotIn("status line updated", start())  # a current install has nothing to add
        old = read()
        del old["statusLine"]["refreshInterval"]  # as 0.12.0 wrote it, before the version mark
        write(old)
        os.remove(mark)
        out = start()
        self.assertIn("🥋 sensei status line updated: it refreshes every 5 s", out)
        self.assertEqual(read()["statusLine"]["refreshInterval"], 5)
        self.assertEqual({k: v for k, v in read().items() if k != "statusLine"},
                         {k: v for k, v in old.items() if k != "statusLine"})
        mine = read()
        del mine["statusLine"]["refreshInterval"]  # the person's own choice afterwards stays
        write(mine)
        self.assertNotIn("status line updated", start())
        self.assertEqual(read(), mine)

        theirs = {"statusLine": {"type": "command", "command": "printf mine"}}
        write(theirs)
        os.remove(mark)
        self.assertNotIn("status line updated", start())  # not sensei's line: left alone
        self.assertEqual(read(), theirs)


class Banner(unittest.TestCase):
    def test_session_start_greets_the_person(self):
        r = two_sessions()
        out = r.hook("session-start", r.payload(A, source="startup"))[1]
        banner = out.splitlines()[-1]
        self.assertTrue(banner.startswith("🥋 sensei · 🛡️ gates on"), banner)
        self.assertNotIn("task list", out)  # with gates on, each request gets the plan note instead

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
        self.assertIn("███░░░░░ 33% Writing tests", line)  # steps finished, then the one it is on
        with open(os.path.join(todos, "%s-agent-%s.json" % (A, A)), "w", encoding="utf-8") as f:
            json.dump([{"content": "Read code", "status": "completed"},
                       {"content": "Write tests", "status": "pending"}], f)  # nothing marked in progress
        line = r.hook("statusline", {"session_id": A, "cwd": r.root}, HOME=home, NO_COLOR="1")[1]
        self.assertIn("████░░░░ 50% Write tests", line)
        line = r.hook("statusline", {"session_id": B, "cwd": r.root}, HOME=home, NO_COLOR="1")[1]
        self.assertNotIn("%", line)  # another session's list is not this one's

    def test_a_plan_the_host_passes_in_shows_when_none_is_on_disk(self):
        r = two_sessions()
        home = os.path.join(r.root, ".home", "user")
        os.makedirs(home)
        plan = {"done": 2, "total": 5, "step": "Wire the panel"}  # the desktop app's plan list, followed by the bar
        line = r.hook("statusline", {"session_id": B, "cwd": r.root, "plan": plan}, HOME=home, NO_COLOR="1")[1]
        self.assertIn("███░░░░░ 40% Wire the panel", line)
        for bad in ({"done": 6, "total": 5}, {"done": 1, "total": 0}, {"done": "x", "total": 2}, "plan"):
            line = r.hook("statusline", {"session_id": B, "cwd": r.root, "plan": bad}, HOME=home, NO_COLOR="1")[1]
            self.assertNotIn("%", line)


class Focus(unittest.TestCase):
    """Focus view: no code in the transcript, in Claude Code and VS Code, and only sensei's part taken back."""

    def setUp(self):
        r = self.r = two_sessions()
        self.home = os.path.join(r.root, ".home", "user")
        self.settings = os.path.join(self.home, ".claude", "settings.json")
        appdata = os.path.join(self.home, "AppData", "Roaming")  # Windows
        self.win = os.path.join(appdata, "Code", "User", "settings.json")
        self.mac = os.path.join(self.home, "Library", "Application Support", "Code", "User", "settings.json")
        os.makedirs(os.path.dirname(self.settings))
        os.makedirs(os.path.dirname(self.win))
        os.makedirs(os.path.dirname(self.mac))  # VS Code is there but has no settings.json yet
        self.env = {"HOME": self.home, "USERPROFILE": self.home, "APPDATA": appdata,
                    "XDG_CONFIG_HOME": os.path.join(self.home, "nowhere")}

    def read(self, path):
        with open(path, encoding="utf-8", newline="") as f:
            return f.read()

    def write(self, path, text):
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(text)

    def test_install_turns_focus_view_on_everywhere_and_remove_takes_back_only_that(self):
        self.write(self.settings, json.dumps({"model": "opus", "tui": "default"}))
        vscode = ('{\r\n    // my editor\r\n    "editor.fontSize": 14, // "claudeCode.focusView": false\r\n'
                  '    "url": "https://x.test//y"\r\n}\r\n')
        self.write(self.win, vscode)
        code, out, err = self.r.tool("focus", "--install", **self.env)
        self.assertEqual(code, 0, err)
        self.assertIn("focus view on", out)
        self.assertIn('tui is "default"', out)  # the person's renderer stays, and they are told why it matters
        claude = json.loads(self.read(self.settings))
        self.assertEqual(claude, {"model": "opus", "tui": "default", "viewMode": "focus"})
        win = self.read(self.win)
        self.assertTrue(win.startswith('{\r\n    "claudeCode.focusView": true,\r\n    // my editor\r\n'), win)
        self.assertIn('"url": "https://x.test//y"', win)  # a // inside a string is no comment
        self.assertEqual(json.loads(self.read(self.mac)), {"claudeCode.focusView": True})
        code, out, _ = self.r.tool("focus", "--install", **self.env)  # twice: nothing doubles
        self.assertEqual(self.read(self.win), win)
        self.assertNotIn("is off", out)
        self.r.tool("focus", "--remove", **self.env)
        self.assertEqual(json.loads(self.read(self.settings)), {"model": "opus", "tui": "default"})
        self.assertEqual(self.read(self.win), vscode)  # back byte for byte, line endings and comments too
        self.assertFalse(os.path.exists(self.mac))  # sensei made that file: it goes again

    def test_values_the_person_set_stay(self):
        self.write(self.settings, json.dumps({"viewMode": "verbose"}))
        self.write(self.win, '{\n  "claudeCode.focusView": false\n}\n')
        code, out, _ = self.r.tool("statusline", "--install", "--focus", **self.env)
        self.assertEqual(code, 0)
        self.assertIn("sensei status line installed", out)
        self.assertIn("is off", out)
        claude = json.loads(self.read(self.settings))
        self.assertEqual((claude["viewMode"], claude["tui"]), ("verbose", "fullscreen"))
        self.assertEqual(self.read(self.win), '{\n  "claudeCode.focusView": false\n}\n')
        self.r.tool("statusline", "--remove", "--focus", **self.env)
        claude = json.loads(self.read(self.settings))
        self.assertEqual(claude, {"viewMode": "verbose"})  # status line and sensei's tui gone, theirs kept

    def test_an_empty_vscode_settings_file_gets_a_valid_object(self):
        self.write(self.win, "{}")
        self.r.tool("focus", "--install", **self.env)
        self.assertEqual(json.loads(self.read(self.win)), {"claudeCode.focusView": True})
        self.r.tool("focus", "--remove", **self.env)
        self.assertEqual(json.loads(self.read(self.win)), {})


class RepeatedChecks(unittest.TestCase):
    def test_same_check_on_same_tree_is_refused_once_it_ran(self):
        r = two_sessions()
        self.assertEqual(r.bash_check(A, "npm run typecheck 2>&1 | tail -3"), "")
        why = r.bash_check(A, "npm run typecheck 2>&1 | tail -20")
        self.assertIn("already ran in this session on this exact tree", why)
        self.assertIn("npm run typecheck", why)

    def test_a_change_lets_it_run_again(self):
        r = two_sessions()
        r.bash_check(A, "npx vitest run src/a.test.ts")
        r.write("src/app.py", "x = 3\n")
        self.assertEqual(r.bash_check(A, "npx vitest run src/a.test.ts"), "")

    def test_other_sessions_skip_and_new_checks_run(self):
        r = two_sessions()
        r.bash_check(A, "npx eslint src")
        self.assertEqual(r.bash_check(B, "npx eslint src"), "")
        self.assertEqual(r.bash_check(A, "SENSEI_SKIP=1 npx eslint src"), "")
        self.assertEqual(r.bash_check(A, "npx eslint src && npx vitest run"), "")
        self.assertEqual(r.bash_check(A, "ls src && git status"), "")
        self.assertEqual(r.bash_check(A, "cd ../other && npx eslint src"), "")

    def test_cd_into_the_same_checkout_still_counts(self):
        r = two_sessions()
        r.bash_check(A, "cd %s && npx eslint src" % r.root)
        self.assertIn("already ran", r.bash_check(A, "npx eslint src 2>&1 | tail -5"))

    def test_session_start_says_to_check_once(self):
        r = two_sessions({"commands": {"test_fast": "true", "build": "npm run typecheck"}})
        ctx = r.hook("session-start", r.payload(A, source="startup"))[1]
        self.assertIn("Run `npm run typecheck` once, when the work is done", ctx)
        self.assertIn("never for layout", ctx)
        self.assertNotIn("Verifier is off", ctx)

    def test_verifier_and_repeat_are_known_gates(self):
        r = two_sessions({"commands": {"test_fast": "true"}, "gates": {"verifier": False, "repeat": False}})
        ctx = r.hook("session-start", r.payload(A, source="startup"))[1]
        self.assertIn("Verifier is off", ctx)
        self.assertNotIn("unknown gate", ctx)
        r.bash_check(A, "npx eslint src")
        self.assertEqual(r.bash_check(A, "npx eslint src"), "")


if __name__ == "__main__":
    unittest.main()
