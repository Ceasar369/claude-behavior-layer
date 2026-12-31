#!/usr/bin/env python3
"""Reason: a ruled flow. Check a prototype asked for in my own words: one drawer holding them, nobody behind it, then one fresh builder."""

import contextlib
import json
import os
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "lib"))
import page  # noqa: E402
import prototype_ask as ask  # noqa: E402
import prototype_asked  # noqa: E402
import prototypes  # noqa: E402
import registry  # noqa: E402
import serve  # noqa: E402
import trial  # noqa: E402

WORDS = "Prototype the Themes page, with a search \"on top\"."
THEMES = [("themes", "customer", "/settings/themes"), ("members", "customer", "/members"), ("members", "operator", "/members")]

# The real one: each test stands one in for it.
TODAY = ask.today


class Ask(unittest.TestCase):

    def setUp(self):
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        stack.enter_context(trial.world())
        app = tempfile.mkdtemp(prefix="ask-")
        self.addCleanup(shutil.rmtree, app, ignore_errors=True)
        self.app, self.rows, self.kept, self.fails = app, [], [], ""
        self.sends = page.tool("prototype-page")
        claims = page.tool("prototype")
        for owner in (prototypes, self.sends, claims):
            stack.enter_context(patch.object(owner, "APP", app))
            stack.enter_context(patch.object(owner, "ROUTES", os.path.join(app, "src", "routes")))
        # One copy of the tool, so its folder is the made-up one.
        real = page.tool
        stack.enter_context(patch.object(page, "tool", lambda name: claims if name == "prototype" else real(name)))
        stack.enter_context(patch.object(ask, "places", lambda: THEMES))
        stack.enter_context(patch.object(ask, "today", self.today))
        stack.enter_context(patch.object(ask, "boots", self.boots))
        stack.enter_context(patch.object(ask.iterm, "tree", lambda: []))

    def today(self, subject, name, site, at):
        self.kept.append((subject, site, at))
        return "Today is kept."

    def boots(self, row, by=""):
        self.rows.append(dict(row))
        if self.fails:
            registry.release(row["n"])
        return self.fails

    # Guards: a session I asked for a prototype opened its drawer in a tab of its own.
    def test_a_drawer_a_session_starts_opens_below_it_and_my_press_keeps_its_tab(self):
        with patch.object(ask.panes, "anchor", lambda by: f"P{by}"):
            ask.opened(WORDS, by="05")
            ask.builder("themes", "g1/v1", "05")
        self.assertEqual(self.rows[0]["at"], {"anchor": "p:P05", "side": "down"})
        self.assertNotIn("tab", self.rows[0])
        self.assertEqual(ask.seat("themes")["tab"], "N1")

    def test_my_words_open_one_codex_drawer_and_my_lock_in_one_fresh_claude(self):
        [(_, _, said)] = ask.opened(WORDS)
        [row] = self.rows
        n = row["n"]
        self.assertIn(f"Session {n}, Codex, draws themes", said)
        self.assertEqual(row["ai"].split("-")[0], "codex")
        self.assertIn(f'They are: "{WORDS}"', row["message"])
        self.assertEqual(self.kept, [("themes", "customer", "/settings/themes")])
        # The drawer holds it: no other session does.
        self.assertEqual(prototypes.holders("themes"), [n])
        self.assertEqual(prototype_asked.asked("themes")["words"], WORDS)
        self.assertTrue(prototype_asked.draws(n))
        with open(os.path.join(self.app, "themes", "g1.claim")) as f:
            self.assertEqual(f.read(), n)

        with open(os.path.join(self.app, "themes", "g1.json"), "w") as f:
            json.dump({"generation": 1, "variations": [{"id": "v1", "looks": [
                {"n": "1", "title": "Today", "group": "A"}, {"n": "2", "title": "Proposed", "group": "A"}]}]}, f)
        press = lambda: self.sends.take(n, "themes", {"pick": ["1/v1"], "looks": ["A:2"]})
        got = press()
        self.assertIsInstance(got, serve.Typing)
        # A second press while it starts opens no second builder.
        self.assertIn("builds themes already", press())
        got.run()
        builder = self.rows[1]
        self.assertEqual((len(self.rows), builder.get("ai"), builder["work"]), (2, None, ask.CLAUDE_WORK))
        self.assertNotEqual(builder["n"], n)
        self.assertIn("`prototype-lock-in` with exactly `g1/v1 · A: look 2`", builder["message"])

    def test_a_builder_my_words_named_gets_my_lock_in_and_no_session_starts(self):
        ask.opened(WORDS)
        ask.keep("themes", {**prototype_asked.asked("themes"), "builds": "05"})
        typed = []
        with patch.object(self.sends.page, "typable", lambda n, ok: ("", {}, f"pane-{n}")), \
                patch.object(self.sends.panes, "say", lambda pane, line: typed.append((pane, line)) or True):
            self.assertEqual(self.sends.take(self.rows[0]["n"], "themes", {"pick": ["1/v1"], "looks": ["A:2"]}).run(), "")
        [(pane, line)] = typed
        self.assertEqual((pane, len(self.rows)), ("pane-05", 1))
        self.assertIn("prototype.py hold 05 themes", line)

    def test_a_page_moved_while_it_was_kept_is_kept_again(self):
        import prototype_site
        tries = []

        def site(*_):
            tries.append(1)
            if len(tries) < ask.TRIES:
                sys.exit(f"Another session changed this site while it was kept. {prototype_site.AGAIN}")
            return "Today is kept."
        with patch.object(prototype_site, "site", site):
            self.assertIn("Today is kept.", TODAY("themes", "themes", "customer", "/settings/themes"))
        self.assertEqual(len(tries), ask.TRIES)

    def test_a_prototype_being_drawn_opens_on_its_drawer(self):
        ask.opened(WORDS)
        n = self.rows[0]["n"]
        with patch.object(registry, "entries", lambda: {n: {"number": n, "title": f"{n}-themes", "ai": "codex-1"}}):
            self.assertEqual([(e["subject"], e["draws"]) for e in self.sends.drawing()], [("themes", n)])
            self.assertEqual(self.sends.asked("subject=themes"), ("themes", n))
            shelf = self.sends.draw_shelf({"locked": [], "saved": [], "drawing": self.sends.drawing()})
            alone = self.sends.drawn_page(self.sends.readable(n, "themes"))
            home = page.tool("workstation").model()
        # Guards: a drawing I asked for myself had no tab on its own session, so I never found what it asked me.
        tabs = [home["pages"][k] for k in home["hubs"][n]["tabs"]]
        self.assertEqual([p["kind"] for p in tabs][:2], ["prototype", "transcript"])
        self.assertEqual(tabs[0]["path"], f"{prototypes.BASE}?subject=themes&session={n}")
        # Not picked yet, it is listed, and my words there reach who draws it.
        self.assertIn(f'href="{prototypes.BASE}?subject=themes&amp;session={n}">Themes</a>', shelf)
        for part in ("G1 is being drawn", f"Send to {n}</button>", 'id="back"'):
            self.assertIn(part, alone)

    def test_two_ais_named_open_two_sessions_each_on_its_own_prototype(self):
        ask.opened("Prototype the Themes page, with Codex and Gemini")
        self.assertEqual([r["ai"].split("-")[0] for r in self.rows], ["codex", "gemini"])
        self.assertEqual([s for s, *_ in self.kept], ["themes", "themes-2"])
        self.assertNotEqual(self.rows[0]["n"], self.rows[1]["n"])

    def test_a_drawer_that_never_starts_leaves_nothing(self):
        self.fails = "codex-1 has nothing left this week."
        with self.assertRaises(SystemExit) as stop:
            ask.opened(WORDS)
        self.assertIn("nothing left this week", str(stop.exception))
        self.assertFalse(os.path.exists(os.path.join(self.app, "themes")))
        self.assertFalse(registry.reserved(self.rows[0]["n"]))

    def test_a_page_two_sites_hold_is_asked_never_guessed(self):
        with self.assertRaises(SystemExit) as stop:
            ask.place("prototype the members page")
        self.assertIn("--page operator:/members", str(stop.exception))
        self.assertEqual(ask.place("prototype the operator members page")[1], "operator")


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0], *sys.argv[1:]])
