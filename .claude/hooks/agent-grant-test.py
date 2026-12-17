#!/usr/bin/env python3
"""Check hooks/agent-grant.py refuses each agent a mission never granted, and spares a session on no plan."""

import contextlib
import importlib.util
import io
import json
import os
import sys
import tempfile
import unittest
import unittest.mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "lib"))
SPEC = importlib.util.spec_from_file_location("agent_grant", os.path.join(HERE, "agent-grant.py"))
HOOK = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(HOOK)
import successor  # noqa: E402  loaded before ROOT moves: its pages read their scripts at load

# A made-up world: lead 20's plan runs mission A1 as seat 21, granted two Explore on Sonnet;
# A2 as 22, granted nothing; R1, a redraw, as 23, granted anyway. Seat 30 runs no mission.
ROOT = tempfile.mkdtemp()
WORK = os.path.join(ROOT, ".claude", "state", "sessions")
HOOK.registry.ROOT, HOOK.registry.WORK = ROOT, WORK
# Seat 31 runs a brief granting one Explore on Sonnet; 32, a brief naming no helper, though
# a source it carries holds a grant line.
SEATS = {"21": "21-a1-grant", "22": "22-a2-bare", "23": "23-r1-redraw-group", "30": "30-briefed", "20": "20-lead",
         "31": "31-briefed-granted", "32": "32-briefed-bare"}
BRIEFS = {"31": (".claude/state/sessions/01/briefs/granted", "Agents granted: 1 Explore at once, on sonnet.\n"),
          "32": (".claude/state/sessions/01/briefs/bare", "Work alone.\n")}
for folder, text in BRIEFS.values():
    if folder.endswith(".md"):
        continue
    os.makedirs(os.path.join(ROOT, folder, "sources"))
    with open(os.path.join(ROOT, folder, "00-read-me.md"), "w") as f:
        f.write(f"# The brief\n\n{text}")
    with open(os.path.join(ROOT, folder, "sources", "A1-mission.md"), "w") as f:
        f.write("Agents granted: 6 general-purpose at once, on opus.\n")
MISSIONS = {"A1": ("grant", "- Agents granted: 2 Explore at once, on sonnet.\n"),
            "A2": ("bare", "You may run an Explore agent, `model: sonnet`.\n"),
            "R1": ("redraw group", "Agents granted: 1 Explore at once, on sonnet.\n")}
# Lead 40's team: missions B1 as 41 and B2 as 42, each granted six Explore on Sonnet;
# B3 as 43, stopped, its seat no longer running.
SEATS.update({"40": "40-lead", "41": "41-b1-team", "42": "42-b2-team", "43": "43-b3-stopped"})
# Seat 33 runs a brief file granting one Explore on Sonnet, as a session's briefs/ holds them.
# Seat 34 builds on no plan; 35 builds too, its helpers 36 and 37 launched --for help.
SEATS.update({"33": "33-brief-file", "34": "34-builds", "35": "35-builds", "36": "36-helper", "37": "37-helper"})
FILE_BRIEF = ".claude/state/sessions/01/briefs/api-words.md"
os.makedirs(os.path.join(ROOT, os.path.dirname(FILE_BRIEF)), exist_ok=True)
with open(os.path.join(ROOT, FILE_BRIEF), "w") as f:
    f.write("# Our API\n\nAgents granted: 1 Explore at once, on sonnet.\n")
BRIEFS["33"] = (FILE_BRIEF, "")
HELPERS = {"35": {"36": {"for": "help"}, "37": {"for": "help"}}}
TEAM = {"B1": ("team", "Agents granted: 6 Explore at once, on sonnet.\n"),
        "B2": ("team", "Agents granted: 6 Explore at once, on sonnet.\n"),
        "B3": ("stopped", "Agents granted: 6 Explore at once, on sonnet.\n")}
for n, title in SEATS.items():
    os.makedirs(os.path.join(WORK, n))
    with open(os.path.join(WORK, n, "record.json"), "w") as f:
        json.dump({"number": n, "title": title, "session_id": f"s{n}",
                   "transcript": os.path.join(ROOT, f"{n}.jsonl")}, f)
for lead, missions, seats in (("20", MISSIONS, ("21", "22", "23")), ("40", TEAM, ("41", "42", "43"))):
    os.makedirs(os.path.join(WORK, lead, "missions"))
    stage = []
    for (k, (name, text)), n in zip(missions.items(), seats):
        file = f".claude/state/sessions/{lead}/missions/{k}-{name.replace(' ', '-')}.md"
        with open(os.path.join(ROOT, file), "w") as f:
            f.write(f"# {k} — {name}\n\n## Your folder\n\n{text}")
        stage.append({"id": k, "name": name, "file": file, "session": n, "title": SEATS[n]})
    with open(os.path.join(WORK, lead, "stages.json"), "w") as f:
        json.dump({"stages": [{"missions": stage}]}, f)
# Every seat runs but 43, as Claude Code's own records say.
LIVE = {f"s{n}": {"pid": 1} for n in SEATS if n != "43"}


def said(d: dict) -> str:
    return json.dumps(d) + "\n"


def use(i: str, kind: str = "Explore", model: str = "sonnet") -> str:
    return said({"type": "assistant", "message": {"content": [
        {"type": "tool_use", "id": i, "name": "Agent",
         "input": {"description": "look", "prompt": "x", "subagent_type": kind, "model": model}}]}})


def result(i: str, text: str, error: bool = False) -> str:
    return said({"type": "user", "message": {"content": [
        {"type": "tool_result", "tool_use_id": i, "is_error": error, "content": [{"type": "text", "text": text}]}]}})


def notified(i: str) -> str:
    return said({"type": "user", "message": {"content": [{"type": "text", "text":
        f"<task-notification>\n<task-id>a1</task-id>\n<tool-use-id>{i}</tool-use-id>\n"
        f"<status>completed</status>\n</task-notification>"}]}})


LAUNCHED = "Async agent launched successfully.\nagentId: a1\nThe agent is working in the background."


def call(n: str, lines: str = "", **said_) -> str:
    """Session N's Agent call, after its transcript's LINES: the refusal, or "" when it passes."""
    path = os.path.join(ROOT, f"{n}.jsonl")
    with open(path, "w") as f:
        if n in BRIEFS:
            f.write(said({"type": "user", "message": {"role": "user", "content":
                f"Read {BRIEFS[n][0]}/ whole, 00-read-me.md first. Before any work, say back what you understood."}}))
        f.write(lines)
    event = {"session_id": f"s{n}", "transcript_path": path, "tool_name": "Agent", "tool_use_id": "now",
             "tool_input": {"description": "look", "prompt": "x", "subagent_type": "Explore", "model": "sonnet",
                            **said_}}
    out = io.StringIO()
    with contextlib.redirect_stdout(out), unittest.mock.patch("sys.stdin", io.StringIO(json.dumps(event))):
        try:
            HOOK.main()
        except SystemExit:
            pass
    got = out.getvalue()
    return json.loads(got)["hookSpecificOutput"]["permissionDecisionReason"] if got else ""


class Brief(unittest.TestCase):
    # Guards: a brief's grant ignored, or a briefed session with none held to anything.
    def test_a_brief_naming_helpers_holds_its_session(self):
        self.assertEqual(call("31"), "")
        got = call("31", subagent_type="general-purpose")
        self.assertIn("Refused: the brief .claude/state/sessions/01/briefs/granted/ grants no general-purpose "
                      "on sonnet.", got)
        self.assertIn("granted/00-read-me.md", got)
        self.assertIn("1 Explore on sonnet at once, and 1 run now", call("31", use("t1")))
        print("refused:", got)

    # Guards: a brief naming no helper refused, or a grant line in its sources/ taken as its own.
    def test_a_brief_naming_no_helper_passes(self):
        self.assertEqual(call("32"), "")
        self.assertEqual(call("32", subagent_type="general-purpose", model="opus"), "")
        print("passed: a brief naming no helper, a source's grant aside")


def runs(n: str, many: int) -> str:
    """Session N's transcript, written with MANY background agents running; its lines too."""
    lines = "".join(use(f"{n}-{i}") + result(f"{n}-{i}", LAUNCHED) for i in range(many))
    with open(os.path.join(ROOT, f"{n}.jsonl"), "w") as f:
        f.write(lines)
    return lines


class Team(unittest.TestCase):
    # Guards: a team of nine sessions running six agents each, about fifty-four at once.
    def test_a_teams_seventh_agent_is_refused_its_sixth_passes(self):
        with unittest.mock.patch.object(HOOK.registry, "claude_records", return_value=LIVE):
            runs("40", 0)
            runs("43", 0)
            three = runs("41", 3)
            self.assertEqual(call("42", runs("42", 2)), "")
            got = call("42", runs("42", 3))
            self.assertIn("Refused: team 40's sessions run 6 agents at once, and a team runs 6 at most.", got)
            self.assertIn("Wait for one of the team's agents to end, then call again.", got)
            runs("42", 2)
            self.assertIn("run 6 agents at once", call("40", runs("40", 1)))
            self.assertIn("run 7 agents at once", call("41", three + use("x") + result("x", LAUNCHED)))
            runs("40", 0)
            runs("43", 4)
            self.assertEqual(call("41", three), "")
        print("refused:", got)
        print("counted: the lead's agents; a stopped mission's aside")


class Grant(unittest.TestCase):
    # Guards: a mission with no grant line runs agents unasked.
    def test_a_mission_with_no_grant_is_refused_and_told_the_line(self):
        got = call("22")
        self.assertIn("Refused: mission A2 grants no agent.", got)
        self.assertIn('"Agents granted: <how many> <agent type> at once, on <model>."', got)
        self.assertIn("## Your folder", got)
        print("refused:", got)

    # Guards: a granted mission refused, or a briefed session or a lead held to a grant.
    def test_a_granted_call_and_a_session_with_no_mission_pass(self):
        self.assertEqual(call("21"), "")
        self.assertEqual(call("30"), "")
        self.assertEqual(call("20"), "")
        self.assertEqual(call("99"), "")
        print("passed: a granted mission, a briefed session, a lead, an unnumbered session")

    # Guards: a grant stretched to another model or another agent type.
    def test_another_model_or_type_is_refused(self):
        self.assertIn("grants no Explore on opus", call("21", model="opus"))
        self.assertIn("grants no general-purpose on sonnet", call("21", subagent_type="general-purpose"))
        self.assertIn("grants no Explore on no named model", call("21", model=""))
        print("refused: another model, another type, no model")

    # Guards: a count passed while two run, or an ended agent still counted.
    def test_the_count_holds_agents_running_now(self):
        two = use("t1") + result("t1", LAUNCHED) + use("t2")
        self.assertIn("grants 2 Explore on sonnet at once, and 2 run now", call("21", two))
        self.assertEqual(call("21", two + result("t2", "Found it.")), "")
        self.assertEqual(call("21", two + notified("t1")), "")
        self.assertEqual(call("21", two + result("t2", "Refused: x", error=True)), "")
        self.assertEqual(call("21", use("h1", "haiku-lens", "haiku") + use("t1")), "")
        print("counted: running agents of the kind; ended, refused and other kinds aside")

    # Guards: a redraw or recheck mission launching agents, granted or not.
    def test_a_redraw_mission_is_refused_every_agent(self):
        self.assertIn("is a redraw or recheck mission. It draws itself, on Sonnet", call("23"))
        print("refused: a redraw mission, though its file grants one")

    # Guards: reader agents launched unpriced waste tokens.
    def test_a_session_with_no_grant_runs_one_agent_until_my_latest_message_names_agents(self):
        def mine(text: str) -> str:
            return said({"type": "user", "message": {"content": text}})

        one = use("t1") + result("t1", LAUNCHED)
        self.assertEqual(call("30", mine("Read the plan.")), "")
        for n in ("30", "20"):
            got = call(n, mine("Read the plan.") + one)
            self.assertIn(f"Refused: session {n} already runs an agent, and no grant lets it run more.", got)
            self.assertIn("or my yes to your Ruling pricing them", got)
        self.assertIn("already runs an agent", call("30", mine("Run three agents on it.") + one + mine("No agents.")))
        self.assertEqual(call("30", mine("Yes: three Explore agents on Sonnet.") + one), "")
        print("refused:", got)

    # Guards: a call naming no model loses its agent file's model.
    def test_an_agent_files_model_counts(self):
        self.assertEqual(HOOK.kind({"subagent_type": "nothing-here"}), ("nothing-here", ""))
        self.assertEqual(HOOK.kind({"model": "claude-sonnet-5-5"}), ("general-purpose", "sonnet"))
        print("kind: a full model id reads as its family; no file, no model")


def coded() -> str:
    """A transcript line: the session ran 5-coder, through Skill."""
    return said({"type": "assistant", "message": {"content": [
        {"type": "tool_use", "id": "k1", "name": "Skill", "input": {"skill": "5-coder", "args": "the rename"}}]}})


class Build(unittest.TestCase):
    # Guards: a brief that is a file still has its grant read.
    def test_a_brief_files_grant_holds_its_session(self):
        self.assertEqual(call("33"), "")
        got = call("33", subagent_type="general-purpose")
        self.assertIn(f"Refused: the brief {FILE_BRIEF} grants no general-purpose on sonnet.", got)
        print("refused:", got)

    # Guards: a build held to one agent writes a large rename alone.
    def test_a_build_runs_three_on_sonnet_then_is_refused(self):
        two = coded() + "".join(use(f"b{i}", "general-purpose") + result(f"b{i}", LAUNCHED) for i in range(2))
        self.assertEqual(call("34", two, subagent_type="general-purpose"), "")
        three = two + use("b2", "general-purpose") + result("b2", LAUNCHED)
        got = call("34", three, subagent_type="general-purpose")
        self.assertIn("Refused: session 34's build already runs 3 agents on Sonnet, its standing grant.", got)
        self.assertIn("already runs an agent", call("34", two, model="haiku"))
        self.assertEqual(call("34", coded(), model="haiku"), "")
        self.assertIn("already runs an agent", call("34", "".join(use(f"b{i}") + result(f"b{i}", LAUNCHED)
                                                                  for i in range(1)), subagent_type="general-purpose"))
        print("refused:", got)
        print("passed: two running, a third on Sonnet; refused: another model past one, a non-build past one")

    # Guards: a build and its helpers each running their own three, twelve at once.
    def test_a_build_and_its_helpers_run_six_together(self):
        live = {**LIVE, **{f"s{n}": {"pid": 1} for n in ("35", "36", "37")}}
        with unittest.mock.patch.object(HOOK.registry, "claude_records", return_value=live), \
                unittest.mock.patch.object(successor, "taken", side_effect=lambda mm: HELPERS.get(mm, {})), \
                unittest.mock.patch.object(successor.follow, "same", return_value=True):
            def busy(n: str, many: int) -> str:
                lines = coded() + "".join(use(f"{n}-{i}", "general-purpose") + result(f"{n}-{i}", LAUNCHED)
                                          for i in range(many))
                with open(os.path.join(ROOT, f"{n}.jsonl"), "w") as f:
                    f.write(lines)
                return lines
            busy("35", 2)
            busy("36", 3)
            self.assertEqual(call("37", busy("37", 0), subagent_type="general-purpose"), "")
            got = call("37", busy("37", 1), subagent_type="general-purpose")
            self.assertIn("Refused: session 35 and its helpers run 6 agents at once, and a team runs 6 at most.", got)
            self.assertIn("session 35 and its helpers run 6", call("35", busy("35", 2), subagent_type="general-purpose"))
        print("refused:", got)


if __name__ == "__main__":
    unittest.main()
