#!/usr/bin/env python3
"""Check what my agenda's own tool must never lose or let through: a flow's file, its agreed rules,
its proofs, verdicts and ended questions, my groups and my standing rules.

Every test runs on a made-up agenda folder of its own, through --dir, and
a made-up sessions folder holding the one wave a rule's source names. No
transcript is read: a turn reads as the test hands it.

  agenda-test.py [-v]
"""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(HERE, "agenda.py")
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "lib"))
import agenda  # noqa: E402

GROUP = "M8 Booking"
EMAIL = "Book a room by email"
PHONE = "Book a room by phone"
BUILD = "What: Build, large: a guest books a meeting room by email."
# Session 98's wave item 13, as a rule's source reads it.
WAVE = """# Wave 1
sent: yes

## 13 · A room may be booked twice.
question: May a room be booked twice?
decision: Yes, rooms may be booked twice over.
  Its key stays at the desk.
agree: yes
feedback:
"""
# A flow's card, its three places under "Every place this flow shows", as every card writes them.
CARD = """### {n} · {name}
- Group: M8 · Booking, on the main line.
- **Every place this flow shows — lock it once a thinker finds each right**
  - Code: `APP/subjects/bookings/bookings-rules.ts:40-52`
  - Docs page: `D/rooms/book-a-room.md:68`
  - Emails we send for it: none
- Needs: 22 Open the hotel"""
# One verdict for each of the card's places, as locked reads them on stdin.
PLACED = ("Place: Code · right\n"
          "Place: Docs page · fixed · its booking line names the ten-seat limit\n"
          "Place: Emails we send for it · none\n")
RULE_1 = "Rule 1\nTest: code/bookings.test.ts, the request is read whole\nPassing: ok 4 - the request is read whole\n"


class Flows(unittest.TestCase):
    """A made-up folder with one group and two flows, email waiting on phone."""

    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="agenda-test-")
        self.addCleanup(shutil.rmtree, self.root)
        self.folder = os.path.join(self.root, "agenda")
        self.sessions = os.path.join(self.root, "sessions")
        os.makedirs(os.path.join(self.sessions, "98", "waves"))
        with open(os.path.join(self.sessions, "98", "waves", "wave-1.md"), "w") as f:
            f.write(WAVE)
        p = patch.object(agenda, "spoken", return_value="")
        p.start()
        self.addCleanup(p.stop)
        agenda.add_group(self.folder, GROUP)
        agenda.add(self.folder, PHONE, [GROUP], note="What: Build, medium: a guest books a room by phone.")
        agenda.add(self.folder, EMAIL, [GROUP], [PHONE], BUILD)
        agenda.set_card(self.folder, PHONE, CARD.format(n=35, name=PHONE))
        agenda.set_card(self.folder, EMAIL, CARD.format(n=36, name=EMAIL))

    def ruled(self) -> None:
        """Email, its one question answered, its rule agreed, reads ruled."""
        self.ask()
        self.answer()
        agenda.agree(self.folder, EMAIL, "1")
        agenda.rule_flow(self.folder, EMAIL)

    def run_tool(self, *args, stdin: str = "") -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, TOOL, "--dir", self.folder, "--sessions", self.sessions, *args],
                              input=stdin, capture_output=True, text=True)

    def item(self, name: str) -> dict:
        items, _ = agenda.read(self.folder)
        return items[agenda.find(items, name)]

    def ask(self, text: str = "Is the ten-seat line read on the request, or on each room?", blocks=True) -> list:
        return agenda.ask(self.folder, EMAIL, PHONE, text, blocks)

    def answer(self, rule: str = "The ten-seat line reads each request whole.", source: str = "98:13", n="1") -> list:
        return agenda.answer(self.folder, EMAIL, n, source, rule, self.sessions)

    def refused(self, call, *args) -> str:
        with self.assertRaises(agenda.Refused) as got:
            call(*args)
        return str(got.exception)


class Refusals(Flows):
    # Guards: a flow reading ruled on a rule I never agreed.
    def test_ruled_refused_while_a_rule_is_proposed(self):
        self.ask()
        self.answer()
        self.assertEqual(self.refused(agenda.rule_flow, self.folder, EMAIL),
                         f"{EMAIL} cannot be ruled: rule 1 still reads proposed.")

    # Guards: a flow reading built with a rule nothing proved.
    def test_locked_refuses_a_rule_with_no_passing_line(self):
        self.ask()
        self.answer()
        agenda.agree(self.folder, EMAIL, "1")
        agenda.rule_flow(self.folder, EMAIL)
        got = self.run_tool("built", EMAIL,
                            stdin="Rule 1\nTest: code/bookings.test.ts, the request is read whole\n" + PLACED)
        self.assertEqual(got.returncode, 1)
        self.assertEqual(got.stderr.strip(), f"Refused. {EMAIL} cannot be built: rule 1 has no passing line.")
        self.assertEqual(self.refused(agenda.build_flow, self.folder, EMAIL, PLACED),
                         f"{EMAIL} cannot be built: rule 1 has no test.")
        self.assertEqual(self.item(EMAIL)["state"], "ruled")

    # Guards: a built flow's recorded place verdicts overwritten.
    def test_places_refuses_a_flow_already_holding_verdicts(self):
        self.ruled()
        agenda.build_flow(self.folder, EMAIL, RULE_1 + PLACED)
        self.assertEqual(self.refused(agenda.add_places, self.folder, EMAIL, PLACED),
                         f"{EMAIL} already holds its places' verdicts: they change only with its next build.")
        # A flow not yet locked takes its verdicts with locked.
        self.assertEqual(self.refused(agenda.add_places, self.folder, PHONE, PLACED),
                         f"{PHONE} reads open: its places' verdicts come with built.")

    # Guards: a flow's file, with its rules, deleted from my agenda.
    def test_down_refuses_a_flow(self):
        got = self.run_tool("down", PHONE)
        self.assertEqual(got.returncode, 1)
        self.assertEqual(got.stderr.strip(), f"Refused. {PHONE} is a flow, and a flow never comes down. "
                                             "Built, it stays, shown as built, so it can reopen.")
        self.assertTrue(os.path.exists(os.path.join(self.folder, "book-a-room-by-phone.md")))


class Shape(Flows):
    # Guards: a part of a flow's file silently dropped when the next write rewrites it.
    def test_a_flow_reads_back_as_written(self):
        self.ask()
        self.answer()
        agenda.stop(self.folder, EMAIL, "Where: here\nReads: a refusal\nLifts: Phase 2")
        agenda.set_card(self.folder, EMAIL, "### 36 · Book a room by email\n## Not a section of ours\n- Needs: 22")
        path = os.path.join(self.folder, "book-a-room-by-email.md")
        with open(path) as f:
            written = f.read()
        self.assertEqual(agenda.text_of(self.item(EMAIL)), written)
        self.assertIn(f"Topics: {GROUP}\n" + (f"Phase: {agenda.FIRST}\n" if agenda.FIRST else "")
                      + "State: open\nQuestions: none\n\n" + BUILD + "\n\n## Question 1 · blocks · answered · ", written)
        self.assertEqual(self.run_tool("check").stdout.strip(), "The agenda checks: nothing is broken.")

    # Guards: a rule I agreed, or a built flow's rule, overwritten.
    def test_reword_refuses_a_ruled_rule_and_a_locked_flow(self):
        self.ask()
        self.answer()
        agenda.agree(self.folder, EMAIL, "1")
        self.assertEqual(self.refused(agenda.reword, self.folder, EMAIL, "1", "98:13", "The line."),
                         f"Rule 1 on {EMAIL} reads ruled: unagree it first, on my word.")
        agenda.rule_flow(self.folder, EMAIL)
        agenda.build_flow(self.folder, EMAIL, "Rule 1\nTest: a.test.ts\nPassing: ok 1\n" + PLACED)
        self.assertEqual(self.refused(agenda.reword, self.folder, EMAIL, "1", "98:13", "The line."),
                         f"{EMAIL} reads built: reopen it first, with its reason.")

    # Guards: a question's recorded answer or ending overwritten by a later one.
    def test_end_refusals(self):
        self.ask()
        self.ask("Does the wait ride on the request?", blocks=False)
        end = lambda n="2", source="98:13", text="Done.": agenda.end(self.folder, EMAIL, n, source, text)  # noqa: E731
        self.assertEqual(self.refused(end, "3"), f"{EMAIL} holds no question 3.")
        self.assertEqual(self.refused(end, "2", ""),
                         "An ending names its source, as --source 01:64: a session's turn, or a wave's item.")
        self.assertEqual(self.refused(end, "2", "98:13", "  \n"), "An ending comes on stdin, and it is empty.")
        self.answer()
        self.assertEqual(self.refused(end, "1"), f"Question 1 on {EMAIL} is already answered.")
        end()
        self.assertEqual(self.refused(end), f"Question 2 on {EMAIL} is already ended.")
        self.assertEqual(self.refused(self.answer, "A rule.", "98:13", "2"), f"Question 2 on {EMAIL} is already ended.")
        self.assertEqual(self.refused(agenda.until, self.folder, EMAIL, "2", "98:13", "A step."),
                         f"Question 2 on {EMAIL} is already ended.")


# A set in my references, as a new folder of my team's documents lands there.
SET = "outside-documents/partner-documents-2026-12-04"
CHANGED = f"Its new folder reads the ten-seat line per room.\n{PHONE} · untouched · it books by phone alone"
PART = "Decide, medium: how long the new folder keeps a booking's guest list."


class Sets(Flows):
    """Email reads built, and my references hold one set."""

    def setUp(self):
        super().setUp()
        references = os.path.join(self.root, "references")
        os.makedirs(os.path.join(references, SET))
        p = patch.object(agenda, "REFERENCES", references)
        p.start()
        self.addCleanup(p.stop)
        self.ruled()
        agenda.build_flow(self.folder, EMAIL, RULE_1 + PLACED)

    # Guards: a built flow a new set changes, left built because no flow caused it.
    def test_reopen_names_a_set_as_its_cause(self):
        self.assertEqual(self.refused(agenda.reopen, self.folder, EMAIL, "outside-documents/none", CHANGED),
                         "No set in my references is named 'outside-documents/none'.")
        self.assertEqual(agenda.reopen(self.folder, EMAIL, SET, CHANGED),
                         [f"{EMAIL} reads open again, reopened by the set {SET}."])
        self.assertEqual(self.item(EMAIL)["state"], "open")
        self.assertEqual(self.item(EMAIL)["flow"]["reopened"], [{"date": agenda.today(), "by": SET, "reason": CHANGED}])

    # Guards: a new set's part for Phase 2 alone refused on a built flow, or reopening it.
    def test_later_takes_a_sets_part_on_a_built_flow(self):
        with patch.object(agenda, "PHASES", ("1", "2")):
            self.assertEqual(self.refused(agenda.later, self.folder, EMAIL, PART, ["Behaviour"]),
                             f"{EMAIL} reads built: reopen it first, with its reason.")
            agenda.later(self.folder, EMAIL, PART, ["Behaviour"], SET)
        part = self.item("How long the new folder keeps a booking's guest list")
        self.assertEqual((self.item(EMAIL)["state"], part["phase"]), ("built", "2"))
        self.assertIn(f"Why: {EMAIL} answered this part as all Phase 2, from {SET}.", part["note"])


CHECKOUT = "M9 Checkout"
SIDE = "S1 Operations"


class Groups(Flows):
    """Three groups: M8 with its two flows, then M9 and S1."""

    def setUp(self):
        super().setUp()
        for g in (CHECKOUT, SIDE):
            agenda.add_group(self.folder, g)

    # Guards: a group an order leaves out, silently dropped from topics.json.
    def test_order_refuses_a_missing_repeated_or_stray_group(self):
        self.assertEqual(self.refused(agenda.order_groups, self.folder, ["S1", "M8"]),
                         "An order names every group once: M9 is not named.")
        self.assertEqual(self.refused(agenda.order_groups, self.folder, ["S1", "M8", "S1"]),
                         "An order names every group once: S1 is named twice.")
        self.assertEqual(self.refused(agenda.order_groups, self.folder, ["S1", "M8", "Q4"]),
                         "An order names every group once: 'Q4' is none of the groups.")
        self.assertEqual([n for n, _ in agenda.groups(self.folder)[0]], [GROUP, CHECKOUT, SIDE])

    # Guards: a mark set before its thinker started, standing until its last flow is ruled.
    def test_now_off_lifts_a_mark_and_refuses_an_unmarked_group(self):
        agenda.mark_now(self.folder, "M8")
        out = self.run_tool("now", "M8", "--off")
        self.assertEqual((out.returncode, out.stdout.strip()), (0, f"{GROUP}'s now mark is lifted."))
        self.assertEqual(agenda.marks(self.folder), [])
        self.assertEqual(self.refused(agenda.lift_now, self.folder, "M8"), f"{GROUP} is not marked now.")

    # Guards: a retitled group losing its flows or its marks, or sharing a code with another.
    def test_retitle_carries_flows_and_marks_and_refuses_a_shared_code(self):
        agenda.mark_now(self.folder, "M8")
        out = self.run_tool("retitle", "M8", "M8 A room is booked")
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertEqual([n for n, _ in agenda.groups(self.folder)[0]], ["M8 A room is booked", CHECKOUT, SIDE])
        self.assertEqual(self.item(EMAIL)["topics"], ["M8 A room is booked"])
        self.assertEqual(self.item(PHONE)["topics"], ["M8 A room is booked"])
        self.assertEqual(agenda.marks(self.folder), [{"group": "M8 A room is booked"}])
        self.assertEqual(agenda.problems(self.folder), [])
        self.assertEqual(self.refused(agenda.retitle_group, self.folder, "M8", "M9 Rooms"),
                         "'M9 Rooms' would share M9 with M9 Checkout.")
        self.assertEqual(self.refused(agenda.retitle_group, self.folder, "Q4", "Q4 Rooms"),
                         f"'Q4' is none of the groups: M8 A room is booked, {CHECKOUT}, {SIDE}.")


STANDING = """# My agenda

## My standing rules

Each rule ends with its source.

1. One flow is ruled at a time. (12, 48; session 10, wave 14)
2. No flow is skipped for being small. (46)
"""


class Standing(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp(prefix="agenda-test-")
        self.addCleanup(shutil.rmtree, self.folder)
        self.path = os.path.join(self.folder, agenda.README)
        with open(self.path, "w") as f:
            f.write(STANDING)

    # Guards: my other standing rules, or the README around them, overwritten when one rule is written.
    def test_standing_replaces_a_rules_text_and_source(self):
        got = subprocess.run([sys.executable, TOOL, "--dir", self.folder, "standing", "2", "--source", "session 06, 4"],
                             input="A small flow is still opened and locked.\n", capture_output=True, text=True)
        self.assertEqual((got.returncode, got.stdout.strip()), (0, "Standing rule 2 is written, from session 06, 4."))
        with open(self.path) as f:
            self.assertEqual(f.read(), STANDING.replace("2. No flow is skipped for being small. (46)",
                                                        "2. A small flow is still opened and locked. (session 06, 4)"))


if __name__ == "__main__":
    unittest.main()
