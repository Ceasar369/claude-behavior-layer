#!/usr/bin/env python3
"""Check hooks/layer-writes.py holds a turn that wrote a live layer file no fix landed."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

CLAUDE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PARENT = tempfile.mkdtemp(prefix="layer-writes-test-")
TREE = os.path.join(PARENT, "project")
SESSION = "sid-77"
SKILL = os.path.join(".claude", "skills", "some-skill", "SKILL.md")
PLAYBOOK = os.path.join("knowledge", "0010-playbook", "some-page.md")


def setUpModule():
    """The hooks and their lib, copied into a made-up project holding two layer files and session 77."""
    os.makedirs(os.path.join(TREE, ".claude"))
    for part in ("hooks", "lib"):
        shutil.copytree(os.path.join(CLAUDE, part), os.path.join(TREE, ".claude", part),
                        ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copy(os.path.join(CLAUDE, "project.json"), os.path.join(TREE, ".claude", "project.json"))
    os.makedirs(os.path.join(TREE, "home"))
    folder = os.path.join(TREE, ".claude", "state", "sessions", "77")
    os.makedirs(folder)
    with open(os.path.join(folder, "record.json"), "w") as f:
        json.dump({"number": "77", "session_id": SESSION}, f)


def tearDownModule():
    shutil.rmtree(PARENT, ignore_errors=True)


def run(event: dict) -> subprocess.CompletedProcess:
    env = {k: v for k, v in os.environ.items() if not k.startswith("CLAUDE")}
    env.update(HOME=os.path.join(TREE, "home"), CLAUDE_PROJECT_DIR=TREE)
    return subprocess.run([sys.executable, os.path.join(TREE, ".claude", "hooks", "layer-writes.py")],
                          input=json.dumps(event), capture_output=True, text=True, env=env, cwd=TREE, timeout=60)


def write(rel: str, text: str) -> None:
    """A file written as a shell would, dated a second after now, so it reads as this turn's."""
    path = os.path.join(TREE, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)
    later = time.time() + 1
    os.utime(path, (later, later))


def prompt() -> subprocess.CompletedProcess:
    return run({"hook_event_name": "UserPromptSubmit", "session_id": SESSION, "prompt": "go"})


def stop() -> dict:
    r = run({"hook_event_name": "Stop", "session_id": SESSION})
    assert "Traceback" not in r.stderr, r.stderr
    return json.loads(r.stdout) if r.stdout.strip() else {}


class LayerWrites(unittest.TestCase):
    def setUp(self):
        for rel in (SKILL, PLAYBOOK):
            p = os.path.join(TREE, rel)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w") as f:
                f.write("before\n")
            os.utime(p, (time.time() - 60, time.time() - 60))

    # Guards: a shell write to a live layer file passing unseen, past the guard that only sees edit tools.
    def test_a_shell_write_to_a_layer_file_holds_the_turn_naming_it(self):
        prompt()
        write(SKILL, "after\n")
        out = stop()
        self.assertEqual(out.get("decision"), "block")
        self.assertIn(f"1 live layer file changed, landed by no fix: {SKILL}.", out["reason"])
        self.assertIn("python3 .claude/tools/fix.py copy 77", out["reason"])
        # Two files are both named.
        write(PLAYBOOK, "after\n")
        out = stop()
        self.assertIn(f"2 live layer files changed, landed by no fix: {SKILL}, {PLAYBOOK}.", out["reason"])


if __name__ == "__main__":
    unittest.main()
