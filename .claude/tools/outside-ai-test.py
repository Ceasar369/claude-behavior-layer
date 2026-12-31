#!/usr/bin/env python3
"""Reason: privacy. Checks the one lock around every outside AI: what it refuses, and what it lets through."""
# Guards: an AI opened plain in this project reading each vendor's key. No AI runs here: the lock holds a shell.

import contextlib
import importlib.util
import io
import json
import os
import shutil
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("outside_ai_test", os.path.join(HERE, "outside-ai.py"))
outside = importlib.util.module_from_spec(spec)
spec.loader.exec_module(outside)


class Lock(unittest.TestCase):
    def test_a_locked_ai_reads_the_project_writes_its_prototypes_alone_and_meets_no_secret(self):
        with tempfile.TemporaryDirectory() as top:
            home = os.path.realpath(top)
            root = os.path.join(home, "project")
            keys = os.path.join(root, ".claude", "state", "push")
            for d in (os.path.join(root, "code", "api"), os.path.join(root, "code", "prototypes"),
os.path.join(root, ".git"), keys, os.path.join(home, "papers")):
                os.makedirs(d)
            for rel in ("code/api/.env", "code/api/.env.local", "code/api/.env.staging", ".env", "code/api/.env.example", "code/api/page.ts"):
                with open(os.path.join(root, rel), "w") as f:
                    f.write("made-up\n")
            with open(os.path.join(keys, "key.pem"), "w") as f:
                f.write("made-up\n")
            with patch.object(outside, "ROOT", root), patch.object(outside, "HOME", home), \
                    patch.object(outside, "SECRETS", [keys]), patch.object(outside, "OWN", []):
                does = lambda act: subprocess.run(outside.locked(["/bin/sh", "-c", act]), cwd=root,
                                                  capture_output=True).returncode == 0
                for act in ("cat code/api/page.ts", "cat code/api/.env.example", "touch code/prototypes/new.tsx"):
                    self.assertTrue(does(act), act)
                for act in ("cat code/api/.env", "cat code/api/.env.local", "cat code/api/.env.staging", "cat .env", "cat .claude/state/push/key.pem",
                            "touch code/api/new.ts", "mv code/api/.env code/api/open.txt", "touch .git/index", "touch ../papers/new.txt"):
                    self.assertFalse(does(act), act)
                # Guards: an AI's window handing its commands to a helper left running outside the lock.
                door = os.path.join(home, "helper.sock")
                with socket.socket(socket.AF_UNIX) as helper:
                    helper.bind(door)
                    helper.listen(1)
                    reach = ["/usr/bin/python3", "-c", "import socket, sys; socket.socket(socket.AF_UNIX).connect(sys.argv[1])", door]
                    self.assertEqual(subprocess.run(reach, capture_output=True).returncode, 0)
                    self.assertNotEqual(subprocess.run(outside.locked(reach), capture_output=True).returncode, 0)
                self.assertFalse(does("launchctl list"))

    def test_a_codex_session_writes_my_library_itself_and_no_other_ai_does(self):
        # Guards: a Codex session's library pages written a second time by a Claude one.
        import registry
        with tempfile.TemporaryDirectory() as top:
            home = os.path.realpath(top)
            root = os.path.join(home, "project")
            records = {"sessions/05/record.json": "codex-1", "sessions/06/record.json": "grok"}
            for rel in ("code/api/page.ts", ".claude/rules/rule.md", "knowledge/MOC.md", "CLAUDE.md", ".git/index",
                        "library/port.md", "library/graphs/how.md", "../project-build-05/code/api/page.ts",
                        "../project-build-06/code/api/page.ts", "../project-fix-05/t.py", "../project-fix-06/t.py", *records):
                os.makedirs(os.path.dirname(os.path.join(root, rel)), exist_ok=True)
                with open(os.path.join(root, rel), "w") as f:
                    f.write(json.dumps({"ai": records[rel]}) if rel in records else "made-up\n")
            os.symlink(os.path.join(root, "code", "api"), os.path.join(root, "library", "way"))
            with patch.object(outside, "ROOT", root), patch.object(outside, "HOME", home), patch.object(outside, "OWN", []), \
                    patch.object(outside.ais, "ROOT", root), \
                    patch.object(outside, "SECRETS", []), patch.object(registry, "WORK", os.path.join(root, "sessions")):
                does = lambda seat, act: subprocess.run(outside.locked(["/bin/sh", "-c", act], seat), cwd=root,
                                                        capture_output=True).returncode == 0
                # Guards: Codex building in my real code, or in another session's copy.
                for act in ("echo more >> library/port.md", "touch library/new.md && rm library/new.md", "touch library/graphs/new.md",
                            "echo x >> ../project-build-05/code/api/page.ts", "echo x >> ../project-fix-05/t.py"):
                    self.assertFalse(does("06", act), act)
                    self.assertFalse(does("", act), act)
                    self.assertTrue(does("05", act), act)
                self.assertFalse(does("05", "echo x >> ../project-build-06/code/api/page.ts || echo x >> ../project-fix-06/t.py"))
                for act in ("touch code/api/new.ts", "echo x >> .claude/rules/rule.md", "echo x >> CLAUDE.md",
                            "echo x >> knowledge/MOC.md", "touch .git/new", "touch library/way/new.ts",
                            "mv code/api/page.ts library/page.md",
                            "ln code/api/page.ts library/page.md && echo x >> library/page.md"):
                    self.assertFalse(does("05", act), act)

    def test_my_logins_and_vendor_keys_sit_in_a_refused_folder(self):
        # Guards: an AI reading my four logins' file, kept outside the project.
        import logins_file
        self.assertIn(os.path.dirname(logins_file.PATH), outside.SECRETS)


    def test_inside_the_lock_chrome_starts_as_for_claude_and_a_process_still_reads_its_start(self):
        # Guards: a Codex seat refused the browser servers a Claude session has; each plan tool crashing on ps.
        import ports
        chrome = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
        self.assertEqual(subprocess.run(outside.locked([chrome, "--version"]), capture_output=True).returncode, 0)
        ask = ("import sys; sys.path.insert(0, sys.argv[1]); import ports; pid = int(sys.argv[2]); "
               "print(ports.started([pid], fresh=True)[pid], ports.alive(pid))")
        lib = os.path.join(os.path.dirname(HERE), "lib")
        said = subprocess.run(outside.locked([sys.executable, "-c", ask, lib, str(os.getpid())]), capture_output=True, text=True)
        self.assertEqual(said.stdout.strip(), f"{ports.started([os.getpid()], fresh=True)[os.getpid()]} True", said.stderr)


class Browsers(unittest.TestCase):
    # Guards: a Codex seat with no browser server, though a Claude session has four.
    def test_a_codex_seat_starts_each_browser_server_claude_starts(self):
        flags = outside.seated("codex-1", "05", "sid", "", "", "hello")
        names = list(outside.mcp.servers(outside.ROOT))
        self.assertIn("chrome-default", names)
        given = [flags[i + 1] for i, f in enumerate(flags) if f == "-c" and flags[i + 1].startswith("mcp_servers.")]
        for name in names:
            command = next(g for g in given if g.startswith(f"mcp_servers.{name}.args="))
            self.assertIn("$LAYER_ROOT", command)
            self.assertNotIn("$CLAUDE_PROJECT_DIR", command)
            self.assertIn(f'mcp_servers.{name}.env_vars=["LAYER_ROOT", "LAYER_SESSION"]', given)
            # Guards: a session's servers refused their folder, and its hidden Chromium crashed on its own sandbox.
            self.assertIn(".claude/state/sessions/$LAYER_SESSION/playwright-mcp", command)
            self.assertNotIn(".claude/state/playwright-mcp/", command)
            if "--headless" in command:
                self.assertIn("--headless --no-sandbox", command)
        self.assertEqual(flags[-1], "hello")

    # Guards: a Codex seat starting with AGENTS.md alone, CLAUDE.md and every rule file unread.
    def test_a_codex_seat_starts_with_claude_md_and_each_rule_file_whole(self):
        import glob
        import tomllib
        flags = outside.seated("codex-1", "05", "sid", "", "", "hello")
        given = next(flags[i + 1] for i, f in enumerate(flags) if f == "-c" and flags[i + 1].startswith("developer_instructions="))
        told = tomllib.loads(given)["developer_instructions"]
        rules = glob.glob(os.path.join(outside.ROOT, ".claude", "rules", "**", "*.md"), recursive=True)
        for path in [os.path.join(outside.ROOT, "CLAUDE.md"), *rules]:
            with open(path, encoding="utf-8") as f:
                self.assertIn(f.read(), told, path)

    # Guards: seat 07's hidden browser refused its own socket, and its Chrome never handed over its window.
    def test_a_seat_reaches_playwrights_sockets_and_chromes_singleton(self):
        temp = os.path.realpath(tempfile.gettempdir())
        for folder, name in ((os.path.join(temp, "pw-0123abcd", "trial"), "browser-1.sock"),
                             (os.path.join(temp, "com.google.Chrome.Trial1"), "SingletonSocket")):
            os.makedirs(folder, exist_ok=True)
            self.addCleanup(shutil.rmtree, folder if "Chrome" in folder else os.path.dirname(folder), True)
            path = os.path.join(folder, name)
            server = socket.socket(socket.AF_UNIX)
            server.bind(path)
            server.listen(1)
            self.addCleanup(server.close)
            ask = "import socket, sys; s = socket.socket(socket.AF_UNIX); s.connect(sys.argv[1]); print('ok')"
            said = subprocess.run(outside.locked([sys.executable, "-c", ask, path]), capture_output=True, text=True)
            self.assertEqual(said.stdout.strip(), "ok", said.stderr)


class Cut(unittest.TestCase):
    def test_a_gemini_out_of_its_week_reads_cut_short_and_no_other_turn_does(self):
        # Guards: a Gemini stopped by its week reading as a finished job.
        pane = lambda *lines: patch.object(outside.iterm, "screen", lambda p: [[[line, "", 0]] if line else [] for line in lines])
        gemini, ran_out = {"ai": "gemini-1", "pane": "P"}, ("⚠ Individual quota", "reached. Please upgrade")
        with pane("> Read it.", "", *ran_out, ">"):
            self.assertTrue(outside.cut(gemini))
            self.assertFalse(outside.cut({"ai": "codex-1", "pane": "P"}))
        with pane("> Read it.", *ran_out, "> Go on.", "  It is read.", ">"):
            self.assertFalse(outside.cut(gemini))


class Conversation(unittest.TestCase):
    def test_an_outside_seat_never_takes_an_older_sessions_conversation(self):
        # Guards: a Gemini seat handed the words of an older session on the same number.
        import json
        import registry
        import transcripts
        with tempfile.TemporaryDirectory() as account:
            kept = os.path.join(account, "projects", transcripts.SLUG)
            os.makedirs(kept)
            with open(os.path.join(kept, "old.jsonl"), "w") as f:
                f.write(json.dumps({"customTitle": "33-older-work"}) + "\n")
            seat = {"title": "33-trial", "transcript": ""}
            with patch.object(registry, "LIVE", [account]):
                with patch.object(registry, "entries", lambda: {"33": {**seat, "ai": "gemini-1"}}):
                    self.assertEqual(transcripts.find("33"), ("", "33-trial"))
                with patch.object(registry, "entries", lambda: {}):
                    self.assertEqual(transcripts.find("33")[1], "33-older-work")

    def test_each_outside_seat_shows_its_own_conversation_as_it_grows(self):
        # Guards: a Transcript tab reading "no transcript", a Codex's, then a Gemini's.
        import ais
        import outside_talk as talk
        import registry
        import transcripts

        def codex(item: dict) -> str:
            return json.dumps({"timestamp": "2026-12-14T17:09:32.000Z", "type": "event_msg",
                               "payload": {"type": "item_completed", "item": item}}) + "\n"

        def seen(rec: dict) -> list:
            return [(t["who"], t.get("text") or [s.get("t") or s["say"] for s in t["steps"]])
                    for t in transcripts.thread(talk.path(rec)).turns]
        words = lambda text: [{"type": "text", "text": text}]
        with tempfile.TemporaryDirectory() as top:
            began = time.time() - 60
            day = os.path.join(top, "sessions", time.strftime("%Y/%m/%d"))
            os.makedirs(day)
            os.makedirs(os.path.join(top, "g"))
            seats = {"08": {"number": "08", "session_id": "c", "ai": "codex-1"}, "09": {"number": "09", "session_id": "g", "ai": "grok"}}
            seats["10"] = {"number": "10", "session_id": "m", "ai": "gemini-1"}
            runs = {sid: {"startedAt": began * 1000} for sid in "cgm"}
            with patch.object(ais, "RUNS", os.path.join(top, "runs")), patch.object(ais, "folder", lambda word: top), \
                    patch.object(talk, "GROK", top), patch.object(registry, "claude_records", lambda: runs), \
                    patch.object(registry, "folder", lambda n: os.path.join(top, n)):
                self.assertEqual(talk.path(seats["08"]), "", "nothing said yet")
                registry.write_whole(os.path.join(top, "08", registry.FIRST), "Test it in Java.\n")
                with open(os.path.join(day, "rollout-other.jsonl"), "w") as f:
                    f.write(codex({"type": "UserMessage", "content": words("Another seat's.")}))
                mine = os.path.join(day, "rollout-mine.jsonl")
                with open(mine, "w") as f:
                    f.write(codex({"type": "UserMessage", "content": words("Test it in Java.")}))
                self.assertEqual(seen(seats["08"]), [("you", "Test it in Java.")])
                with open(mine, "a") as f:
                    f.write(codex({"type": "CommandExecution", "id": "e1", "command": ["zsh", "-lc", "mvn test"],
                                   "aggregated_output": "BUILD FAILURE", "exit_code": 1}))
                    f.write(codex({"type": "AgentMessage", "content": words("It fails.")}))
                self.assertEqual(seen(seats["08"])[1], ("session", ["mvn test", "It fails."]))
                step = transcripts.thread(talk.path(seats["08"])).calls["e1"]
                self.assertTrue(step["err"])
                self.assertEqual(transcripts.call_of(talk.path(seats["08"]), step)[2], "BUILD FAILURE")

                db = sqlite3.connect(os.path.join(top, "g", "session.sqlite"))
                db.execute("CREATE TABLE cursorDiskKV (key TEXT UNIQUE ON CONFLICT REPLACE, value BLOB)")
                ask = "<timestamp>Saturday, Dec 12, 2026, 8:55 PM (UTC-5)</timestamp>\n<user_query>\nRead it.\n</user_query>"
                for k, row in enumerate(({"role": "user", "content": "<user_info>zsh</user_info>"}, {"role": "user", "content": words(ask)},
                                         {"role": "assistant", "content": [*words("Reading."), {
                                             "type": "tool-call", "toolCallId": "t\n1", "toolName": "Shell", "args": {"command": "ls"}}]},
                                         {"role": "tool", "content": [{"type": "tool-result", "toolCallId": "t\n1", "result": "exit: 0\na.md"}]},
                                         {"role": "assistant", "content": words("Too long.")},
                                         {"role": "user", "content": words(ask.replace("Read it.", "Stop hook feedback:\n- Your body has 9 sentences. CLAUDE.md"))},
                                         {"role": "assistant", "content": words("Short.")})):
                    db.execute("INSERT INTO cursorDiskKV VALUES (?, ?)", (f"b{k}", json.dumps(row).encode()))
                db.commit()
                self.assertEqual(seen(seats["09"]), [("you", "Read it."), ("session", ["Reading.", "ls", "Short."])])
                db.close()

                registry.write_whole(os.path.join(top, "10", registry.STATE), json.dumps(
                    {"conversation_id": "abc", "model": {"effort": "medium"}, "context_window": {"used_percentage": 23.7},
                     "quota": {"gemini-5h": {"remaining_fraction": 0.75, "reset_time": "2026-12-14T23:40:57Z"}}}))
                logs = os.path.join(top, "brain", "abc", ".system_generated", "logs")
                os.makedirs(logs)
                with open(os.path.join(logs, "transcript_full.jsonl"), "w") as f:
                    for k, line in enumerate((
                            {"type": "USER_INPUT", "content": "<USER_REQUEST>\nCompare them.\n</USER_REQUEST>\n<ADDITIONAL_METADATA>x"},
                            {"type": "PLANNER_RESPONSE", "tool_calls": [
                                {"name": "search_web", "args": {"query": "\"Search MCP\""}},
                                {"name": "run_command", "args": {"CommandLine": "\"ls /none\"", "toolSummary": "\"List it\""}}]},
                            {"type": "GENERIC", "status": "DONE", "content": "Created At: 1\nCompleted At: 2\n1: words"},
                            {"type": "GENERIC", "status": "DONE", "exit_code": 1,
                             "content": "Command exited with code 1.\n\nCommand output:\nNo such folder"},
                            {"type": "PLANNER_RESPONSE", "content": "They differ a lot."},
                            {"type": "SYSTEM_MESSAGE", "content": "The following is a <SYSTEM_MESSAGE> not sent by the user.\n\n<SYSTEM_MESSAGE>\n"
                             "Stop hook blocked termination: Your body has 11 sentences. CLAUDE.md allows 8.\nWhy: x\n</SYSTEM_MESSAGE>"},
                            {"type": "PLANNER_RESPONSE", "content": "They differ."})):
                        f.write(json.dumps({"step_index": k, "created_at": "2026-12-14T18:40:58Z", **line}) + "\n")
                self.assertEqual(seen(seats["10"]), [("you", "Compare them."), ("session", ["Searched “Search MCP”", "List it", "They differ."])])
                calls = transcripts.thread(talk.path(seats["10"])).calls
                self.assertEqual([transcripts.call_of(talk.path(seats["10"]), s)[2] for s in calls.values()], ["1: words", "No such folder"])
                self.assertEqual([s["err"] for s in calls.values()], [False, True])
                self.assertEqual(talk.running(seats["10"])[1:3], ("medium", 23.7))
                self.assertEqual(round(talk.running(seats["10"])[3][0]), 25)

    @staticmethod
    @contextlib.contextmanager
    def codex_seat():
        """Seat 08, a running Codex session whose conversation file the test writes, as (its record, its file, write)."""
        import ais
        import outside_talk as talk
        import registry
        with tempfile.TemporaryDirectory() as top:
            day = os.path.join(top, "sessions", time.strftime("%Y/%m/%d"))
            os.makedirs(day)
            sid = os.path.basename(top)
            seat = {"number": "08", "title": "08-trial", "session_id": sid, "ai": "codex-1", "transcript": ""}
            runs = {sid: {"startedAt": (time.time() - 60) * 1000}}
            conversation = os.path.join(day, "rollout-mine.jsonl")

            def write(at: str, item: dict) -> None:
                with open(conversation, "a") as f:
                    f.write(json.dumps({"timestamp": at, "type": "event_msg",
                                        "payload": {"type": "item_completed", "item": item}}) + "\n")
            with patch.object(ais, "RUNS", os.path.join(top, "runs")), patch.object(ais, "folder", lambda word: top), \
                    patch.object(registry, "claude_records", lambda: runs), \
                    patch.object(registry, "entries", lambda: {"08": seat}), \
                    patch.object(registry, "folder", lambda n: os.path.join(top, n)):
                registry.write_whole(os.path.join(top, "08", registry.FIRST), "Test it in Java.\n")
                yield seat, talk.kept(sid), write

    def test_the_reading_tool_shows_a_codex_seats_every_turn_with_its_bookmark(self):
        # Guards: a line typed into a Codex seat called unproven, the tool printing its last words alone.
        spec = importlib.util.spec_from_file_location("transcript_tool", os.path.join(HERE, "transcript.py"))
        tool = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(tool)
        said = lambda text: {"type": "UserMessage", "content": [{"type": "text", "text": text}]}
        answer = lambda text: {"type": "AgentMessage", "content": [{"type": "text", "text": text}]}
        with self.codex_seat() as (seat, _, write):
            write("2026-12-17T21:00:00Z", said("Test it in Java."))
            write("2026-12-17T21:00:05Z", answer("On it."))
            write("2026-12-17T21:02:00Z", said("Keep the old tests, then report."))
            write("2026-12-17T21:02:30Z", {"type": "CommandExecution", "id": "e1", "command": ["zsh", "-lc", "mvn test"],
                                           "aggregated_output": "BUILD SUCCESS", "exit_code": 0})
            write("2026-12-17T21:03:00Z", answer("Reported."))
            out = io.StringIO()
            with patch.object(sys, "argv", ["transcript.py", "new", "08"]), contextlib.redirect_stdout(out):
                tool.main()
            printed = out.getvalue()
            self.assertIn("4 of 4 turns since the start", printed)
            for words in ("Test it in Java.", "On it.", "Keep the old tests, then report.", "Reported."):
                self.assertIn(words, printed)
            last = tool.transcripts.stamp({"timestamp": "2026-12-17T21:03:00Z"})
            self.assertTrue(printed.rstrip().endswith(f"Bookmark: {last}"), printed[-80:])
            out = io.StringIO()
            with patch.object(sys, "argv", ["transcript.py", "new", "08", "--since", last]), \
                    contextlib.redirect_stdout(out):
                tool.main()
            self.assertIn("0 of 4 turns", out.getvalue())

    def test_two_processes_reading_one_conversation_at_once_keep_each_line_once(self):
        # Guards: 1100 and a session's reading tool each writing the kept file anew, or each adding the same lines.
        import multiprocessing
        import outside_talk as talk
        lines = 40
        with self.codex_seat() as (seat, kept, write):
            write("2026-12-17T21:00:00Z", {"type": "UserMessage", "content": [{"type": "text", "text": "Test it in Java."}]})
            done = multiprocessing.get_context("fork").Event()

            def read() -> None:
                while not done.is_set():
                    talk.path(seat)
                talk.path(seat)
            readers = [multiprocessing.get_context("fork").Process(target=read) for _ in range(2)]
            for p in readers:
                p.start()
            for k in range(lines):
                write("2026-12-17T21:01:00Z", {"type": "AgentMessage", "content": [{"type": "text", "text": f"Step {k}."}]})
                time.sleep(0.005)
            done.set()
            for p in readers:
                p.join(30)
                self.assertEqual(p.exitcode, 0)
            with open(kept) as f:
                got = [json.loads(line)["message"]["content"][0]["text"] for line in f]
            self.assertEqual(got, ["Test it in Java."] + [f"Step {k}." for k in range(lines)])


class Check(unittest.TestCase):
    def test_a_locked_ai_sees_its_own_drawing_and_is_refused_a_third_check(self):
        # Guards: a Codex asking 1100 ten times for a picture of its drawing, waiting six minutes, and getting none.
        import http.server
        import threading

        import prototype_check as pc
        import registry

        class Drawing(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200)
                self.send_header("Content-Type", "text/html")
                self.end_headers()
                self.wfile.write(b"<button onclick=\"document.querySelector('p').textContent='Held'\">Press</button><p>Sent</p>"
                                 + (b"<script>throw new Error('broken')</script>" if b"v2" in self.path.encode() else b""))

            def log_message(self, *a):
                pass
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Drawing)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.shutdown)
        # The lock writes a seat's folder and the prototypes alone: the pictures go there.
        seat = tempfile.mkdtemp(dir=os.path.realpath(tempfile.gettempdir()))
        self.addCleanup(shutil.rmtree, seat, ignore_errors=True)
        os.makedirs(os.path.join(seat, "trial"))
        with open(os.path.join(seat, "trial", "g1.json"), "w") as f:
            json.dump({"variations": [{"id": "v1"}, {"id": "v2"}]}, f)
        real = subprocess.run
        inside = lambda command, **more: real(outside.locked(command), **more)
        with patch.object(pc, "APP", seat), patch.object(pc, "PORT", server.server_port), \
                patch.object(registry, "folder", lambda n: seat), patch.object(pc.trial.subprocess, "run", inside), \
                patch.object(pc.prototype_kept, "whole", lambda *a: []):  # this made-up page has no file to build
            said, well = pc.check("08", "trial", 1, "", [pc.acted("click text=Press"), pc.acted("read p")], "", "")
            self.assertFalse(well)
            self.assertEqual(said.count("p reads: Held"), 4, said)
            self.assertEqual(said.count("error: broken"), 2, said)
            pictures = [n for _, _, names in os.walk(os.path.join(seat, "walk", "prototype")) for n in names if n.endswith(".png")]
            # The broken one's own pictures already show its fault: none is added.
            self.assertEqual(len(pictures), 4)
            self.assertIn("last check", pc.check("08", "trial", 1, "", [], "", "")[0])
            with self.assertRaises(SystemExit) as no:
                pc.check("08", "trial", 1, "v1", [], "", "")
            self.assertIn("checked twice", str(no.exception))


class Mission(unittest.TestCase):
    def test_a_teams_mission_runs_on_the_ai_its_plan_names_marks_its_own_objectives_and_finishes_on_its_report(self):
        # Guards: a plan's Codex starting as Claude, unable to mark its own objectives.
        import finish
        import launch
        import registry
        with tempfile.TemporaryDirectory() as top:
            root = os.path.realpath(top)
            missions = os.path.join(root, ".claude", "state", "sessions", "50", "missions")
            seat = os.path.join(root, ".claude", "state", "sessions", "51")
            for d in (missions, seat):
                os.makedirs(d)
            file = ".claude/state/sessions/50/missions/YA-count.md"
            for name in ("YA-count.md", "YA-objectives.md", "YB-objectives.md"):
                with open(os.path.join(missions, name), "w") as f:
                    f.write("Count.\n")
            plan = {"stages": [{"missions": [{"id": "YA", "name": "count", "file": file, "ai": "codex-1"}]}]}
            row = {**launch.staged([], plan)[0], "n": "51"}
            self.assertEqual((row["ai"], row["mission"]), ("codex-1", "YA"))
            room = patch.object(launch.ais, "left", lambda: {"codex-1": (50, 0)})
            with room, patch.object(launch.panes, "ROOT", root), patch.object(registry, "folder", lambda n: os.path.join(os.path.dirname(seat), n)), \
                    patch.object(outside, "ROOT", root), patch.object(outside, "HOME", root), patch.object(outside, "OWN", []):
                self.assertEqual(launch.outside_wrong(row), "")
                launch.seated(row, "P")
                record = registry.loaded(os.path.join(seat, registry.RECORD))
                self.assertEqual(record["title"], "51-ya-count")
                # Its first message names the library to the one AI its lock opens it to.
                for ai, told in (("grok", False), ("codex-1", True)):
                    launch.seated({**row, "ai": ai}, "P")
                    with open(os.path.join(seat, registry.FIRST)) as f:
                        self.assertEqual("library/" in f.read(), told, ai)
                marks = lambda name: subprocess.run(outside.locked(["/bin/sh", "-c", f"echo x >> {missions}/{name}"], "51"),
                                                    capture_output=True).returncode == 0
                self.assertTrue(marks("YA-objectives.md"))
                self.assertFalse(marks("YB-objectives.md"))
                self.assertFalse(marks("YA-count.md"))
                status = {"status": "idle"}
                with patch.object(registry, "entries", lambda: {"51": record}), \
                        patch.object(registry, "claude_records", lambda *a, **k: {record["session_id"]: status}):
                    self.assertEqual(finish.read("51")["kind"], "idle")
                    # Guards: its question to its lead, typed, was refused at a pane I had typed in lately.
                    words = "# Company count asked\n\nOne question stops me.\n\n**Your move**\n\nAnswer: does Claude count?"
                    subprocess.run([sys.executable, os.path.join(HERE, "outside-stop.py"), "codex"], capture_output=True, text=True,
                                   input='{"last_assistant_message": ' + json.dumps(words) + "}",
                                   env={**os.environ, "LAYER_SESSION": "51", "LAYER_ROOT": root})
                    asked = finish.read("51")
                    self.assertEqual((asked["kind"], asked["move"]), ("asking", "Answer: does Claude count?"))
                    with open(os.path.join(seat, "report.md"), "w") as f:
                        f.write("Four.\n")
                    done = finish.read("51")
                    self.assertEqual(done["kind"], "done")
                    self.assertEqual(finish.read("51", done["at"])["kind"], "idle")
                    status["status"] = "busy"
                    self.assertEqual(finish.read("51")["kind"], "working")
                with open(os.path.join(missions, "YA-count.md"), "a") as f:
                    f.write("Then run `/5-coder`, before you write any code.\n")
                # A coding mission goes to Codex alone, which builds in its own copy.
                self.assertEqual(launch.outside_wrong(row), "")
                self.assertIn("codes nothing", launch.outside_wrong({**row, "ai": "grok"}))


class Lead(unittest.TestCase):
    def test_only_a_granted_seat_runs_a_leads_commands_and_no_ai_grants_itself(self):
        # Guards: any outside AI starting sessions past its lock, or one lead typing as another.
        with tempfile.TemporaryDirectory() as top:
            root = os.path.realpath(top)
            grants, home = os.path.join(root, ".claude", "state", "outside-lead"), os.path.join(root, ".claude", "state", "sessions", "07")
            for d in (grants, home, os.path.join(root, "code", "prototypes")):
                os.makedirs(d)
            ran = []
            done = subprocess.CompletedProcess([], 0, stdout="21\n", stderr="")
            launch = ["launch.py", "session", "--work", "A hard knot", "--for", "help", "--account", "2", "--message", "Go."]

            def asks(words: list) -> str:
                letter = os.path.join(home, "message-out-1.json")
                outside.run_for(letter, {"run": words, "stdin": ""}, "07", "sid")
                with open(letter + ".answer") as f:
                    return f.read()
            with patch.object(outside, "ROOT", root), patch.object(outside, "GRANTS", grants), patch.object(outside, "HOME", root), \
                    patch.object(outside, "OWN", []), patch.object(outside.registry, "folder", lambda n: os.path.join(os.path.dirname(home), n)), \
                    patch.object(outside.registry, "entries", lambda: {str(n): {} for n in range(20, 40)}):
                writes = lambda file: subprocess.run(outside.locked(["/bin/sh", "-c", f"echo sid > {file}"], "07"),
                                                     capture_output=True).returncode == 0
                self.assertTrue(writes(os.path.join(home, "x")))
                self.assertFalse(writes(os.path.join(grants, "07")))
                # Granted ahead: the one Codex session of that name takes it, once.
                with contextlib.redirect_stdout(io.StringIO()):
                    outside.grant("Night lead")
                seat = {"number": "09", "title": "09-night-lead", "session_id": "s9", "ai": "codex-1"}
                for other in ({**seat, "title": "09-docs"}, {**seat, "ai": "grok"}):
                    outside.granted_ahead(other)
                    self.assertFalse(outside.leads("09", "s9"))
                outside.granted_ahead(seat)
                self.assertTrue(outside.leads("09", "s9"))
                outside.granted_ahead({**seat, "number": "10", "title": "10-night-lead", "session_id": "s10"})
                self.assertFalse(outside.leads("10", "s10"))
                with patch.object(outside.subprocess, "run", lambda *a, **k: ran.append(a[0]) or done), \
                        patch.object(outside.successor, "taken", lambda n: {"20": {}}):
                    self.assertIn("granted you no lead", asks(launch))
                    with open(os.path.join(grants, "07"), "w") as f:
                        f.write("an-older-session\n")
                    self.assertIn("granted you no lead", asks(launch))
                    with open(os.path.join(grants, "07"), "w") as f:
                        f.write("sid\n")
                    self.assertIn("21", asks(launch))
                    self.assertEqual(len(ran), 1)
                    for bad in (["8-ship.py", "push"], ["launch.py", "page", "07"], [*launch, "--mine", "x"], [*launch, "--min=x"],
                                launch[:4], launch[:6], ["successor.py", "take", "01", "21"], ["successor.py", "close", "20", "--by", "01"],
                                ["successor.py", "close", "20", "--by", "07", "--by", "01"],
                                ["clarify-page.py", "send", "21"], ["panes.py", "say", "--to", "21", "--line", "x"], []):
                        self.assertIn("Refused", asks(bad), bad)
                    self.assertEqual(len(ran), 1)
                    for good in (["successor.py", "close", "20", "--by", "07"], ["clarify-page.py", "send", "20"],
                                 ["panes.py", "say", "--to", "20", "--line", "x"], ["transcript.py", "wait", "20"]):
                        self.assertNotIn("Refused", asks(good), good)
                    with patch.object(outside.successor, "taken", lambda n: {str(n): {} for n in range(20, 20 + outside.MOST)}):
                        self.assertIn("is the most", asks(launch))

    # A ruled flow: 01 and 02 are my advisor's and my behaviour lead's seats, never an AI's I open unnumbered.
    def test_an_ai_i_type_myself_takes_3_with_1_and_2_free(self):
        import launch
        import registry
        with tempfile.TemporaryDirectory() as top:
            def seated(row: dict, pane: str) -> None:
                registry.write_whole(os.path.join(registry.folder(row["n"]), registry.FIRST), "Go.")
            with patch.object(registry, "WORK", top), patch.object(registry, "entries", lambda: {}), \
                    patch.object(registry, "claude_records", lambda *a, **k: {}), \
                    patch.object(launch, "seated", seated), patch.object(launch.panes, "me", lambda: "P"):
                got = outside.by_hand("codex")
        print("an AI typed by hand:", got)
        self.assertEqual(got, "03")


if __name__ == "__main__":
    unittest.main()
