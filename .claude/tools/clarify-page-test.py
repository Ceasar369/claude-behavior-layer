#!/usr/bin/env python3
"""Check the clarify page's presses, each on a wave of its own: my answers and
side note are saved and sent once, and never lost, replaced or typed twice.

  clarify-page-test.py
"""

import importlib.util
import io
import os
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("clarify_page_test", os.path.join(HERE, "clarify-page.py"))
clarify = importlib.util.module_from_spec(spec)
spec.loader.exec_module(clarify)
import serve  # noqa: E402

WAVE = "# Wave 3\nsent:\n\n## 1 · Port\nquestion: Which port?\n"


class Presses(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.path = os.path.join(work.name, "wave-3.md")
        with open(self.path, "w") as f:
            f.write(WAVE)
        # The wave file's own reading is lib/waves.py's, which the tool put in reach.
        p = patch.object(sys.modules["waves"], "waves", return_value=[(3, self.path)])
        p.start()
        self.addCleanup(p.stop)

    def press(self, **form):
        return clarify.take("05", {k: [v] for k, v in form.items()})

    def saved(self):
        with open(self.path) as f:
            return f.read()

    # Guards: a late press changing a wave already sent, or typing for it again.
    def test_no_wave_waiting_is_refused(self):
        with open(self.path, "w") as f:
            f.write(WAVE.replace("sent:", "sent: yes"))
        self.assertEqual(self.press(act="agree", n="1", on="yes"),
                         "Session 05 has no wave waiting on you. Nothing was saved.")
        self.assertEqual(self.press(act="send"), "Session 05 has no wave waiting on you. Nothing was typed.")

    # Guards: a second Send typing the line into the session's pane again.
    def test_two_sends_of_one_wave_send_it_once_and_type_one_line(self):
        """A second Send, pressed while the first still types, as a double
        click lands, types nothing and sends nothing: the wave goes once."""
        self.press(act="agree", n="1", on="yes")
        typed = []
        with patch.object(clarify.page, "typable", return_value=("", None, "pane-05")), \
                patch.object(clarify.panes, "say", side_effect=lambda pane, line, **kw: typed.append(line) or True):
            first, second = self.press(act="send"), self.press(act="send")
            said = [p.run() if isinstance(p, serve.Typing) else p for p in (first, second)]
            third = self.press(act="send")
        self.assertEqual(typed, ["/clarify-items"])
        self.assertEqual(said, ["", "Session 05 has no wave waiting on you. Nothing was typed."])
        self.assertEqual(third, "Session 05 has no wave waiting on you. Nothing was typed.")
        self.assertEqual(clarify.parse(self.saved())[0]["sent"], "yes")

    # Guards: my answers marked sent though their line never reached the session.
    def test_a_send_that_never_typed_leaves_the_wave_to_send_again(self):
        self.press(act="agree", n="1", on="yes")
        with patch.object(clarify.page, "typable", return_value=("", None, "pane-05")), \
                patch.object(clarify.page, "gone", return_value="Session 05's pane is gone."), \
                patch.object(clarify.panes, "say", return_value=False):
            self.assertEqual(self.press(act="send").run(), "Session 05's pane is gone.")
        self.assertEqual(clarify.parse(self.saved())[0]["sent"], "")

    # Guards: my feedback opening on "Agreed" read as a bare agree, its words lost.
    def test_an_agree_and_a_feedback_never_stand_together(self):
        """Each clears the other. Words opening with agreed are feedback, whole."""
        self.press(act="feedback", n="1", text="Use 1104.")
        self.press(act="agree", n="1", on="yes")
        _, items = clarify.parse(self.saved())
        self.assertEqual((items[0].get("agree"), items[0].get("feedback", "")), ("yes", ""))
        self.press(act="feedback", n="1", text="Agreed. Also ship port 1104.")
        _, items = clarify.parse(self.saved())
        self.assertEqual((items[0].get("agree", ""), items[0]["feedback"]), ("", "Agreed. Also ship port 1104."))
        out = io.StringIO()
        with patch.object(sys, "stdout", out):
            clarify.said(items)
        self.assertEqual(out.getvalue(), "1 · feedback:\n  Agreed. Also ship port 1104.\n")

    # Guards: my side note lost, never reaching the session.
    def test_my_side_note_saves_and_rides_after_the_line(self):
        self.assertEqual(self.press(act="note", text="Look at\nitem 1 first."), "")
        head, _ = clarify.parse(self.saved())
        self.assertEqual(head["note"], "Look at\nitem 1 first.")
        self.assertEqual(clarify.typed(head), "/clarify-items Side note: Look at item 1 first.")
        self.assertEqual(self.noted(head), "Side note:\n  Look at\n  item 1 first.\n")
        self.assertEqual(self.press(act="note", text=""), "")
        head, _ = clarify.parse(self.saved())
        self.assertNotIn("note:", self.saved())
        self.assertEqual(clarify.typed(head), "/clarify-items")
        self.assertEqual(self.noted(head), "Side note: none.\n")

    def noted(self, head: dict) -> str:
        out = io.StringIO()
        with patch.object(sys, "stdout", out):
            clarify.noted(head)
        return out.getvalue()

    # Guards: Send going while a session's proposed side note is unseen, which then reaches nobody.
    def test_send_waits_on_a_side_note_neither_taken_nor_skipped(self):
        _, items = clarify.parse(self.saved())
        for it in items:
            self.press(act="agree", n=it["n"], on="yes")
        self.press(act="propose", n="note", text="feedback\nby: 07\n> Ship item 2 first.")
        self.press(act="propose", n="note", text="feedback\nby: 09\n> Wait for 10.")
        self.assertEqual(self.press(act="send"), "Wave 3 still waits on a side note proposed by session 07, 09: "
                                                 "take it, or skip it. Nothing was typed.")
        # One note taken answers my side note, as one answer does an item: no other waits.
        self.assertEqual(self.press(act="take", by="09"), "")
        head, _ = clarify.parse(self.saved())
        self.assertEqual((head["note"], clarify.pending(head)), ("Wait for 10.", []))
        # Left empty, it waits until each proposed note is skipped.
        self.press(act="note", text="")
        self.assertEqual(self.press(act="skip", by="07"), "")
        head, _ = clarify.parse(self.saved())
        self.assertEqual((head["skipped"], [o["by"] for o in clarify.pending(head)]), ("07", ["09"]))
        self.assertEqual(self.press(act="skip", by="41"),
                         "Wave 3 holds no side note from session 41. Nothing was saved.")
        # A session proposing again is heard again: its skip is lifted.
        self.press(act="propose", n="note", text="feedback\nby: 07\n> Ship item 1 first.")
        head, _ = clarify.parse(self.saved())
        self.assertEqual([o["by"] for o in clarify.pending(head)], ["07", "09"])

    # Guards: a fix replacing an item that holds my answer, so the answer is lost.
    def test_a_fix_replaces_an_unanswered_item_under_its_number(self):
        block = "## Use port 1104\nquestion: Which port?\ndecision: 1104.\n"
        self.assertEqual(self.press(act="fix", n="1", text=block), "")
        _, items = clarify.parse(self.saved())
        self.assertEqual((items[0]["n"], items[0]["title"], items[0]["decision"]), ("1", "Use port 1104", "1104."))
        self.press(act="agree", n="1", on="yes")
        self.assertEqual(self.press(act="fix", n="1", text=block), "Item 1 holds an answer. Nothing was changed.")

    def opine(self, by: str, verdict: str = "agree", words: str = "") -> str:
        text = "\n".join([verdict, f"by: {by}"] + [f"> {w}" for w in words.split("\n") if words])
        return self.press(act="propose", n="1", text=text)

    # Guards: two advisors both reading "My advisor", so I cannot tell my second from my first.
    def test_a_second_advisors_opinion_is_named_so_after_my_advisors(self):
        self.press(act="propose", n="1", text="agree\nby: 14\nas: second advisor")
        self.opine("06")
        self.press(act="propose", n="1", text="agree\nby: 04\nas: advisor")
        got = clarify.drawn("05")
        first, second, plain = (got.index(w) for w in ("My advisor, session 04", "My second advisor, session 14",
                                                       "Session 06 proposes"))
        self.assertLess(first, second)
        self.assertLess(second, plain)
        names = {"04": "04-s8-advisor", "14": "14-s8-second-advisor", "06": "06-s8-opinion-plain"}
        with patch.object(clarify.registry, "entries", return_value={n: {"title": t} for n, t in names.items()}):
            self.assertEqual([clarify.role(n) for n in ("04", "14", "06")], ["advisor", "second advisor", ""])

    # Guards: Send answers giving, as my answer, one side of opinions that disagree.
    def test_send_answers_takes_opinions_only_when_they_agree(self):
        """My side note too: taken only while its proposals agree."""
        self.opine("01")
        self.opine("30")
        _, items = clarify.parse(self.saved())
        self.assertEqual(clarify.suggested(items[0]), ("agree", ""))
        self.assertTrue(clarify.proposes(items[0]))
        self.opine("41", "feedback", "Take 08.")
        _, items = clarify.parse(self.saved())
        self.assertEqual(clarify.suggested(items[0]), ("", ""))
        self.assertFalse(clarify.proposes(items[0]))
        note = lambda by, words: self.press(act="propose", n="note", text=f"feedback\nby: {by}\n> {words}")
        note("07", "Ship item 2 first.")
        note("09", "Ship item 2 first.")
        head, _ = clarify.parse(self.saved())
        self.assertEqual(clarify.agreed_note(head), "Ship item 2 first.")
        note("09", "Wait for 10.")
        head, _ = clarify.parse(self.saved())
        self.assertEqual(clarify.agreed_note(head), "")

    # Guards: the incident of 27 November: session 06's pause item named no Phase 1 need, yet reached me.
    def test_a_group_thinkers_ruling_item_needs_its_phase1(self):
        item = {"question": "Does a pause hold a message already sent?", "title": "No. A pause holds no message."}
        self.assertEqual(clarify.unfit(dict(item), item["title"]), "")
        self.assertIn("carries no phase1", clarify.unfit(dict(item), item["title"], True))
        self.assertEqual(clarify.unfit({**item, "phase1": "Member 1 sees the booking refused."}, item["title"], True), "")
        # An explaining item rules nothing, and needs none.
        self.assertEqual(clarify.unfit({**item, "kind": "explaining"}, item["title"], True), "")

    # Guards: an item's Phase 1 line never shown to me.
    def test_an_items_phase1_draws_under_its_title(self):
        with open(self.path, "w") as f:
            f.write(WAVE.replace("question: Which port?\n",
                                 "question: Which port?\nphase1: Member 1 sees the console on 1104.\n"))
        got = clarify.drawn("05")
        self.assertIn("Phase 1: Member 1 sees the console on 1104.", got)
        self.assertLess(got.index('<h1 class="ans">'), got.index("Phase 1: Member 1 sees"))

    # Guards: the incident of 4 December: Export saved through the page, and the tab changed instead.
    def test_export_is_a_link_to_the_file_1100_answers(self):
        """Beside the wave's number, as the Explanation tab's downloads are:
        a link, its file named for the session's number, its name, then the
        wave. A session with no name keeps its number alone."""
        with patch.object(clarify, "named", return_value="05-walk-proof-keys"):
            got = clarify.drawn("05")
        mid = got[got.index('<span class="mid">'):got.index('<span class="acts">')]
        self.assertIn("Wave 3", mid)
        self.assertIn('<a class="btn wx" id="export" href="/p/clarify/05/wave-3.html"'
                      ' download="05-walk-proof-keys-wave-3.html"', mid)
        self.assertIn(clarify.page.SAVE, got)
        with patch.object(clarify, "named", return_value=""):
            self.assertEqual(clarify.saved("05", 3), "05-wave-3.html")

    # Guards: an exported wave that names no session, no wave, or runs its items together.
    def test_a_wave_exports_as_a_document_one_section_an_item(self):
        """My answers stay out. A picture's title sits right under it, where
        the explanation page reads it."""
        with open(self.path, "w") as f:
            f.write("# Wave 3\nsent:\nnext: Wave 4 asks about ports.\n\n"
                    "## 1 · Use port 1104\nquestion: Which port?\nphase1: The console answers on 1104.\n"
                    "decision: 1104 is free.\n  It sits in band 11.\nshow: ```mermaid\n  flowchart LR\n  A --> B\n  ```\n\n"
                    "  Figure: The port's path.\nwhy: Want: one port each.\n  Fast: no clash.\n"
                    "sources: lib/ports.py\n  lib/serve.py\nagree: yes\nfeedback: Keep it.\n\n"
                    "## 2 · The band stays\nkind: explaining\nquestion: Where does the band sit?\n")
        with patch.object(clarify, "named", return_value="05-ports"):
            doc = clarify.explained("05", 3, *clarify.parse(self.saved()))
        self.assertTrue(doc.startswith("# Session 05 · Wave 3 · 2 items\n\nSession 05, named 05-ports, asks wave 3: items 1 to 2.\n"))
        self.assertIn("## Item 1: Use port 1104\n\n- **Question** — Which port?\n- **Phase 1** — The console answers on 1104.\n", doc)
        self.assertIn("1104 is free.\n\nIt sits in band 11.\n", doc)
        self.assertIn("```\nFigure: The port's path.\n", doc)
        self.assertIn("### Why\n\nWant: one port each.\n\n- Fast: no clash.\n", doc)
        self.assertIn("- **Sources** — lib/ports.py · lib/serve.py\n", doc)
        self.assertIn("## Item 2: The band stays\n\n- **Question** — Where does the band sit?\n- **Kind** — Explaining", doc)
        self.assertTrue(doc.endswith("## What comes next\n\nWave 4 asks about ports.\n"))
        self.assertNotIn("Keep it.", doc)

    # Guards: a save cut short leaving half a wave, my answers lost.
    def test_a_save_swaps_the_wave_whole_and_keeps_its_birth(self):
        was = os.stat(self.path)
        self.assertEqual(self.press(act="feedback", n="1", text="Use 1104."), "")
        now = os.stat(self.path)
        self.assertNotEqual(now.st_ino, was.st_ino)
        self.assertEqual(now.st_birthtime, was.st_birthtime)


if __name__ == "__main__":
    unittest.main()
