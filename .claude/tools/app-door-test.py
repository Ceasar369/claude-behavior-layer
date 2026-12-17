#!/usr/bin/env python3
"""Check app-door.py's refusals: the app chat types, ends, launches and reads only what its door allows."""

import json
import os
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))


def source(path: str) -> str:
    with open(path, encoding="utf-8") as f:
        return f.read()


# The door loaded as a module, with pressed(), the launch and the reaper
# stubbed: nothing here reaches 1100, iTerm or a session.

def loaded():
    import importlib.util
    spec = importlib.util.spec_from_file_location("app_door", os.path.join(HERE, "app-door.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class Tools(unittest.TestCase):

    def stub(self, owner, name, value):
        """A shared module's name replaced for one test, then put back."""
        p = mock.patch.object(owner, name, value)
        p.start()
        self.addCleanup(p.stop)

    def setUp(self):
        self.v = loaded()
        self.stub(self.v.door, "shut", lambda: False)
        self.stub(self.v.door, "log", lambda *a: None)
        # Every order a test makes lands in a folder of its own, never on my 1100.
        orders = tempfile.mkdtemp()
        self.stub(self.v.show, "FOLDER", orders)
        self.stub(self.v.show, "ORDER", os.path.join(orders, "order.json"))
        self.posts, self.answer = [], (200, "")
        self.v.pressed = lambda path, form: (self.posts.append((path, form)), self.answer)[1]
        self.v.fetched = lambda path: ""
        # What the chat last read lives in a folder of its own, read up to date.
        self.v.READ = os.path.join(tempfile.mkdtemp(), "read.json")
        self.v.mark_read(rules=self.v.rules_now(), tools=self.v.tools_now())

    def call(self, tool_name, **args):
        return self.v.call(tool_name, args)

    # Guards: a writing tool listed as read-only, so the Claude app runs it without my click;
    # the app chat acting on rules I changed since it read them.
    def test_a_writing_tool_waits_for_my_click_and_every_call_for_my_rules(self):
        served = self.v.answer({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})["result"]["tools"]
        self.assertEqual([t["name"] for t in served], [
            "read_rules", "list_sessions", "read_session", "read_session_files", "read_file", "list_folder",
            "read_wave", "read_agenda", "read_system", "read_skills", "read_launch", "read_explanation",
            "read_library", "search_library", "read_word", "read_graph", "show_page", "draft_reply",
            "mark_library_review", "write_launch", "launch_rows", "stop_session", "set_system", "answer_item",
            "send_message"])
        for n, t in enumerate(served, 1):
            self.assertIs(t["annotations"]["readOnlyHint"], n <= 19, t["name"])

        self.stub(self.v.page, "colours", lambda: {})
        self.v.mark_read(rules="older")
        refused = ("My rules changed since you read them. Call read_rules, then make this call again.", True)
        self.assertEqual(self.call("list_sessions"), refused)
        self.assertEqual(self.call("stop_session", session="04"), refused)
        self.assertEqual(self.posts, [])
        words, failed = self.call("read_rules")
        self.assertFalse(failed)
        self.assertEqual(words, source(self.v.RULES).strip())
        self.assertEqual(self.call("list_sessions"), ("No session is running.", False))

    # ---- my own launch page ----

    def fake_mine(self, rows):
        """My own launch page holding these rows, read afresh at each load."""
        lp = type("L", (), {})()
        lp.load = lambda nn: [dict(r) for r in rows] if nn == "00" else []
        lp.scheduled = lambda nn: ""
        lp.system = lambda row, key: {"account": "1", "model": "claude-opus-5-5", "effort": "medium"}[key]
        self.stub(self.v.page, "tool", lambda name: {"launch-page": lp}[name])
        self.stub(self.v.launch, "line", lambda row: "claude ...")
        self.shown = []
        self.stub(self.v.show, "show", lambda target, place="", mark="", stay=False: self.shown.append((target, stay))
                  or f"1100 shows {target}.")

    # Guards: the app chat overwriting or removing a launch row I wrote, or launching a row
    # of mine, which waits for my own press.
    def test_the_app_chat_changes_removes_or_launches_only_rows_it_wrote(self):
        self.fake_mine([{"uid": 1, "name": "mine"},
                        {"uid": 2, "by": "app", "name": "cache", "message": "Go.", "model": "claude-opus-5-5"}])
        self.assertEqual(self.call("write_launch", row="1", account="2"),
                         ("Row 1 is yours, not the app chat's. It stays as it is.", True))
        self.assertEqual(self.call("write_launch", row="9", account="2"),
                         ("Your launch page has no row 9. Nothing was written.", True))
        self.assertEqual(self.posts, [])
        self.assertFalse(self.call("write_launch", row="2", model="system", account="3")[1])
        self.assertEqual(json.loads(self.posts[-1][1]["rows"])[1],
                         {"uid": 2, "by": "app", "name": "cache", "message": "Go.", "model": "claude-opus-5-5",
                          "account": "3"})
        self.assertEqual(self.call("write_launch", row="2", remove=True),
                         ("Row 2 is gone from your launch page.", False))
        self.assertEqual((json.loads(self.posts[-1][1]["rows"]), self.posts[-1][1]["seen"]),
                         ([{"uid": 1, "name": "mine"}], "[1, 2]"))

        self.posts.clear()
        rows = [{"uid": 1, "name": "mine", "n": "04"}, {"uid": 2, "by": "app", "name": "cache", "n": "05"}]
        self.fake_mine(rows)
        self.assertEqual(self.call("launch_rows", session="00"), (
            "Launching the 1 row the app chat wrote on your launch page. Your other rows stay as they are.", False))
        self.assertEqual(self.posts, [("/p/launch/00", {"act": "launch", "rows": json.dumps(rows),
                                                        "seen": "[1, 2]", "only": "[2]"})])
        self.fake_mine(rows[:1])
        self.assertEqual(self.call("launch_rows", session="00"), (
            "No row on your launch page is one the app chat wrote. Yours wait for your own press. Nothing launched.",
            True))
        self.assertEqual(len(self.posts), 1)

    # ---- typing, answering, ending ----

    # Guards: a message typed into the wrong pane, or into a session at a dialog; a wave sent
    # without my press, or my feedback overwritten by empty words.
    def test_a_message_reaches_each_session_named_and_an_answer_never_sends(self):
        typed = []
        ok = {"02": "", "05": "", "08": "Session 08 sits at a dialog. Nothing was typed."}
        self.stub(self.v.page, "typable", lambda nn, statuses: (ok.get(nn, "none"), {}, f"pane-{nn}"))
        # My send is mine: a line typed as anyone else's never lands.
        self.stub(self.v.panes, "say", lambda pane, line, by=None: typed.append((pane, line)) or by == "")
        self.assertEqual(self.call("send_message", sessions="02, 5", text="Fix gap 1."),
                         ("Sent to sessions 02 and 05.", False))
        self.assertEqual(self.call("send_message", sessions="02", text="One."), ("Sent to session 02.", False))
        self.assertEqual(self.call("send_message", sessions="02 08", text="Two."),
                         ("Session 08 sits at a dialog. Nothing was sent. No session got it.", True))
        self.assertEqual(self.call("send_message", sessions="02", text="  "), ("Nothing to send.", True))
        self.assertEqual(self.call("send_message", sessions="all", text="Hi."),
                         ("Name each session by its two digits. Nothing was sent.", True))
        self.assertEqual(typed, [("pane-02", "Fix gap 1."), ("pane-05", "Fix gap 1."), ("pane-02", "One.")])

        self.assertEqual(self.call("answer_item", session="02", item="1", answer="agree"),
                         ("Item 1: agree saved on session 02's Clarify tab. Send stays yours.", False))
        self.call("answer_item", session="02", item="2", answer="feedback", text="Drop the formal name.")
        self.assertEqual(self.posts, [("/p/clarify/02", {"act": "agree", "n": "1", "on": "yes"}),
                                      ("/p/clarify/02", {"act": "feedback", "n": "2", "text": "Drop the formal name."})])
        self.assertEqual(self.call("answer_item", session="02", item="3", answer="feedback"),
                         ("Feedback needs its words. Nothing was saved.", True))
        self.answer = (409, "Wave 1 has no item 9. Nothing was saved.")
        self.assertEqual(self.call("answer_item", session="02", item="9", answer="agree"),
                         ("Wave 1 has no item 9. Nothing was saved.", True))
        self.assertEqual(len(self.posts), 3)

    # Guards: a session not running ended, its folder and work deleted; ending a session,
    # or closing a pane, other than the one named.
    def test_stop_session_ends_only_the_running_session_named(self):
        self.v.reaper = lambda: self.fail("the reaper is never loaded")
        with mock.patch.object(self.v.registry, "entries", lambda: {"05": {"session_id": "abc"}}), \
                mock.patch.object(self.v.registry, "pid_of", lambda r: 0):
            self.assertEqual(self.call("stop_session", session="05"),
                             ("Session 05 is not running. Nothing was ended.", True))
            self.assertEqual(self.call("stop_session", session="06"),
                             ("Session 06 is not running. Nothing was ended.", True))

        ended, closed = [], []
        record = {"session_id": "abc"}
        self.stub(self.v.registry, "entries", lambda: {"05": record})
        self.stub(self.v.registry, "pid_of", lambda r: 4242)
        fake = type("R", (), {})()
        fake.panes = type("P", (), {"pane": staticmethod(lambda r: "pane-5")})()
        fake.end = lambda n, r: (ended.append((n, r)), (4242, ""))[1]
        fake.close = lambda pids, shut: closed.append((pids, shut))
        self.v.reaper = lambda: fake
        self.stub(self.v.threading, "Thread", lambda target, args, daemon: type(
            "T", (), {"start": lambda s: target(*args)})())
        # A hold on its files keeps it running.
        fake.saved = lambda n: ("Nothing was saved.", True)
        self.assertEqual(self.call("stop_session", session="5"),
                         ("Session 05 still runs: its files are not all saved.\nNothing was saved.", True))
        self.assertEqual((ended, closed), ([], []))
        fake.saved = lambda n: ("", False)
        self.assertEqual(self.call("stop_session", session="5"),
                         ("Session 05 ended.", False))
        self.assertEqual((ended, closed), ([("05", record)], [([4242], ["pane-5"])]))

    # ---- files ----

    def fake_project(self):
        root = os.path.realpath(tempfile.mkdtemp())
        os.makedirs(os.path.join(root, "docs"))
        for rel, data in [("docs/a.md", b"a\n"), ("secret.env", b"KEY=1\n")]:
            with open(os.path.join(root, rel), "wb") as f:
                f.write(data)
        outside = tempfile.mkdtemp()
        with open(os.path.join(outside, "x.md"), "w") as f:
            f.write("outside\n")
        os.symlink(os.path.join(outside, "x.md"), os.path.join(root, "link.md"))
        self.stub(self.v.door, "ROOT", root)
        self.v.tracked = lambda: {"docs/a.md", "link.md"}

    # Guards: a secret read out, from a file git does not track or one outside the project.
    def test_read_file_refuses_untracked_or_escaping(self):
        self.fake_project()
        for path in ("secret.env", "../x.md", "/etc/passwd", "docs/../../x.md", "link.md", "docs"):
            words, failed = self.call("read_file", path=path)
            self.assertTrue(failed, path)
            self.assertTrue(words.startswith("Git tracks no file"), path)


if __name__ == "__main__":
    unittest.main(verbosity=1)
