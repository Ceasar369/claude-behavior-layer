#!/usr/bin/env python3
"""Check each guarding hook here still refuses a real-shaped event, and a sent wave never folded is still named."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

CLAUDE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

BROKEN = {
    "empty": "",
    "invalid json": "{not json",
    "no fields": "{}",
    "null": "null",
    "list": "[]",
    "string": '"x"',
    "number": "42",
    "every field null": json.dumps({
        "tool_input": None, "prompt": None, "session_id": None, "transcript_path": None,
        "last_assistant_message": None, "tool_response": None, "tool_name": None,
        "hook_event_name": None, "trigger": None, "source": None, "agent_id": None}),
}

TREE = tempfile.mkdtemp(prefix="hooks-test-")
SESSION = "sid-77"


def setUpModule():
    """The hooks, their lib and pages, copied into a made-up project, so no hook reads or writes real state."""
    os.makedirs(os.path.join(TREE, ".claude"))
    for part in ("hooks", "lib", "pages"):
        shutil.copytree(os.path.join(CLAUDE, part), os.path.join(TREE, ".claude", part),
                        ignore=shutil.ignore_patterns("__pycache__", "node_modules"))
    shutil.copy(os.path.join(CLAUDE, "project.json"), os.path.join(TREE, ".claude", "project.json"))
    os.makedirs(os.path.join(TREE, "home"))
    folder = os.path.join(TREE, ".claude", "state", "sessions", "77")
    os.makedirs(os.path.join(folder, "waves"))
    with open(os.path.join(folder, "record.json"), "w") as f:
        json.dump({"number": "77", "session_id": SESSION}, f)
    with open(os.path.join(folder, "waves", "wave-1.md"), "w") as f:
        f.write("# Wave 1\nsent: yes\n\n## 1 · An item\nquestion: Which?\n")


def tearDownModule():
    shutil.rmtree(TREE, ignore_errors=True)


def run(hook: str, raw: str) -> subprocess.CompletedProcess:
    base = {k: v for k, v in os.environ.items() if not k.startswith("CLAUDE")}
    base.update(HOME=os.path.join(TREE, "home"), CLAUDE_PROJECT_DIR=TREE)
    return subprocess.run([sys.executable, os.path.join(TREE, ".claude", "hooks", hook)], input=raw,
                          capture_output=True, text=True, env=base, cwd=TREE, timeout=60)


def refuses(r: subprocess.CompletedProcess) -> bool:
    if not r.stdout.strip():
        return False
    out = json.loads(r.stdout)
    return out.get("decision") == "block" or \
        (out.get("hookSpecificOutput") or {}).get("permissionDecision") == "deny"


def transcript(name: str, turns: list, tokens: int = 0) -> str:
    path = os.path.join(TREE, name)
    with open(path, "w") as f:
        for role, text in turns:
            d = {"type": role, "message": {"content": text if role == "user" else [{"type": "text", "text": text}]}}
            if role == "assistant" and tokens:
                d["message"]["usage"] = {"input_tokens": tokens}
            f.write(json.dumps(d) + "\n")
    return path


class Guard(unittest.TestCase):
    def ask(self, command: str) -> subprocess.CompletedProcess:
        event = {"hook_event_name": "PreToolUse", "tool_name": "Bash", "session_id": "made-up-id",
                 "cwd": TREE, "tool_input": {"command": command}}
        return run("guard.py", json.dumps(event))

    # Guards: a command that loses work or ends another session's programs no longer being refused.
    def test_refused_commands(self):
        for command in ("git reset --hard", "pkill python", "git checkout main", "killall node"):
            with self.subTest(command=command):
                self.assertTrue(refuses(self.ask(command)))

    # Guards: a test file started outside its turn, running beside others and freezing the Mac.
    def test_a_test_file_started_by_itself_is_refused(self):
        """It takes no turn. Through tool-tests.py run it takes one, and a read of it starts nothing."""
        for command in ("python3 .claude/tools/clarify-page-test.py",
                        "python3 .claude/hooks/close-session-test.py -v 2>&1 | tail -3",
                        "cd .claude/tools && taskpolicy -c utility python3 -u clarify-page-test.py Browser",
                        f"{TREE}/.claude/tools/clarify-page-test.py",
                        "for i in 1 2 3; do python3 .claude/tools/drive-test.py; done"):
            with self.subTest(command=command):
                r = self.ask(command)
                self.assertTrue(refuses(r), r.stdout + r.stderr[-300:])
                self.assertIn("tool-tests.py run", r.stdout)
        for command in ("python3 .claude/tools/tool-tests.py run .claude/tools/clarify-page-test.py",
                        "python3 .claude/tools/tool-tests.py run .claude/tools/tool-tests-test.py",
                        "grep -n waitForFunction .claude/tools/clarify-page-test.py",
                        "cd /tmp/made-up && python3 .claude/tools/thing-test.py",
                        "python3 -c 'print(1)' .claude/tools/clarify-page-test.py"):
            with self.subTest(command=command):
                self.assertFalse(refuses(self.ask(command)))

    # Guards: the guard letting every refused command through, silently, once its reader fails.
    def test_a_refusal_survives_the_reader_failing(self):
        """The reader raising inside judge must not let a refused command through."""
        code = (
            "import importlib.util, io, json, sys\n"
            f"sys.path.insert(0, {os.path.join(TREE, '.claude', 'lib')!r})\n"
            f"spec = importlib.util.spec_from_file_location('guard', {os.path.join(TREE, '.claude', 'hooks', 'guard.py')!r})\n"
            "g = importlib.util.module_from_spec(spec); spec.loader.exec_module(g)\n"
            "def boom(*a, **k): raise RuntimeError('reader broke')\n"
            "g.judge = boom\n"
            "sys.stdin = io.StringIO(json.dumps({'session_id': 's', 'cwd': '/tmp', "
            "'tool_input': {'command': sys.argv[1]}}))\n"
            "g.main()\n")
        for command in ("pkill python", "git reset --hard", "kill 12345", "fuser -k 6200/tcp"):
            with self.subTest(command=command):
                r = subprocess.run([sys.executable, "-c", code, command], capture_output=True, text=True,
                                   env={"HOME": os.path.join(TREE, "home"), "PATH": os.environ["PATH"]}, timeout=60)
                self.assertTrue(refuses(r), r.stdout + r.stderr[-300:])


class Realistic(unittest.TestCase):
    """Real-shaped events, and the decision each hook must give."""

    # Guards: one session reaching another by SendMessage, which I never see.
    def test_mailbox_refuses_sendmessage(self):
        r = run("mailbox.py", json.dumps({"hook_event_name": "PreToolUse", "tool_name": "SendMessage",
                                          "tool_input": {"to": "x", "message": "y"}}))
        self.assertTrue(refuses(r))

    # Guards: a file sent out through SendUserFile, which every session is refused.
    def test_send_file_refuses_its_own_tool_alone(self):
        r = run("send-file.py", json.dumps({"hook_event_name": "PreToolUse", "tool_name": "SendUserFile",
                                            "tool_input": {"path": "x.png"}}))
        self.assertTrue(refuses(r))
        self.assertIn("SendUserFile is never used", r.stdout)
        for raw in [json.dumps({"hook_event_name": "PreToolUse", "tool_name": "Read",
                                "tool_input": {"file_path": "x"}}), *BROKEN.values()]:
            with self.subTest(event=raw):
                r = run("send-file.py", raw)
                self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "", ""))

    def edit(self, path: str, tool: str = "Edit", session: str = SESSION, cwd: str = "") -> subprocess.CompletedProcess:
        key = "notebook_path" if tool == "NotebookEdit" else "file_path"
        return run("live-layer.py", json.dumps({"hook_event_name": "PreToolUse", "tool_name": tool, "cwd": cwd or TREE,
                                                "session_id": session, "tool_input": {key: path}}))

    # Guards: an edit of a live layer file, met by every running session at once.
    def test_live_layer_refuses_an_edit_of_a_live_layer_file(self):
        copy = TREE + "-fix-77"
        for tool, path in (("Edit", os.path.join(TREE, ".claude", "tools", "say.py")),
                           ("Write", os.path.join(TREE, ".claude", "skills", "new", "SKILL.md")),
                           ("NotebookEdit", os.path.join(TREE, ".claude", "lib", "book.ipynb")),
                           ("Edit", os.path.join(TREE, "CLAUDE.md")),
                           ("Edit", os.path.join(TREE, "knowledge", "0010-playbook", "thinking", "axioms.md")),
                           ("Edit", ".claude/hooks/guard.py")):
            with self.subTest(tool=tool, path=path):
                r = self.edit(path, tool)
                self.assertTrue(refuses(r), r.stdout)
                rel = os.path.relpath(os.path.join(TREE, path), TREE)
                said = json.loads(r.stdout)["hookSpecificOutput"]["permissionDecisionReason"]
                self.assertEqual(said, f"Refused: {rel} is a live layer file. Every running session would meet this "
                                       f"edit at its next call. Edit it in your copy: {os.path.join(copy, rel)}. No copy "
                                       "yet: python3 .claude/tools/fix.py copy 77. Then fix.py check 77. Nothing refuses it → "
                                       "fix.py land 77, at once.")
        # A session holding no number is named none.
        r = self.edit(os.path.join(TREE, "CLAUDE.md"), session="sid-unknown")
        self.assertTrue(refuses(r))
        self.assertIn("python3 .claude/tools/fix.py copy NN.", r.stdout)

    # Guards: an early automatic compaction cutting a session's conversation, unasked.
    def test_early_compaction(self):
        early = transcript("early.jsonl", [("user", "hi"), ("assistant", "hello")], tokens=1000)
        late = transcript("late.jsonl", [("user", "hi"), ("assistant", "hello")], tokens=190000)
        event = {"hook_event_name": "PreCompact", "trigger": "auto"}
        self.assertTrue(refuses(run("early-compaction.py", json.dumps({**event, "transcript_path": early}))))
        self.assertFalse(refuses(run("early-compaction.py", json.dumps({**event, "transcript_path": late}))))
        self.assertFalse(refuses(run("early-compaction.py", json.dumps({**event, "transcript_path": "/nowhere"}))))
        self.assertFalse(refuses(run("early-compaction.py", json.dumps({**event, "trigger": "manual",
                                                                       "transcript_path": early}))))

    # Guards: a walker running its own script in a page, free to read cookies or change what it walks.
    def test_walker_scripts_holds_a_walker_to_walk_drives_scripts(self):
        # A made-up walk-drive, naming one script.
        named = "() => { window.fetch = window.__realFetch; }"
        skills = os.path.join(TREE, ".claude", "skills")
        os.makedirs(os.path.join(skills, "walk-drive"))
        self.addCleanup(shutil.rmtree, skills)
        with open(os.path.join(skills, "walk-drive", "SKILL.md"), "w") as f:
            f.write(f"Back online:\n\n```js\n{named}\n```\n")

        def evaluate(script: str) -> subprocess.CompletedProcess:
            return run("walker-scripts.py", json.dumps({
                "hook_event_name": "PreToolUse", "tool_name": "mcp__playwright__browser_evaluate",
                "session_id": SESSION, "tool_input": {"function": script}}))

        # A session that walks nothing runs any script.
        self.assertFalse(refuses(evaluate("() => 1")))
        walk = os.path.join(TREE, ".claude", "state", "sessions", "77", "walk.json")
        with open(walk, "w") as f:
            f.write("{}")
        self.addCleanup(os.remove, walk)
        self.assertTrue(refuses(evaluate("() => document.cookie")))
        r = evaluate(named)
        self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "", ""))

    # Guards: a wave I sent and no session folded, my answers lost unseen.
    def test_wave_open_names_a_wave_sent_and_never_folded(self):
        r = run("wave-open.py", json.dumps({"hook_event_name": "UserPromptSubmit", "prompt": "ok",
                                            "session_id": SESSION}))
        self.assertEqual(r.returncode, 0)
        self.assertIn("Wave 1 was sent", json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"])
        self.assertEqual(run("wave-open.py", json.dumps({"prompt": "ok", "session_id": "other"})).stdout.strip(), "")

    WAVE = "python3 .claude/tools/clarify-page.py wave 78 <<'EOF'\n## Yes. A rule.\nEOF"

    def working(self, records: list, call: str = "Read", command: str = ""):
        """A made-up session 78, its wave 1 open on my page: the hook's answer to its next call."""
        folder = os.path.join(TREE, ".claude", "state", "sessions", "78")
        os.makedirs(os.path.join(folder, "waves"), exist_ok=True)
        with open(os.path.join(folder, "record.json"), "w") as f:
            json.dump({"number": "78", "session_id": "sid-78"}, f)
        with open(os.path.join(folder, "waves", "wave-1.md"), "w") as f:
            f.write("# Wave 1\nsent: \n\n## 1 · Yes. A rule.\nquestion: Which?\n")
        path = os.path.join(TREE, "working.jsonl")
        with open(path, "w") as f:
            for kind, said in records:
                if kind == "bash":
                    d = {"type": "assistant", "message": {"content": [
                        {"type": "tool_use", "name": "Bash", "input": {"command": said}}]}}
                elif kind == "notice":
                    d = {"type": "user", "origin": {"kind": "task-notification"}, "message": {"content": said}}
                else:
                    d = {"type": kind, "message": {"content": said if kind == "user" else [{"type": "text", "text": said}]}}
                f.write(json.dumps(d) + "\n")
        event = {"hook_event_name": "PreToolUse", "session_id": "sid-78", "transcript_path": path,
                 "tool_name": call, "tool_input": {"command": command} if command else {"file_path": "x"}}
        return run("wave-written.py", json.dumps(event))

    # Guards: a session building on items still waiting for my ruling, in the turn that asked them.
    def test_wave_written_refuses_work_after_the_wave_in_its_turn(self):
        r = self.working([("user", "Lock it in, then build it."), ("bash", self.WAVE),
                          ("assistant", "Five rules wait on my page. Building meanwhile.")], call="Skill")
        self.assertTrue(refuses(r), r.stdout + r.stderr)
        self.assertIn("wave 1 is on my page", r.stdout)
        self.assertTrue(refuses(self.working([("user", "go"), ("bash", self.WAVE)], call="Bash",
                                             command="python3 .claude/tools/tool-tests.py run x")))
        # A task's notice is no message of mine.
        r = self.working([("user", "go"), ("bash", self.WAVE), ("notice", "<task-notification>done</task-notification>")])
        self.assertTrue(refuses(r), r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
