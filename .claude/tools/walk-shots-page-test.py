#!/usr/bin/env python3
"""Reason: a ruled flow. Check walk-shots-page.py: the tab lists each picture a session's own walk/ keeps."""

import importlib.util
import json
import os
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "lib"))
import registry  # noqa: E402
import shot_labels  # noqa: E402

spec = importlib.util.spec_from_file_location("walk_shots_page_test", os.path.join(HERE, "walk-shots-page.py"))
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)


class OwnPictures(unittest.TestCase):
    """A driver saved its deploy's pictures where its tab never read."""

    def setUp(self):
        self.work = tempfile.TemporaryDirectory()
        self.addCleanup(self.work.cleanup)
        p = patch.object(registry, "WORK", self.work.name)
        p.start()
        self.addCleanup(p.stop)

    def put(self, nn: str, rel: str) -> None:
        """One picture in session NN's folder."""
        path = os.path.join(self.work.name, nn, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(b"png")

    # Guards: a deploy's picture saved in walk/ shows on any session's tab; a driver's own
    # pictures lost among its drive's, rather than under their own heading.
    def test_a_session_shows_its_own_walk_pictures_beside_its_drives(self):
        self.put("13", "walk/deploy/2026-11-27-1924/windows/1-login-window-phone.png")
        with patch.object(tool, "teams", return_value=[]):
            got = tool.shots("13")
        self.assertEqual([s["name"] for s in got], ["1-login-window-phone"])
        self.assertEqual(got[0]["journey"], "2026 11 27 1924 · Windows")
        # Guards: nine peers' pictures all headed "Api calls", no peer named.
        self.put("06", "walk/chrome/peer-one/api-calls/1-keys.png")
        with patch.object(tool, "teams", return_value=[]):
            self.assertEqual(tool.shots("06")[0]["journey"], "Peer one · Api calls")

        look = {"j": "20/sign-up", "team": "20 · build", "journey": "sign-up", "name": "form · open · 1500",
                "time": "", "at": 0, "file": ""}
        with patch.object(tool, "teams", return_value=[("20", "20 · build")]), \
             patch.object(tool, "pictures", return_value=[look]):
            got = tool.shots("13")
        self.assertEqual([s["team"] for s in got], ["20 · build", tool.OWN])
        self.assertEqual(got[1]["name"], "1-login-window-phone")

    # Guards: a team's pictures on no tab, and a picture hidden in silence for its name.
    def test_a_teams_pictures_show_by_mission_and_none_hides(self):
        self.put("60", "missions/AC-walk/decline/02-read-the-reason-en-390.png")
        self.put("60", "missions/AC-walk/decline/01-open-the-list-en-390.png")
        self.put("60", "missions/AF-walk/past-day-30-en-390-1.png")
        for nn, k in (("60", ""), ("61", "AC")):
            with open(os.path.join(self.work.name, "60", "stages.json"), "w") as f:
                f.write('{"stages": [{"missions": [{"id": "AC", "name": "member reads"}]}]}')
            with patch.object(tool.plans, "owners", return_value={nn: ("60", k)} if k else {}):
                got = [(s["team"], s["journey"], s["name"]) for s in tool.shots(nn)]
            self.assertEqual(got[:2], [("60-AC · member reads", "Decline", "01-open-the-list-en-390"),
                                       ("60-AC · member reads", "Decline", "02-read-the-reason-en-390")])
            self.assertEqual(got[2:], [] if k else [("60-AF", tool.UNNAMED, "past-day-30-en-390-1")])

    # Guards: a step's Mac and phone in two rows, a picture hidden behind another of its step, and a site guessed.
    def test_a_step_holds_its_sizes_and_languages_and_says_only_what_its_label_does(self):
        for name in ("01-welcome-en-1512", "01-welcome-es-390", "01-welcome-en-390", "02-Mac-save", "02-phone-save", "02-phone-save-390"):
            self.put("60", f"walk/chrome/reference/errors/{name}.png")
        shot_labels.write(os.path.join(self.work.name, "60/walk/chrome/reference/errors"),
                          {"*": {"kind": "Peer", "site": "Reference"}, "01-welcome-en-390.png": {"address": "docs.example.com/api"},
                           "02-Mac-save.png": {"kind": "A guess"}})
        self.put("60", "walk/app/old/save/1-open.png")
        with patch.object(tool, "teams", return_value=[]):
            got = {j["group"]: j for j in tool.sheet("60", tool.shots("60"))}
        self.assertEqual([got["Reference"]["journey"], got["Reference"]["who"]], ["Reference", "60 · This session"])
        self.assertEqual([(s["n"], s["title"], {la: sorted(p) for la, p in s["pics"].items()}) for s in got["Reference"]["steps"]],
                         [("01", "Welcome", {"en": ["Mac", "Phone"], "es": ["Phone"]}), ("02", "Save", {"": ["Mac", "Phone"]}),
                          ("02", "Save", {"": ["Phone"]})])
        self.assertEqual(got["Reference"]["steps"][0]["label"]["site"], "Reference")
        self.assertEqual([s["label"] for s in got["Old · Save"]["steps"]], [{}])

    # Guards: one company under nine headings, one per page.
    def test_a_company_heads_its_pages_once_and_a_site_its_walks(self):
        for at, rel in enumerate(("peer/peerone/api-home/01-api-home-mac-en", "peer/peertwo/api-home/01-api-home-mac-en",
                                  "ours/docs/sign-up/01-open-mac-en", "peer/peerone/errors/01-codes-mac-en",
                                  "peer/peerone/errors/02-retry-mac-en", "ours/docs/log-in/01-open-mac-en",
                                  "peer/peerone/themes/bad")):
            self.put("60", f"walk/{rel}.png")
            os.utime(os.path.join(self.work.name, "60/walk", f"{rel}.png"), (at, at))
        shot_labels.write(os.path.join(self.work.name, "60/walk/peer/peerone/themes"), {"*": {"kind": "Peer", "site": "peerone"}})
        with patch.object(tool, "teams", return_value=[]):
            got = tool.sheet("60", tool.shots("60"))
        self.assertEqual([(j["group"], j["inside"], [(s["n"], s["title"]) for s in j["steps"]]) for j in got],
                         [("Peerone", "", [("", "Api home"), ("01", "Codes"), ("02", "Retry")]),
                          ("Peertwo", "", [("", "Api home")]),
                          ("Docs", "Sign up", [("01", "Open")]), ("Docs", "Log in", [("01", "Open")]),
                          (f"{tool.UNNAMED} · Peerone · Themes", "", [("", "bad")])])

    # Guards: a new-named picture read by today's old pattern: its size word, dark theme and state lost.
    def test_a_new_name_gives_its_size_look_and_language(self):
        for name in ("01-open-phone-land-en", "01-open-mac-en", "01-open-mac-en-dark-after", "02-save-phone-es"):
            self.put("60", f"walk/ours/docs/sign-up/{name}.png")
        with patch.object(tool, "teams", return_value=[]):
            step = tool.sheet("60", tool.shots("60"))[0]["steps"]
        looks = {s["look"]: s["pics"] for s in step[:1]} | step[0]["alt"]
        self.assertEqual([(s["n"], s["title"]) for s in step], [("01", "Open"), ("02", "Save")])
        self.assertEqual({k: sorted(v["en"]) for k, v in looks.items()}, {"": ["Mac", "Phone"], "dark-after": ["Mac"]})
        self.assertEqual(sorted(step[1]["pics"]["es"]), ["Phone"])

    # Guards: my notes typed with no picture named, or naming a file outside my sessions' folders.
    def test_send_types_each_note_after_its_picture(self):
        self.put("60", "walk/a/b/c/1-open.png")
        here = os.path.relpath(os.path.join(self.work.name, "60/walk/a/b/c/1-open.png"), registry.ROOT)
        typed = []
        with patch.object(tool.page, "typable", return_value=("", {}, "pane")), \
             patch.object(tool.panes, "say", lambda pane, line: typed.append((pane, line)) or True):
            send = lambda *notes: tool.take("60", {"notes": [json.dumps([{"file": f, "text": t} for f, t in notes])]})
            self.assertEqual(send((here, "The button\nis cut.")).outside(), "")
            for wrong in ([], [("/etc/passwd.png", "Look.")], [(here, "  ")]):
                self.assertIn("Nothing was typed.", send(*wrong))
        self.assertEqual(typed, [("pane", f"My notes on your screenshots: 1. {here}: The button is cut.")])

    # Guards: an address kept with its secret, and one of our sites named as another.
    def test_a_label_names_our_site_and_keeps_no_secret(self):
        with patch.object(shot_labels.project, "BAND", [("Admin", [(5200, "Frontend")])]), \
                patch.object(shot_labels.project, "SHARED", {"names": {5200: "https://local-app.example.com"}}), \
                patch.object(shot_labels.project, "DEPLOYED", {5200: "https://local-pages.example.com"}):
            known = shot_labels.sites()
        patched = patch.object(shot_labels, "OURS", known)
        patched.start()
        self.addCleanup(patched.stop)
        for address, site in (("https://local-app.example.com/docs/settings?key=sk_1", "Docs"),
                              ("http://localhost:5200/projects/7#top", "Admin"),
                              ("https://local-pages.example.com/p/token-abc", "Our page")):
            got = shot_labels.ours(address)
            self.assertEqual(got["site"], site)
            self.assertNotRegex(got["address"], r"[?#]|key|token")
        self.assertEqual(shot_labels.ours("http://localhost:9999/x"), {})


if __name__ == "__main__":
    unittest.main(verbosity=1)
