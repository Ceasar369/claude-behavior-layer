#!/usr/bin/env python3
"""claude-fence-test.py — proves no session starts Claude programs that multiply: hooks/guard.py refuses the start, tools/memory-guard.py ends the strays.

Nothing here starts claude. The guard judges text, and the memory guard a
made-up process table, its signals kept, never sent.

  python3 .claude/tools/claude-fence-test.py
"""

import importlib.util
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
GUARD = os.path.join(ROOT, ".claude", "hooks", "guard.py")
sys.path.insert(0, os.path.join(ROOT, ".claude", "lib"))

spec = importlib.util.spec_from_file_location("memory_guard", os.path.join(HERE, "memory-guard.py"))
mg = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mg)

# Session 07's Bash call at 12:04, word for word but its prompt shortened.
SESSION_07 = """cd /tmp && python3 - <<'EOF'
import subprocess,time
prompt="You check one reply for an owner who wants only new facts."
for i in range(3):
    t=time.time()
    r=subprocess.run(["claude","-p","--model","haiku",prompt],capture_output=True,text=True,timeout=120)
    print(f"run {i+1}: {time.time()-t:.1f}s ->", r.stdout.strip())
EOF"""


def guard(command: str) -> str:
    """The guard's refusal for one Bash call, or "" when it runs."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("CLAUDE")}
    env["CLAUDE_PROJECT_DIR"] = ROOT
    event = {"hook_event_name": "PreToolUse", "tool_name": "Bash", "session_id": "made-up-fence-test",
             "cwd": ROOT, "tool_input": {"command": command}}
    r = subprocess.run([sys.executable, GUARD], input=json.dumps(event), capture_output=True, text=True,
                       env=env, cwd=ROOT, timeout=60)
    assert "Traceback" not in r.stderr, r.stderr[-500:]
    if not r.stdout.strip():
        return ""
    out = json.loads(r.stdout)
    deny = (out.get("hookSpecificOutput") or {}).get("permissionDecision") == "deny"
    return (out.get("reason") or (out.get("hookSpecificOutput") or {}).get("permissionDecisionReason") or "x") \
        if deny or out.get("decision") == "block" else ""


class GuardRefusesTheStart(unittest.TestCase):
    # Guards: a session starting Claude programs that multiply until the Mac freezes.
    def test_a_bash_call_starting_claude_p_is_refused(self):
        for command in ("claude -p --model haiku 'judge this'", "cd /tmp && claude --print hi",
                        SESSION_07,
                        "python3 -c 'import subprocess; subprocess.run([\"claude\", \"-p\", \"x\"])'",
                        "node -e 'require(\"child_process\").execSync(\"claude -p hi\")'",
                        "python3 <<EOF\nimport os\nos.system('claude --print hello')\nEOF"):
            with self.subTest(command=command[:60]):
                self.assertTrue(guard(command), command)
        print("refused: session 07's Bash call starting claude -p, and five like it")


VERSION = "/Users/me/.local/share/claude/versions/2.1.330"


def row(ppid: int, name: str, path: str, start: int) -> tuple:
    return (ppid, os.getuid(), name, 300 * 2**20, path, start, 0, 0)


def table(strays: int) -> tuple:
    """A pane's session 102, my jury's headless claude, Claude Code's own
    direct child, and a chain of `strays` copies, each started by the last
    one's python. Every copy inherited a mark from the one above. Returns
    the table and every environment."""
    t = {1: row(0, "launchd", "/sbin/launchd", 1), 100: row(1, "login", "/usr/bin/login", 2),
         101: row(100, "zsh", "/bin/zsh", 3), 102: row(101, "2.1.330", VERSION, 4),
         110: row(102, "bash", "/bin/bash", 5), 111: row(110, "Python", "/opt/python3", 6),
         112: row(111, "2.1.330", VERSION, 7), 113: row(102, "2.1.330", VERSION, 8)}
    env = {112: {"FENCED_BY": "111"}}
    above, start = 102, 10
    for i in range(strays):
        sh, py, cl = 200 + 3 * i, 201 + 3 * i, 202 + 3 * i
        t[sh] = row(above, "bash", "/bin/bash", start)
        t[py] = row(sh, "Python", "/opt/python3", start + 1)
        t[cl] = row(py, "2.1.330", VERSION, start + 2)
        env[cl] = {"FENCED_BY": "111"}
        above, start = cl, start + 3
    return t, env


class MemoryGuardEndsTheStrays(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp(prefix="claude-fence-test-")

    def tearDown(self):
        shutil.rmtree(self.folder, ignore_errors=True)

    def fenced(self, n: int) -> list:
        g = mg.Guard(2.0, False, mg.Store(self.folder))
        t, env = table(n)
        g.last = {"table": t}
        sent = []
        g.sig = lambda pid, sig, start: sent.append((pid, sig)) or True
        real = mg.environment
        mg.environment = lambda p: ([], env.get(p, {}))
        try:
            g.fence(100.0)
        finally:
            mg.environment = real
        return sent

    # Guards: stray Claude programs left to freeze the Mac, or a real session ended with them.
    def test_the_guard_stops_stray_claude_programs_past_its_cap(self):
        self.assertEqual(self.fenced(mg.STRAYS), [], "at the cap, nothing is ended")
        sent = self.fenced(mg.STRAYS + 1)
        killed = {p for p, s in sent if s == signal.SIGKILL}
        chain = {202 + 3 * i for i in range(mg.STRAYS + 1)}
        self.assertTrue(chain <= killed, killed)
        self.assertTrue(killed.isdisjoint({102, 112, 113, 110, 111}), "a session, my jury's claude and its own child live")
        self.assertEqual([s for _, s in sent[:len(sent) // 2]], [signal.SIGSTOP] * (len(sent) // 2), "frozen first")
        with open(os.path.join(self.folder, "findings.json")) as f:
            self.assertIn("ended stray Claude programs", json.dumps(json.load(f)))
        print(f"ended: {len(chain)} stray Claude programs past the cap of {mg.STRAYS}; session, jury and its child kept")


class MyToolsCarryTheMark(unittest.TestCase):
    # Guards: a Claude my tools start gaining tools, or losing its fence mark, with nothing saying so.
    def test_each_tool_that_starts_claude_marks_it_and_feeds_it_no_stdin(self):
        for path, must in ((os.path.join(HERE, "jury.py"), ("fence.marked(", "stdin=subprocess.DEVNULL")),
                           (os.path.join(HERE, "test-chat.py"), ("env=fence.marked()", "stdin=subprocess.PIPE", '"--tools", ""')),
                           (os.path.join(ROOT, ".claude", "lib", "finish.py"),
                            ("env=fence.marked(env)", "stdin=subprocess.DEVNULL", '"--tools", ""'))):
            with open(path) as f:
                text = f.read()
            for m in must:
                with self.subTest(tool=os.path.basename(path), needs=m):
                    self.assertIn(m, text)


if __name__ == "__main__":
    unittest.main(verbosity=2)
