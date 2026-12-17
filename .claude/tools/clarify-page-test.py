#!/usr/bin/env python3
"""Reason: a ruled flow. Check the clarify page's presses: my answers and side note are saved and sent once."""

import datetime
import glob
import importlib.util
import io
import json
import os
import shutil
import subprocess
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
# An item's chart, as every item carries one.
CHART = "```mermaid\nflowchart TB\n  A[Ask]:::you --> B[Answer]:::session\n```\nFigure: An ask, then its answer."
COMPARED = "\n| Point | Today | Proposed |\n|---|---|---|\n| A pause | Holds messages | Holds nothing |\nFigure: A pause, before and after."


def shown(path: str, first: int, count: int, total: int) -> str:
    """A transcript's two records of one Read: its call, then the lines its result showed."""
    call = {"message": {"content": [{"type": "tool_use", "id": f"{path}:{first}", "name": "Read",
                                     "input": {"file_path": path}}]}}
    result = {"message": {"content": [{"type": "tool_result", "tool_use_id": f"{path}:{first}"}]},
              "toolUseResult": {"type": "text", "file": {"filePath": path, "startLine": first,
                                                         "numLines": count, "totalLines": total}}}
    return json.dumps(call) + "\n" + json.dumps(result) + "\n"


class Dividers(unittest.TestCase):
    # Guards: a table with no divider row drew on my page as broken text.
    def test_a_table_missing_its_divider_gets_one_and_draws(self):
        import pictures
        wave = ("## 1 · Two drives\nshow:\n  | Drive | Its owner | Ends |\n  | A driver's team | The driver | Its push |\n"
                "  | A lead alone | That lead | Its plan |\nagree:\n")
        self.assertEqual(pictures.tables(wave.split("\n")), [])
        got = clarify.divided(wave)
        self.assertIn("  | Drive | Its owner | Ends |\n  |---|---|---|\n  | A driver's team |", got)
        drawn = pictures.tables(got.split("\n"))
        self.assertEqual(len(drawn), 1)
        self.assertEqual(drawn[0][2][0], ["Drive", "Its owner", "Ends"])
        self.assertEqual(len(drawn[0][2]), 3)
        # A table with its divider, a lone pipe line, and a table inside a fence are left alone.
        for kept in ("| A | B |\n|---|---|\n| 1 | 2 |\n", "| one line, no table |\n",
                     "```\n| A | B |\n| 1 | 2 |\n```\n"):
            self.assertEqual(clarify.divided(kept), kept)


class OutsideSeat(unittest.TestCase):
    # Guards: an outside AI in one seat could mark my own agree on another seat's wave.
    def test_an_outside_ai_writes_its_own_wave_alone(self):
        def ran(seat: str, *argv: str) -> bool:
            """Whether the tool reached the verb's own work."""
            with patch.dict(os.environ, {"LAYER_SESSION": seat}), patch.object(sys, "argv", ["clarify-page.py", *argv]), \
                    patch("sys.stderr", new_callable=io.StringIO) as said:
                did = {name: patch.object(clarify, name).start() for name in ("write", "answers", "close", "propose", "rule", "send", "fix", "ride")}
                try:
                    clarify.main()
                except SystemExit:
                    self.assertIn("in chat", said.getvalue())
                finally:
                    patch.stopall()
            return any(d.called for d in did.values())
        verbs = (("wave",), ("close",), ("send",), ("row",), ("fix", "--item", "1"), ("rule", "--item", "1", "--agree"),
                 ("propose", "--item", "1", "--agree", "--by", "Gemini"))
        for verb, *rest in verbs:
            self.assertFalse(ran("36", verb, "35", *rest), verb)
            self.assertTrue(ran("36", verb, "36", *rest), verb)
            self.assertTrue(ran("", verb, "35", *rest), verb)
        self.assertTrue(ran("36", "answers", "35"))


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

    # Guards: a session asked a driver for two missions, one after the other.
    def test_a_drivers_row_is_refused_for_a_plan_running_one_session_at_a_time(self):
        row = '{"name": "driver", "message": "/team-drive take 05"}'
        turn = {"stages": [{"missions": [{"id": "AA"}]}, {"missions": [{"id": "BA"}]}]}
        with patch.object(clarify.plans, "plan", return_value=turn):
            self.assertIn("no driver", self.press(act="row", text=row))
        self.assertNotIn("team-drive", self.saved())
        both = {"stages": [{"missions": [{"id": "AA"}, {"id": "AB"}]}]}
        with patch.object(clarify.plans, "plan", return_value=both):
            self.assertEqual(self.press(act="row", text=row), "")
        self.assertIn("team-drive", self.saved())

    # Guards: my answers marked sent though their line never reached the session; a second Send typing the line
    # into the session's pane again; a late press changing a wave already sent, or typing for it again.
    def test_a_wave_is_sent_once_and_only_once_its_line_is_typed(self):
        self.press(act="agree", n="1", on="yes")
        with patch.object(clarify.page, "typable", return_value=("", None, "pane-05")), \
                patch.object(clarify.page, "gone", return_value="Session 05's pane is gone."), \
                patch.object(clarify.panes, "say", return_value=False):
            self.assertEqual(self.press(act="send").run(), "Session 05's pane is gone.")
        self.assertEqual(clarify.parse(self.saved())[0]["sent"], "")
        # A second Send, pressed while the first still types, as a double
        # click lands, types nothing and sends nothing: the wave goes once.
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
        # No wave waiting: a late press is refused.
        with open(self.path, "w") as f:
            f.write(WAVE.replace("sent:", "sent: yes"))
        self.assertEqual(self.press(act="agree", n="1", on="yes"),
                         "Session 05 has no wave waiting on you. Nothing was saved.")
        self.assertEqual(self.press(act="send"), "Session 05 has no wave waiting on you. Nothing was typed.")

    # Guards: a fix replacing an item that holds my answer, so the answer is lost; a save cut short leaving half
    # a wave; my feedback opening on "Agreed" read as a bare agree, its words lost.
    def test_my_answers_are_never_lost_replaced_or_half_saved(self):
        block = "## Use port 1104\nquestion: Which port?\ndecision: 1104.\n"
        self.assertEqual(self.press(act="fix", n="1", text=block), "")
        _, items = clarify.parse(self.saved())
        self.assertEqual((items[0]["n"], items[0]["title"], items[0]["decision"]), ("1", "Use port 1104", "1104."))
        self.press(act="agree", n="1", on="yes")
        self.assertEqual(self.press(act="fix", n="1", text=block), "Item 1 holds an answer. Nothing was changed.")
        # A save swaps the wave whole, and keeps its birth.
        was = os.stat(self.path)
        self.assertEqual(self.press(act="feedback", n="1", text="Use 1104."), "")
        now = os.stat(self.path)
        self.assertNotEqual(now.st_ino, was.st_ino)
        self.assertEqual(now.st_birthtime, was.st_birthtime)
        # An agree and a feedback never stand together: each clears the other. Words opening with agreed are
        # feedback, whole.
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

    # Guards: my side note hidden, no scroll reaching it; my side note lost, never
    # reaching the session; Send going while a session's proposed side note is unseen, which then reaches nobody.
    def test_my_side_note_shows_saves_rides_after_the_line_and_waits_on_proposals(self):
        got = clarify.drawn("05")
        self.assertIn('<section class="item note" id="t-note"', got)
        self.assertNotIn("shut", got[got.index('id="items"'):])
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
        # Send waits on a side note neither taken nor skipped.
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

    # Guards: a message overturning a wave's items folded as one side-note row.
    def test_a_whole_proposal_answers_the_wave_whole_and_send_goes_with_an_item_unanswered(self):
        self.press(act="propose", n="note", text="feedback\nby: 07\nwhole: yes\n> The ports moved to 1104.")
        head, _ = clarify.parse(self.saved())
        self.assertTrue(clarify.opinions(head)[0]["whole"])
        self.assertEqual(self.press(act="send"), "Wave 3 still waits on item 1. Nothing was typed.")
        self.assertEqual(self.press(act="take", by="07"), "")
        head, items = clarify.parse(self.saved())
        self.assertEqual((head["whole"], head.get("note", "")), ("The ports moved to 1104.", ""))
        self.assertTrue(items and not clarify.answered(items[0]))
        self.assertIn("Answers your whole wave", clarify.drawn("05"))
        self.assertTrue(clarify.typed(head).startswith(
            "/clarify-items I answer your whole wave. This is where we stand: The ports moved to 1104."))
        typed = []
        with patch.object(clarify.page, "typable", return_value=("", None, "pane-05")), \
                patch.object(clarify.panes, "say", side_effect=lambda pane, line, **kw: typed.append(line) or True):
            self.press(act="send").run()
        self.assertEqual(typed, ["/clarify-items I answer your whole wave. This is where we stand: "
                                 "The ports moved to 1104."])

    def noted(self, head: dict) -> str:
        out = io.StringIO()
        with patch.object(sys, "stdout", out):
            clarify.noted(head)
        return out.getvalue()

    def opine(self, by: str, verdict: str = "agree", words: str = "") -> str:
        text = "\n".join([verdict, f"by: {by}"] + [f"> {w}" for w in words.split("\n") if words])
        return self.press(act="propose", n="1", text=text)

    # Guards: a new session on a stopped session's number replacing that session's opinion as its own.
    def test_a_new_session_on_a_number_never_replaces_the_old_ones_opinion(self):
        held = {"07": {"number": "07", "session_id": "sid-07"}}
        with patch.object(clarify.registry, "entries", side_effect=lambda: held):
            self.press(act="propose", n="1", text="agree\nby: 07\nsession: sid-07")
            self.press(act="propose", n="1", text="feedback\nby: 07\nsession: sid-07\n> Again.")
            _, items = clarify.parse(self.saved())
            self.assertEqual([o["v"] for o in clarify.opinions(items[0])], ["feedback"])
            held["07"] = {"number": "07", "session_id": "sid-new-07"}
            self.press(act="propose", n="1", text="agree\nby: 07\nsession: sid-new-07")
            _, items = clarify.parse(self.saved())
            self.assertEqual([(o["v"], o["session"]) for o in clarify.opinions(items[0])],
                             [("feedback", "sid-07"), ("agree", "sid-new-07")])

    # Guards: a driver could rule, for me, an item that opposes my ruling.
    def test_a_driver_never_rules_an_item_that_opposes_my_ruling(self):
        self.press(act="propose", n="1", text="feedback\nby: 07\nclash: ruled.md:2 · Each name asks first.\n> Take 08.")
        with patch.object(clarify, "through", return_value="") as posted, \
                patch.object(clarify.registry, "number_of", return_value="10"), \
                patch("sys.stderr", new_callable=io.StringIO) as said, self.assertRaises(SystemExit):
            clarify.rule("05", "1", "agree")
        self.assertIn("goes to me", said.getvalue())
        posted.assert_not_called()
        with patch.object(clarify, "through", return_value="") as posted, \
                patch.object(clarify.registry, "number_of", return_value="05"):
            clarify.rule("05", "1", "agree")
        posted.assert_called()

    # Guards: two advisors both reading "My advisor", so I cannot tell my second from my first; Send answers
    # giving, as my answer, one side of opinions that disagree.
    def test_opinions_name_each_advisor_and_answer_only_when_they_agree(self):
        names = {"04": "04-s8-advisor", "14": "14-s8-second-advisor", "06": "06-s8-opinion-plain"}
        seated = patch.object(clarify.registry, "entries", return_value={n: {"title": t} for n, t in names.items()})
        seated.start()
        self.addCleanup(seated.stop)
        self.press(act="propose", n="1", text="agree\nby: 14\nas: second advisor")
        self.opine("06")
        self.press(act="propose", n="1", text="agree\nby: 04\nas: advisor")
        got = clarify.drawn("05")
        first, second, plain = (got.index(w) for w in ("My advisor, session 04", "My second advisor, session 14",
                                                       "Session 06 proposes"))
        self.assertLess(first, second)
        self.assertLess(second, plain)
        # An outside AI signs by its name, never as a session, and says what it cannot prove.
        self.assertTrue(clarify.signs("Codex") and not clarify.signs("codex 5") and not clarify.signs("5"))
        self.assertNotIn(clarify.UNPROVEN, got)
        self.press(act="propose", n="1", text="agree\nby: Codex")
        got = clarify.drawn("05")
        self.assertIn("Codex proposes", got)
        self.assertNotIn("Session Codex", got)
        self.assertIn(clarify.UNPROVEN, got)
        self.assertEqual([clarify.role(n) for n in ("04", "14", "06")], ["advisor", "second advisor", ""])
        # Send answers takes opinions only when they agree; my side note too, only while its proposals agree.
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

    # Guards: an item's Phase 1 line never shown to me.
    def test_a_ruling_items_phase1_is_held_to_the_turns_limit_and_shows(self):
        item = {"question": "Does a pause hold a message already sent?", "title": "No. A pause holds no message.",
                "show": CHART + COMPARED}
        ruled = {**item, "why": "Fewer mistakes: sent messages always arrive.", "wrong": "A pause must recall a message."}
        self.assertEqual(clarify.unfit(dict(ruled), item["title"]), "")
        # Guards: items I could barely follow, with no chart. Every item carries one.
        self.assertIn("has no chart", clarify.unfit({k: v for k, v in ruled.items() if k != "show"}, item["title"]))
        # Guards: 131 of 177 items told what changes in folded lines, with no table to compare it.
        for lone in (CHART, CHART + "\n| Point | Proposed |\n|---|---|\n| A pause | Holds nothing |",
                     CHART + "\n| Case | Holds | Count |\n|---|---|---|\n| A pause | Nothing | 0 |"):
            self.assertIn("compares nothing", clarify.unfit({**ruled, "show": lone}, item["title"]))
        # Guards: an item's sentence passed at twelve words, the turn's limit being nine.
        # Held only past eleven, as the turn is.
        twelve = "Team member number 1 sees the latest draft refused again early today."
        self.assertIn("has a sentence of 12 words in its phase1", clarify.unfit({**ruled, "phase1": twelve}, item["title"]))
        self.assertEqual(clarify.unfit({**ruled, "phase1": twelve.replace(" today", "")}, item["title"]), "")
        # An explaining item rules nothing, and needs none.
        self.assertEqual(clarify.unfit({**item, "kind": "explaining"}, item["title"]), "")
        # Guards: an item whose proposition I could not see clearly.
        self.assertEqual(clarify.unfit(dict(item), item["title"]),
                         "'No. A pause holds no message.' is a ruling item with no why and no wrong. A recommendation "
                         "with no case is an opinion: write why and wrong, why it holds and the one fact that flips it.")
        self.assertIn("with no wrong.", clarify.unfit({**ruled, "wrong": " "}, item["title"]))
        # An item's Phase 1 draws under its title.
        with open(self.path, "w") as f:
            f.write(WAVE.replace("question: Which port?\n",
                                 "question: Which port?\nphase1: Member 1 sees the console on 1104.\n"))
        got = clarify.drawn("05")
        self.assertIn("Phase 1: Member 1 sees the console on 1104.", got)
        self.assertLess(got.index('<h1 class="ans">'), got.index("Phase 1: Member 1 sees"))

    # Guards: Export saved through the page, and the tab changed instead; an exported
    # wave that names no session, no wave, or runs its items together.
    def test_a_wave_exports_through_a_link_as_a_document_one_section_an_item(self):
        """The export link beside the wave's number names its file for the session's number, name and wave."""
        # A session with no name keeps its number alone. My answers stay out of
        # the document. A picture's title sits right under it, where the explanation page reads it.
        with patch.object(clarify, "named", return_value="05-walk-proof-keys"):
            got = clarify.drawn("05")
        mid = got[got.index('<span class="mid">'):got.index('<span class="acts">')]
        self.assertIn("Wave 3", mid)
        self.assertIn('<a class="btn wx" id="export" href="/p/clarify/05/wave-3.html"'
                      ' download="05-walk-proof-keys-wave-3.html"', mid)
        self.assertIn(clarify.page.SAVE, got)
        with patch.object(clarify, "named", return_value=""):
            self.assertEqual(clarify.saved("05", 3), "05-wave-3.html")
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

    # Guards: an advisor agreed compliance items without opening their sources;
    # a cited file under "AML program" split at its space;
    # and an advisor read 30 of a cited file's 48,130 lines, and its verdict passed.
    def test_a_verdict_waits_until_each_cited_file_is_read_whole(self):
        work = os.path.dirname(self.path)
        a, b, log = (os.path.join(work, n) for n in ("a.md", "b.md", "09.jsonl"))
        refused = lambda *left: ("Item 1 cites files session 09 never read whole, nor at the lines it cites:\n"
                                 + "".join(f"  {line}\n" for line in left)
                                 + "Read each whole with Read, or at its cited lines, then propose again. Nothing was placed.\n")
        with open(log, "w") as f:
            f.write(shown(a, 1, 30, 200))
        with open(b, "w") as f:
            f.write("line\n" * 90)
        with open(self.path, "w") as f:
            f.write(WAVE + f"sources: {a}:12\n  {b}, read today\n  docs.github.com/en/billing\n  {work}/\n"
                    + "  The almanac's Open points page, Flow 100.\n")
        propose = lambda: self.propose(log)
        self.assertEqual(propose(), refused(f"{b} · never opened"))
        self.assertNotIn("proposed:", self.saved())
        # A file opened for its first lines is not read: each line of it is.
        with open(log, "a") as f:
            f.write(shown(b, 1, 30, 90))
        self.assertEqual(propose(), refused(f"{b} · read 30 of 90 lines"))
        with open(log, "a") as f:
            f.write(shown(b, 31, 60, 90))
        self.assertEqual(propose(), "Item 1: agree proposed.\n")
        self.assertIn("proposed: agree\n  by: 09", self.saved())
        # A source citing a line is read at that line.
        with open(self.path, "w") as f:
            f.write(WAVE + f"sources: {a}:150-160\n")
        self.assertEqual(propose(), refused(f"{a} · never read at 150 to 160"))
        # A cited path with a space is read whole.
        os.makedirs(os.path.join(work, "AML program"))
        a = os.path.join(work, "AML program", "Rulings.md")
        open(a, "w").close()
        with open(log, "w") as f:
            f.write(shown(a, 1, 20, 20))
        with open(self.path, "w") as f:
            f.write(WAVE + f"sources: {a}\n  {a}:12, its last ruling\n")
        self.assertEqual(propose(), "Item 1: agree proposed.\n")
        self.assertIn("proposed: agree\n  by: 09", self.saved())
        # A long file names the line it rests on, or its item is refused before any wave holds it.
        with open(a, "w") as f:
            f.write("line\n" * (clarify.LONG + 1))
        item = {"n": "1", "title": "Port", "question": "Which port?", "kind": "explaining", "show": CHART}
        self.assertEqual(clarify.unfit({**item, "sources": a}, "Port"),
                         f"'Port' cites {a}, {clarify.LONG + 1} lines long, and no line of it. "
                         f"Name the line it rests on: {a}:120, or {a}:120-140.")
        self.assertEqual(clarify.unfit({**item, "sources": f"{a}:1900"}, "Port"), "")

    # Guards: a verdict refused forever, its cited wave moved away when its session stopped.
    def test_key_sources_gate_a_verdict_and_a_gone_one_never_blocks(self):
        work = os.path.dirname(self.path)
        a, b, moved, log = (os.path.join(work, n) for n in ("a.md", "b.md", "kept.md", "09.jsonl"))
        for f in (a, b, moved):
            with open(f, "w") as out:
                out.write("line\n" * 5)
        gone = os.path.join(work, "sessions-03-wave-9.md")
        with open(log, "w") as f:
            f.write(shown(a, 1, 5, 5))
        # Key sources alone gate it: b, never opened, is optional.
        with open(self.path, "w") as f:
            f.write(WAVE + f"sources: key: {a}\n  {b}\n")
        self.assertEqual(self.propose(log), "Item 1: agree proposed.\n")
        # A source a stop moved is read where it was kept.
        with open(self.path, "w") as f:
            f.write(WAVE + f"sources: {a}\n  {gone}\n")
        with patch.object(clarify, "kept", return_value=moved):
            self.assertIn(f"{os.path.relpath(moved, clarify.transcripts.ROOT)} · never opened", self.propose(log))
        # Gone everywhere, it never blocks: the verdict lands, marked.
        with patch.object(clarify, "kept", return_value=""):
            self.assertEqual(self.propose(log), f"Item 1: agree proposed.\nIts source is gone, marked on my page: {gone}.\n")
        self.assertIn(f"  gone: {gone}\n", self.saved())
        self.assertIn(f'<p class="pw gone">Its source is gone: {gone}</p>', clarify.drawn("05"))
        # A key source must exist when the wave is written; three at most.
        item = {"n": "1", "title": "Port", "question": "Which port?", "kind": "explaining", "show": CHART}
        self.assertIn("marks a key source no file holds", clarify.unfit({**item, "sources": f"key: {gone}"}, "Port"))
        self.assertIn("marks 4 sources key", clarify.unfit({**item, "sources": "\n".join([f"key: {a}"] * 4)}, "Port"))

    # Guards: a verdict citing lines 54 to 71 of a 68-line file was refused though the file was read whole.
    def past_its_end(self, read: list) -> tuple:
        """What propose prints on lines 54 to 71 of a 68-line file, once READ's lines were read; and its refusal."""
        work = os.path.dirname(self.path)
        a, log = os.path.join(work, "a.md"), os.path.join(work, "09.jsonl")
        with open(a, "w") as f:
            f.write("line\n" * 68)
        with open(log, "w") as f:
            f.write("".join(shown(a, first, count, total) for first, count, total in read))
        with open(self.path, "w") as f:
            f.write(WAVE + f"sources: {a}:54-71\n")
        return self.propose(log), f"  {a} · never read at 54 to 71\n"

    def test_a_source_past_its_files_end_passes_once_the_end_is_read(self):
        for read in ([(1, 68, 68)], [(42, 27, 68)]):
            with self.subTest(read=read):
                self.assertEqual(self.past_its_end(read)[0], "Item 1: agree proposed.\n")

    def test_a_source_past_its_files_end_is_refused_until_the_end_is_read(self):
        # The last case read the file whole at 60 lines, before it grew to 68.
        for read in ([(1, 60, 68)], [(1, 53, 68)], [(1, 60, 60)]):
            with self.subTest(read=read):
                said, refusal = self.past_its_end(read)
                self.assertIn(refusal, said)
                self.assertNotIn("proposed:", self.saved())

    def propose(self, log: str, verdict: str = "agree", words: str = "", loaded: bool = True) -> str:
        """What propose prints for a session whose transcript is LOG, on item 1."""
        out = io.StringIO()
        with patch.object(clarify.transcripts, "find", return_value=(log, "09-x")), \
                patch.object(clarify.ports, "answering", return_value=False), \
                patch.object(clarify.checks, "folder", return_value=os.path.dirname(log)), \
                patch.object(clarify.checks, "loaded", return_value=loaded), \
                patch("sys.stdin", io.StringIO(words)), patch("sys.stdout", out), patch("sys.stderr", out):
            try:
                clarify.propose("05", "1", verdict, "09", "")
            except SystemExit:
                pass
        return out.getvalue()

    # Guards: an advisor's feedback, in one or two loose lines, left its thinker guessing
    # the fix twice in one wave.
    def test_a_feedback_on_an_item_names_wrong_fix_and_source_in_order(self):
        refused = lambda missing: (f"A feedback on an item opens three bold labels, in order, each at a line's start: "
                                   f"**Wrong**:, **Fix**:, **Source**:, then **Peers**: when peers apply. "
                                   f"Missing or out of order: {missing}. Nothing was placed.\n")
        self.assertEqual(self.propose("", "feedback", "The project stays first."),
                         refused("**Wrong**:, **Fix**:, **Source**:"))
        self.assertEqual(self.propose("", "feedback", '**Fix**: "B."\n**Wrong**: "A."\n**Source**: a.md:1'),
                         refused("**Fix**:"))
        # A move to chat is my own fixed words, never a fix.
        with patch.object(clarify, "newest", return_value=(0, "", {}, [])):
            self.assertEqual(self.propose("", "feedback", clarify.MOVED), "Session 05 has no wave waiting on me.\n")

    # Guards: an advisor placed, as my feedback, the reverse of what I had just said
    # I wanted, within seconds; I caught it only by reading its chat.
    def test_a_feedback_lands_only_once_a_fresh_check_passed_it(self):
        work = os.path.dirname(self.path)
        log, ruled = os.path.join(work, "09.jsonl"), os.path.join(work, "add-a-member.md")
        with open(ruled, "w") as f:
            f.write("# Add a member\nEach name asks its own steps, before any project.\n")
        stamp = lambda: datetime.datetime.now(datetime.timezone.utc).isoformat()
        typed = lambda words: json.dumps({"type": "user", "timestamp": stamp(), "message": {"content": words}}) + "\n"
        with open(log, "w") as f:
            f.write(typed("I want each member checked, and only after that the project."))
        words = ('**Wrong**: "The project comes first."\n**Fix**: "The project stays before both checks."\n'
                 "**Source**: add-a-member.md:2")
        brief, result = (os.path.join(work, f"05-wave-3-item-1.{end}.md") for end in ("brief", "result"))
        launch = f"Check these briefs: {os.path.relpath(brief, clarify.transcripts.ROOT)}"
        waits = ("Item 1 waits on its check: a verdict lands under my name only once a fresh helper passed it.\n"
                 "Propose every verdict of this answer first. Then launch one agent, of type verdict-checker, "
                 f"with the last line this printed: \"{launch}\"\n"
                 "Then propose each again, word for word. Nothing was placed.\n")
        propose = lambda: self.propose(log, "feedback", words)
        self.assertEqual(propose(), waits)
        self.assertNotIn("proposed:", self.saved())
        # Its brief is the tool's: the item, my words since the wave, and the verdict.
        with open(brief) as f:
            held = f.read()
        for line in (f"result: {os.path.relpath(result, clarify.transcripts.ROOT)}\n", "question: Which port?",
                     "· I want each member checked, and only after that the project.",
                     "feedback\n> **Wrong**:", "> **Source**: add-a-member.md:2", "## Where my rulings sit"):
            self.assertIn(line, held)
        digest = held.split("\n")[0].removeprefix("digest: ")
        # A result the session wrote itself counts for nothing: no helper was launched.
        looked = f"- Searched: the project may not come first · {ruled}\n"
        found = f'- {ruled}:2 · "Each name asks its own steps, before any project." · against the limit\n{looked}'
        with open(result, "w") as f:
            f.write(f"FLAGGED {digest}\n{found}")
        self.assertEqual(propose(), waits)
        with open(log, "a") as f:
            f.write(json.dumps({"timestamp": stamp(), "message": {"content": [{
                "type": "tool_use", "name": "Agent",
                "input": {"subagent_type": "verdict-checker", "prompt": launch}}]}}) + "\n")
        # Flagged, it still lands, the line it opposes in red above it: I rule it.
        self.assertEqual(propose(), "Item 1: feedback proposed.\nFlagged: it opposes a ruling of mine, shown in "
                         "red above it on my page. Say in your turn that it landed flagged. A driver never rules "
                         "this item for me.\n")
        self.assertIn(f"  clash: {ruled}:2 · Each name asks its own steps, before any project.\n", self.saved())
        self.assertIn('<p class="pw clash">Opposes your ruling: ', clarify.drawn("05"))
        # Passed, it lands, with each ruled line its file really holds; a quote no file holds never shows.
        with open(result, "w") as f:
            f.write(f'PASSED {digest}\n{found}- {ruled}:1 · "A client is never checked." · for it\n')
        self.assertEqual(propose(), "Item 1: feedback proposed.\n")
        self.assertIn(f"  rests: {ruled}:2 · Each name asks its own steps, before any project.\n", self.saved())
        self.assertNotIn("A client is never checked.", self.saved())
        self.assertIn("Rests on ", clarify.drawn("05"))
        # A reversal quotes my words alone, never what the helper searched.
        with open(result, "w") as f:
            f.write(f'FLAGGED {digest}\n- I typed, at 15:49 · "only after that the project" · the verdict reverses it\n{looked}')
        self.assertIn("Flagged: it opposes", propose())
        self.assertNotIn("Searched", self.saved())
        # Guards: six verdicts passed in 13 seconds, on one line each, naming nothing searched.
        with open(result, "w") as f:
            f.write(f"PASSED {digest}\n- No ruled line bears on it.\n")
        self.assertEqual(propose(), waits)
        # A pass that found no ruled line says so under its verdict, once it names what it searched.
        with open(result, "a") as f:
            f.write(looked)
        self.assertEqual(propose(), "Item 1: feedback proposed.\n")
        self.assertIn("  rests: Its check found no ruled line.\n", self.saved())
        self.assertIn('<p class="pw">Its check found no ruled line.</p>', clarify.drawn("05"))
        # A line I type after it changes what was checked: my answer joins the next check.
        with open(log, "a") as f:
            f.write(typed("No. Checks come before the project."))
        self.assertEqual(propose(), waits)
        # A session started before the helper landed cannot launch it: the old way stands for it.
        self.assertEqual(self.propose(log, "feedback", words, loaded=False), "Item 1: feedback proposed.\n")


# The page's own script, run by Node on a stand-in page: item 1 explaining,
# item 2 agreed in an earlier wave, item 3 open, 400px down. press() clicks
# a side, drawn() is 1100 drawing the wave anew, and each line printed is
# what the page then shows. The last line is main's scroll after each press.
PAGE = r"""
const vm = require('vm'), fs = require('fs');
const on = {}, posts = [], log = [], scrolls = [];
let drawn = () => {}, active = null;
class El {
  constructor(o) { Object.assign(this, {dataset: {}, style: {props: {}, setProperty(k, v) { this.props[k] = v; }},
    classList: {toggle() {}}, value: '', textContent: '', className: '', placeholder: '', hidden: false,
    top: 0, clientTop: 0}, o); }
  setAttribute() {} addEventListener() {} getBoundingClientRect() { return {top: this.top}; } focus() { active = this; } blur() { if (active === this) active = null; }
  closest(sel) { return (this.near || {})[sel] || null; }
  querySelector(sel) { return (this.inner || {})[sel] || null; }
  querySelectorAll(sel) { return (this.all || {})[sel] || []; }
  dispatchEvent(e) { (on[e.type] || []).forEach(f => f({target: this})); }
}
const els = {wave: new El(), send: new El(), main: new El({clientWidth: 600})};
const choose = {'#items .item > .cp': null};
for (const n of ['1', '2', '3']) {
  const fbx = new El(), chip = new El(), box = new El({dataset: {n}, parentNode: fbx});
  box.near = {'.fbx textarea': box, '.fbx': fbx};
  const sides = ['agree', 'feedback'].map(k => new El({dataset: {choose: k, n}}));
  sides.forEach(b => b.near = {'[data-go], #index .tab[data-k], [data-take], [data-skip], [data-choose], #send': b});
  els['r-' + n] = new El();
  els['fb-' + n] = box;
  els['t-' + n] = new El({inner: {'.chip': chip, '.choice .fbx': fbx}, all: {'[data-choose]': sides}, sides, fbx,
    top: n === '3' ? 400 : 0});
}
const document = {getElementById: id => els[id] || null, querySelector: s => s === 'main' ? els.main : null,
  querySelectorAll: s => s === '.fbx textarea' ? [els['fb-1'], els['fb-2'], els['fb-3']] : [],
  addEventListener: (t, f) => (on[t] = on[t] || []).push(f), get activeElement() { return active; }};
const ctx = {document, matchMedia: () => ({matches: false}), CSS: {escape: s => s}, getComputedStyle: () => ({}),
  requestAnimationFrame: f => f(), addEventListener() {}, location: {hash: ''}, innerWidth: 600, parent: {},
  Event: class { constructor(type) { this.type = type; } }, ResizeObserver: class { observe() {} },
  setTimeout, clearTimeout, Promise, JSON, Object, String, Number,
  anywhere() {}, heldPictures: {on() {}, draw() {}}, charts: () => Promise.resolve(), fitAll() {}, copied() {}, tab() {},
  live: {ready: f => f(), drawn: f => { drawn = f; }, sent() {}, said() {}, now: () => Promise.resolve(),
    post: form => { posts.push(form); return Promise.resolve({ok: true}); }}};
const draw = items => { els.wave.textContent = JSON.stringify({wave: 3, sent: '', key: '', items}); };
let wave = [{n: '1', agree: '', feedback: '', status: '', kind: 'explaining'},
            {n: '2', agree: 'yes', feedback: '', status: 'agreed', kind: ''},
            {n: '3', agree: '', feedback: '', status: '', kind: ''}];
draw(wave);
vm.runInNewContext(fs.readFileSync(process.argv[1], 'utf8'), ctx);
els.main.scrollTop = 120;
const settle = () => new Promise(r => setTimeout(r, 0));
const shows = n => {
  const s = els['t-' + n], lit = s.sides.find(b => b.className.startsWith('on'));
  return `${n}: ${lit ? lit.dataset.choose : 'none'} lit, ${s.style.props['--c']}, box ${s.fbx.hidden ? 'hidden' : 'open'}, ` +
    `agree reads ${s.sides[0].textContent}, words "${els['fb-' + n].value}"`;
};
const press = async (n, k) => {
  posts.length = 0;
  on.click.forEach(f => f({target: els['t-' + n].sides[k === 'agree' ? 0 : 1]}));
  await settle();
  scrolls.push(els.main.scrollTop);
};
const redraw = async change => { wave = wave.map(it => it.n === '1' ? {...it, ...change} : it); draw(wave); drawn(); await settle(); };
(async () => {
  await press('1', 'agree');
  log.push(shows('1'));
  await redraw({agree: 'yes'});
  await press('1', 'agree');
  log.push(shows('1') + ' · posted ' + JSON.stringify(posts));
  await redraw({agree: ''});
  log.push(shows('1'));
  await press('1', 'feedback');
  els['fb-1'].value = 'Use 1104.';
  els['fb-1'].dispatchEvent({type: 'input'});
  await redraw({feedback: 'Use 1104.'});
  log.push(shows('1'));
  await press('1', 'feedback');
  log.push(shows('1') + ' · posted ' + JSON.stringify(posts));
  await redraw({feedback: ''});
  log.push(shows('1'));
  await press('1', 'feedback');
  log.push(shows('1'));
  await press('2', 'agree');
  log.push(shows('2') + ' · posted ' + JSON.stringify(posts));
  await press('3', 'feedback');
  await press('3', 'agree');
  log.push('scroll after each press: ' + scrolls.join(' '));
  console.log(log.join('\n'));
})();
"""


class PagePresses(unittest.TestCase):
    """What the stand-in page shows after each press, PAGE's lines."""

    def setUp(self):
        node = shutil.which("node") or (sorted(glob.glob(os.path.expanduser("~/.nvm/versions/node/*/bin/node"))) or [""])[-1]
        if not node:
            self.skipTest("this Mac holds no Node")
        script = os.path.join(HERE, "..", "pages", "scripts", "clarify.js")
        ran = subprocess.run([node, "-e", PAGE, script], capture_output=True, text=True, timeout=30)
        self.assertEqual(ran.stderr, "")
        self.lines = ran.stdout.splitlines()

    # Guards: a press on Agree, Understood or Feedback moving my view: moving on, or putting my cursor in its box;
    # a lit Agree or Feedback that cannot be taken back, short of answering the other way.
    def test_a_second_press_clears_each_answer_and_no_press_moves_the_view(self):
        self.assertEqual(self.lines[-1], "scroll after each press: " + " ".join(["120"] * 8))
        self.assertEqual(self.lines[:-1], [
            '1: agree lit, var(--green), box hidden, agree reads ✓ Understood, words ""',
            '1: none lit, var(--grey), box hidden, agree reads Understood, words "" · posted [{"act":"agree","n":"1","on":""}]',
            '1: none lit, var(--grey), box hidden, agree reads Understood, words ""',
            '1: feedback lit, var(--red), box open, agree reads Understood, words "Use 1104."',
            '1: none lit, var(--grey), box hidden, agree reads Understood, words "" · posted [{"act":"feedback","n":"1","text":""}]',
            '1: none lit, var(--grey), box hidden, agree reads Understood, words ""',
            '1: feedback lit, var(--red), box open, agree reads Understood, words "Use 1104."',
            '2: agree lit, var(--green), box hidden, agree reads Agreed before, words "" · posted []',
        ])


# charts.js, run alone: what Mermaid is given for a chart whose box holds code marks.
FED = r"""
const fs = require('fs'), vm = require('vm');
const ctx = vm.createContext({matchMedia: () => ({matches: false}), addEventListener() {}, document: {}});
vm.runInContext(fs.readFileSync(process.argv[1], 'utf8'), ctx);
console.log(vm.runInContext('fed(' + JSON.stringify(process.argv[2]) + ', "LR")', ctx));
"""


class ChartSource(unittest.TestCase):
    # Guards: a chart of ruled boxes losing every colour its legend names, and one whose box names a file in
    # code marks never drawing.
    def test_a_ruled_chart_keeps_its_colours_and_its_code_marks_never_stop_it(self):
        node = shutil.which("node") or (sorted(glob.glob(os.path.expanduser("~/.nvm/versions/node/*/bin/node"))) or [""])[-1]
        if not node:
            self.skipTest("this Mac holds no Node")
        ran = subprocess.run([node, "-e", FED, os.path.join(HERE, "..", "pages", "scripts", "charts.js"),
                              'flowchart TB\n  A["`1 · Both `one` and `two``"]:::done --> B["`2 · One`"]:::you'],
                             capture_output=True, text=True, timeout=30)
        self.assertEqual(ran.stderr, "")
        self.assertIn('A["`**1 · Both one and two**`"]:::done', ran.stdout)
        self.assertIn("classDef done fill:", ran.stdout)


if __name__ == "__main__":
    unittest.main()
