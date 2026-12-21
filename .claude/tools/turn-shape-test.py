#!/usr/bin/env python3
"""Reason: a ruled flow. Check hooks/turn-shape.py leaves a lesson for a turn past CLAUDE.md's limits, holds a body past 16 sentences and an advisor's command to type that names no session; and that lib/sentences.py's limits are CLAUDE.md's."""

import json
import os
import re
import subprocess
import sys
import tempfile
import unittest

HOOK = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "hooks", "turn-shape.py")
CLAUDE_MD = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(HOOK))), "CLAUDE.md")
# Every run counts its holds in this made-up project, never the real one.
PROJECT = tempfile.mkdtemp()
LIB = os.path.join(os.path.dirname(os.path.dirname(HOOK)), "lib")
os.environ["CLAUDE_PROJECT_DIR"] = PROJECT
sys.path.insert(0, LIB)
import turn_lessons  # noqa: E402
# Runs the hook with a made-up sessions folder in the real one's place.
SEATED = ("import runpy, sys; sys.path.insert(0, sys.argv[2]); import registry, typist; "
          "registry.WORK = sys.argv[3]; typist.path = lambda nn: f'{sys.argv[3]}/../typed/{nn}.jsonl'; runpy.run_path(sys.argv[1], run_name='__main__')")

GOOD = """# Hook built

The hook holds three faults.

It names each sentence it counted.

**Done**
- `.claude/hooks/turn-shape.py`: the hook.

**Your move**
Ruling: keep the hook."""


def run(message: str, active: bool = False, transcript: str = "", session: str = "made-up-id",
        seats: str = "", hook: str = HOOK) -> str:
    event = {"last_assistant_message": message, "stop_hook_active": active, "session_id": session,
             "transcript_path": transcript}
    command = [sys.executable, "-c", SEATED, hook, LIB, seats] if seats else [sys.executable, hook]
    out = subprocess.run(command, input=json.dumps(event), capture_output=True, text=True,
                         env={**os.environ, "CLAUDE_PROJECT_DIR": PROJECT})
    return json.loads(out.stdout)["reason"] if out.stdout.strip() else ""


def learned(message: str, session: str = "made-up-id", **kwargs) -> str:
    """What the hook teaches the session as it holds nothing, or the hold's own words when it holds."""
    turn_lessons.take(session)
    held = run(message, session=session, **kwargs)
    return held or turn_lessons.take(session)


class TurnShape(unittest.TestCase):
    # Guards: a command typed into the advisor's own pane by a hand-off naming no session; a turn
    # titled by its item or verdict, as seven misread ones were; a long sentence
    # handed to another session, which turn-shape skipped before.
    def test_a_turn_names_its_session_its_subject_and_keeps_the_limit(self):
        seats = os.path.join(PROJECT, "seats")
        os.makedirs(os.path.join(seats, "01"))
        with open(os.path.join(seats, "01", "record.json"), "w") as f:
            json.dump({"number": "01", "title": "01-advisor", "session_id": "advisor-id"}, f)
        said = "1. Type `/session-handover` in session 07.\n2. Type `/session-resume 07`.\n\nType `/9-stop`."
        reason = run(GOOD.replace("It names each sentence it counted.", said), session="advisor-id", seats=seats)
        self.assertIn("\"Type `/session-resume 07`.\" types into the advisor's own pane.", reason)
        self.assertEqual(reason.count("types into the advisor's own pane"), 1, reason)
        print("held: an advisor's command naming no session; its own stop passes")

        for title in ("Item 17: agree", "Items 6 to 8", "Item 7 becomes feedback", "Item 2: take"):
            self.assertIn("named an item or a verdict", learned(GOOD.replace("Hook built", title)), title)
        for title in ("Hook built", "Session 20's dot explained", "Four checks, one finding"):
            self.assertEqual(learned(GOOD.replace("Hook built", title)), "", title)
        print("taught: a title naming an item or verdict; a subject passes")

        long = "Please read the whole plan file again and then tell me every place where the stage order is wrong."
        handed = f"Send to session 07.\n\n▼▼▼ START COPY ▼▼▼\n\n{long}\n\n▲▲▲ END COPY ▲▲▲"
        self.assertIn("a sentence of 19 words", learned(GOOD.replace("It names each sentence it counted.", handed)))
        command = f"Paste this line into Terminal.\n\n▼▼▼ START COPY ▼▼▼\n\n{long}\n\n▲▲▲ END COPY ▲▲▲"
        self.assertEqual(learned(GOOD.replace("It names each sentence it counted.", command)), "")
        print("taught: a long hand-off sentence; any other copy block passes")

    # Guards: a wording slip held a turn, and the session rewrote its whole conversation for it.
    def test_a_wording_slip_leaves_a_lesson_and_only_a_body_past_16_holds(self):
        body = "It names each sentence it counted."
        fifteen = "The hook now holds each long sentence past fourteen words, and lets shorter ones through."
        self.assertEqual(learned(GOOD.replace(body, fifteen)),
                         "Your last turn had a sentence of 15 words. Keep each to 9.")
        print("taught: a 15-word sentence, asked to nine")
        self.assertEqual(learned(GOOD.replace(body, fifteen.replace(" now", ""))), "")
        print("passed: a 14-word sentence")

        self.assertEqual(learned(GOOD.replace("Hook built", "The hook is built and tested")),
                         "Your last turn had a title of 6 words. Keep it to 5.")
        self.assertEqual(learned(GOOD.replace("Hook built", "The hook is built, tested")), "")
        print("taught: a 6-word title; a 5-word one passes")

        # GOOD's body holds one sentence beside these.
        sentences = lambda n: "\n\n".join(f"Sentence {k} stands alone." for k in range(1, n))
        self.assertEqual(learned(GOOD.replace(body, sentences(9))),
                         "Your last turn had a body of 9 sentences. Keep it to 8.")
        self.assertEqual(learned(GOOD.replace(body, sentences(16))),
                         "Your last turn had a body of 16 sentences. Keep it to 8.")
        self.assertEqual(learned(GOOD.replace(body, sentences(8))), "")
        print("taught: bodies of 9 and 16 sentences; 8 pass")
        held = run(GOOD.replace(body, sentences(17)))
        self.assertIn("Your body has 17 sentences. CLAUDE.md allows 8.", held)
        # Guards: a session answered a hold with its fix alone, pointing me "above".
        self.assertTrue(held.endswith("I never see a held turn, only the one after it: write your whole "
                                      "answer again, fixed, then end your turn."), held)
        self.assertNotIn("Change the wording", held)
        print("held: a body of 17 sentences")
        # Guards: an outside AI's four steps were cut to eight sentences, and lost what each waits on.
        steps = "\n".join(f"{n}. **{who}** — Do part {n}.\n   after: step {n} · result: its page.\n   Done when it shows."
                          for n, who in enumerate(("You", "Me", "Session 31", "New session", "You"), 1))
        self.assertEqual(learned(GOOD.replace(body, steps)), "")
        self.assertIn("a sentence of 16 words", learned(GOOD.replace(body, steps.replace("Do part 2.", fifteen))))
        self.assertIn("a body of 9 sentences", learned(GOOD.replace(body, f"{steps}\n\n{sentences(9)}")))

    # Guards: a turn held for a late Your move lost the wording lesson it earned beside it.
    def test_a_held_turn_still_leaves_its_lessons_each_once(self):
        turn_lessons.take("made-up-id")
        slipped = GOOD.replace("Hook built", "The hook is built and tested") + "\n\nText after."
        for _ in range(2):
            self.assertIn("Text follows Your move", run(slipped))
        self.assertEqual(turn_lessons.take("made-up-id"), "Your last turn had a title of 6 words. Keep it to 5.")

    # Guards: talking.md's own "/9-stop 22 23" example, held in an advisor's turn as a command naming
    # no session, though /9-stop names its sessions.
    def test_an_advisor_hands_me_a_stop_but_never_another_unnamed_command(self):
        seats = os.path.join(PROJECT, "stop-seats")
        os.makedirs(os.path.join(seats, "01"))
        with open(os.path.join(seats, "01", "record.json"), "w") as f:
            json.dump({"number": "01", "title": "01-advisor", "session_id": "advisor-id"}, f)
        stop = GOOD.replace("Ruling: keep the hook.", "Action: stop sessions 22 and 23. Type `/9-stop 22 23` here.")
        self.assertEqual(run(stop, session="advisor-id", seats=seats), "")
        other = GOOD.replace("Ruling: keep the hook.", "Action: hand 07 over. Type `/session-resume 07`.")
        self.assertIn("types into the advisor's own pane", run(other, session="advisor-id", seats=seats))
        print("passed: an advisor's /9-stop 22 23; held: /session-resume naming no session")

    # Guards: a thinking session waited on another's pushing and deploying, naming no step it needed.
    def test_a_wait_on_another_sessions_work_names_the_step_it_needs(self):
        wait = lambda move: run(GOOD.replace("Ruling: keep the hook.", move))
        self.assertIn("Your Wait names session 10's work, and no step you need from it",
                      wait("Wait: session 10 pushes and deploys."))
        for move in ("Wait: session 05 speaks next. I answer its turn then.",
                     "Wait: session 10 deploys. My walk needs its server.",
                     "Wait: session 41 proves the upload, then A2 goes out.",
                     "Wait: my agent finishes near 15:40, in 6 minutes.",
                     "Wait: session 02's wave 24 closes."):
            self.assertEqual(wait(move), "", move)
        print("held: a Wait on session 10's work naming no step; passed: each naming its step")

    # Guards: "I build both now.", a ruling I could not read alone.
    def test_a_move_names_what_its_pronoun_means(self):
        move = lambda said: learned(GOOD.replace("Ruling: keep the hook.", said))
        for said, word in (("Ruling: I build both now.", "both"), ("Ruling: session 24 moves them.", "them"),
                           ("Ruling: I send them, then report.", "them"), ("Action: scan it with your iPhone.", "it"),
                           ("Ruling: it reads \"Paid\".", "it"), ("Ruling: I make these now.", "these"),
                           ("Wait: both finish, then I write my report.", "both")):
            self.assertIn(f"Your last turn's move said \"{word}\"", move(said), said)
        for said in ("Ruling: open flow 36, and rule it.", "Ruling: Codex may write your library. I check its work.",
                     "Wait: sessions 21 and 22 finish. I check both, then report.",
                     "Wait: both runs end, then I report.", "Ruling: agree item 14, with its side note: \"Keep it\".",
                     "Action: type `/9-stop 13`. It stops session 13.", "Ruling: I land the fix, then close it.",
                     "Wait: that run ends, then I report.", "Answer: does an app create people it never stores?"):
            self.assertNotIn("move said", move(said), said)
        self.assertEqual(learned(GOOD.replace("It names each sentence it counted.", "I build both now.")), "")
        print("taught: a move's pronoun with no name before it; passed: one repeating a name, and any in the body")

    # Guards: a mission's turn I never read, held and written again for one long sentence.
    def test_a_turns_wording_is_taught_only_where_i_read(self):
        root = os.path.join(PROJECT, "read")
        seats = os.path.join(root, ".claude", "state", "sessions")
        spoke = os.path.join(root, "22.jsonl")
        line = "Session 20, my team lead, sends you on."
        records = {"20": {"number": "20", "title": "20-a-team", "session_id": "lead-id"},
                   "22": {"number": "22", "title": "22-a-mission", "session_id": "mission-id", "transcript": spoke,
                          "claimed": "2026-12-16T10:00:00"}}
        for nn, rec in records.items():
            os.makedirs(os.path.join(seats, nn))
            with open(os.path.join(seats, nn, "record.json"), "w") as f:
                json.dump(rec, f)

        def said(*words: str, topic: str | None = "") -> None:
            """Seat 22's transcript, each of WORDS typed there; seat 20 drives it, on TOPIC, unless None."""
            with open(spoke, "w") as f:
                f.write("".join(json.dumps({"type": "user", "uuid": f"u{i}", "timestamp": "2026-12-16T20:00:00.000Z",
                                            "message": {"role": "user", "content": w}}) + "\n" for i, w in enumerate(words)))
            with open(os.path.join(seats, "20", "driving.json"), "w") as f:
                json.dump({} if topic is None else {"22": {"topic": topic, "session": "mission-id"}}, f)

        sys.path.insert(0, LIB)
        import typist
        os.makedirs(os.path.join(root, ".claude", "state", "typed"))
        with open(os.path.join(root, ".claude", "state", "typed", "22.jsonl"), "w") as f:
            f.write(json.dumps({"at": "2026-12-16T11:00:00", "by": "20", "line": typist.digest(line)}) + "\n")
        long = GOOD.replace("Hook built", "The hook is built and tested")
        held = lambda turn=long, hook=HOOK: learned(turn, session="mission-id", seats=seats, transcript=spoke, hook=hook)
        # Guards: a handed-over mission read as one I typed into, by its successor's own first message.
        said(line, "First, run the skill `0-session` with exactly `22 keep`. It gives you session 22's number.")
        self.assertEqual(held(), "", "its lead alone typed there")
        # A Wait naming no step it needs is no wording: it stalls the work, read or not.
        self.assertIn("no step you need from it", held(GOOD.replace("Ruling: keep the hook.", "Wait: session 10 pushes and deploys.")))
        self.assertEqual(held(GOOD.replace("Ruling: keep the hook.", "Wait: session 20 drives me next.")), "", "its driver")
        said(line, "why is the hook red?")
        self.assertIn("title of 6 words", held(), "I typed there too")
        for topic in (None, "its start"):
            said(line, topic=topic)
            self.assertIn("title of 6 words", held(), f"driven on {topic}, so I read it")
        print("passed: a mission's long title; taught: the same, once I typed there, or with no driver")

    # Guards: a turn its session's own wait woke, read as already held, so no check of mine ever read it.
    def test_a_woken_turn_is_held_once_like_any_other(self):
        path = os.path.join(PROJECT, "woken.jsonl")
        woke = {"type": "user", "message": {"role": "user", "content": "<task-notification>\nWoke on 11.\n</task-notification>"}}
        held = {"type": "user", "isMeta": True, "message": {"role": "user", "content": "Stop hook feedback:\nToo long."}}
        long = GOOD + "\n\nText after."
        for records, holds in (([woke], True), ([woke, held], False), ([held, woke], True)):
            with open(path, "w") as f:
                f.write("".join(json.dumps(r) + "\n" for r in records))
            self.assertEqual(bool(run(long, active=True, transcript=path)), holds, records)

    # Guards: my ask for "slightly less verbose, even more?"
    def test_a_filler_word_is_taught_outside_code_and_quotes(self):
        body = "It names each sentence it counted."
        self.assertIn("filler word \"actually\"", learned(GOOD.replace(body, "It actually names each sentence.")))
        for kept in ("It names `currently` in code.", "It quotes \"simply\" as given."):
            self.assertEqual(learned(GOOD.replace(body, kept)), "", kept)
        print("taught: \"actually\" in prose; passed: in a code span, in a quote")


# CLAUDE.md writes its limits in words.
NUMBERS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8,
           "nine": 9, "ten": 10, "eleven": 11, "twelve": 12}


class Limits(unittest.TestCase):
    # Guards: the drift item 91 found: CLAUDE.md said nine words, the hook held at twelve.
    def test_lib_sentences_limits_are_claude_mds(self):
        sys.path.insert(0, LIB)
        import sentences
        with open(CLAUDE_MD) as f:
            text = f.read().split("## Communication", 1)[1].split("\n## ", 1)[0]
        said = {"title": re.search(r"\*\*Title\.\*\*\s+(\w+) words or fewer", text),
                "body": re.search(r"\*\*Body\.\*\*[^\n]*?\b(\w+) at most", text),
                "sentence": re.search(r"^- (\w+) words maximum, every sentence", text, re.M)}
        for name, found in said.items():
            self.assertIsNotNone(found, f"CLAUDE.md's {name} limit is not where this test reads it")
        self.assertEqual({k: NUMBERS[m.group(1).lower()] for k, m in said.items()},
                         {"title": sentences.TITLE_MAX, "body": sentences.BODY_MAX,
                          "sentence": sentences.SENTENCE_MAX})
        print(f"equal: CLAUDE.md and lib/sentences.py, {sentences.TITLE_MAX}, "
              f"{sentences.SENTENCE_MAX} and {sentences.BODY_MAX}")


if __name__ == "__main__":
    unittest.main()
