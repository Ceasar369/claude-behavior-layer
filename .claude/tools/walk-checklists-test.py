#!/usr/bin/env python3
"""Check walk-checklists.py on a section of its own, in a walks/ of its own, never the real one."""

import importlib.util
import os
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("walk_checklists_test", os.path.join(HERE, "walk-checklists.py"))
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)

ANGLES = ("**Angles** · Empty: 1a · Wrong shape: 1a · Limits: 1b · Twice: none, one press sends once"
          " · Cut short: 1b · Someone else: none, nobody is logged in · Time: Not designed")

CHECKLIST = """# Sign · checklist

Up: [[app/sign/sign-MOC|Sign]]

Every sign check, your mark and the tester's: ✅ passed, ⬜ not passed yet, — not yours.

## [[app/sign/sign-up|Sign up]]

| # | Check | What it checks | You | Tester |
|---|---|---|:-:|:-:|
| 1 | Sign up 1 | Type the email | ✅ | ✅ |
| 2 | Sign up 1a | A wrong email is refused | — | ✅ |
| 3 | Sign up 1b | A long email is cut | — | ⬜ |
"""


def journey(angles=None):
    """Sign up, its Angles line after its End when given."""
    lines = ["# Sign up", "", "Up: [[app/sign/sign-MOC|Sign]]", "", "Signing up.", "",
             "**Start** · Logged out.", "", "**Prep** · None.", "", "**End** · Logged in.", ""]
    if angles:
        lines += [angles, ""]
    lines += ["### Sign up 1 · Type the email", "", "*Sign up · /signup · nobody*", "",
              "**Do** · Type walk@seed.test.", "", '**See** · "Welcome".', "",
              "> [!note]- Details the tester checks (2)",
              '> - **a · A wrong email is refused** · walk → "Enter an email."',
              '> - **b · A long email is cut** · 300 letters → the field holds 254.', ""]
    return "\n".join(lines)


DOCS_ANGLES = ("**Angles** · Error codes: a · Limits: none, it takes no value · Retry: none, it moves nothing"
               " · Events: none, it writes none · Staging and live: none, both read alike · Wrong key: none, its link to Calls")


def docs(covers):
    """One docs step, Docs 1, its italic line ending on `covers`, its Angles line after it."""
    return "\n".join([
        "# Sign · Docs", "", "Up: [[app/sign/sign-MOC|Sign]]", "", "Its pages.", "",
        "**Start** · The docs site.", "", "**Prep** · None.", "", "**End** · Nothing to reset.", "",
        "### Docs 1 · Sign up", "", f"*localhost:3000/sign-up · pages/sign-up.md · {covers}*", "",
        DOCS_ANGLES, "", '**See** · "Sign up".', "",
        "> [!note]- Details the tester checks (1)", "> - **a · Every link lands** · Each link opens its page.", ""])


class WalkChecklistsTest(unittest.TestCase):
    def setUp(self):
        self.work = tempfile.TemporaryDirectory()
        self.addCleanup(self.work.cleanup)
        p = patch.object(tool, "WALKS", self.work.name)
        p.start()
        self.addCleanup(p.stop)
        self.section = os.path.join(self.work.name, "app", "sign")
        os.makedirs(self.section)
        self.write("0-checklist.md", CHECKLIST)

    def write(self, name, text):
        path = os.path.join(self.section, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)

    def read(self, name="0-checklist.md"):
        with open(os.path.join(self.section, name), encoding="utf-8") as f:
            return f.read()

    def build(self):
        with patch.object(sys, "argv", ["walk-checklists.py", self.section]), patch("builtins.print"):
            tool.main()
        return self.read()

    # Guards: my passed mark on a journey detail overwritten by a rebuild.
    def test_a_journey_detail_is_the_testers_alone_and_a_passed_one_stays(self):
        held = self.read("0-checklist.md").replace("| 2 | Sign up 1a | A wrong email is refused | — | ✅ |", "| 2 | Sign up 1a | A wrong email is refused | ✅ | ✅ |")
        self.write("0-checklist.md", held.replace("| 3 | Sign up 1b | A long email is cut | — | ⬜ |", "| 3 | Sign up 1b | A long email is cut | ⬜ | ⬜ |"))
        self.write("sign-up.md", journey(ANGLES))
        text = self.build()
        self.assertIn("| 2 | Sign up 1a | A wrong email is refused | ✅ | ✅ |", text)
        self.assertIn("| 3 | Sign up 1b | A long email is cut | — | ⬜ |", text)

    # Guards: my walk marks lost when a rebuild meets a retitled step or detail.
    def test_a_renamed_step_takes_its_new_title_and_keeps_its_marks(self):
        self.write("sign-up.md", journey(ANGLES).replace("Sign up 1 · Type the email", "Sign up 1 · Enter the email")
                   .replace("A wrong email is refused", "A bad email is refused"))
        text = self.build()
        self.assertIn("| 1 | Sign up 1 | Enter the email | ✅ | ✅ |", text)
        self.assertIn("| 2 | Sign up 1a | A bad email is refused | — | ✅ |", text)
        self.assertNotIn("A wrong email is refused", text)

    # Guards: a looks checklist's mark, and a title only its row holds, wiped by a rebuild.
    def test_a_sweep_step_with_no_title_keeps_the_one_its_row_holds(self):
        self.write("sign-up.md", journey(ANGLES))
        self.write("looks/german.md", "# German\n\nUp: [[app/sign/looks/looks-MOC|Looks]]\n\nIts German.\n\n"
                   "### German · Sign up\n\n*Each word in German · Sign up 1*\n\n### German · Login\n\n*Each word · Login*\n")
        self.build()
        self.assertIn("| German · Login | Login | ⬜ | ⬜ |", self.read("looks/looks-checklist.md"))
        held = self.read("looks/looks-checklist.md").replace("| German · Sign up | Sign up | ⬜ | ⬜ |",
                                                             "| German · Sign up | The signup's words | ✅ | ⬜ |")
        self.write("looks/looks-checklist.md", held)
        self.build()
        self.assertIn("| German · Sign up | The signup's words | ✅ | ⬜ |", self.read("looks/looks-checklist.md"))

    # Guards: my layer export refusing: it rewrites an address only this test holds.
    def test_a_docs_steps_angles_line_follows_its_journeys(self):
        self.write("sign-up.md", journey(ANGLES))
        self.write("docs.md", docs("Sign up 1"))
        text = self.build()
        shown = "**Docs 1 · Angles** · " + DOCS_ANGLES[len("**Angles** · "):]
        self.assertIn(f"## [[app/sign/sign-up|Sign up]]\n\n{ANGLES}\n\n{shown}\n\n| # | Check |", text)
        self.assertIn("| Docs 1a | Every link lands | ⬜ | ⬜ |", text)


if __name__ == "__main__":
    unittest.main()
