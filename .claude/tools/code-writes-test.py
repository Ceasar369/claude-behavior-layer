#!/usr/bin/env python3
"""Check hooks/code-writes.py refuses a shell command writing a code file in this project, and passes every other."""

import contextlib
import importlib.util
import io
import json
import os
import unittest
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
SPEC = importlib.util.spec_from_file_location("code_writes", os.path.join(os.path.dirname(HERE), "hooks", "code-writes.py"))
HOOK = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(HOOK)

ROOT = "/srv/App"
# A real call, cut to its writing lines.
STUDIO = ('cd /srv/App-fix-05; python3 - <<\'EOF\'\n'
          'p=".claude/pages/scripts/studio.js"\ns=open(p).read()\ns=s.replace("a","b")\n'
          'open(p,"w").write(s)\nEOF')
# A real call: a loop over a table of files, its path a name never set.
LOOP = ('cd /srv/App-fix-02/.claude && python3 - <<\'EOF\'\n'
        'edits = {"lib/successor.py": [("a", "b")]}\nfor path, pairs in edits.items():\n'
        '    s = open(path).read()\n    open(path, "w").write(s)\nEOF')


def call(command: str) -> str:
    """A Bash call from the project's folder, as the hook answers it: its refusal, or "" when it passes."""
    event = json.dumps({"session_id": "me", "cwd": ROOT, "tool_name": "Bash", "tool_input": {"command": command}})
    out = io.StringIO()
    with contextlib.redirect_stdout(out), patch("sys.stdin", io.StringIO(event)), \
            patch.dict(os.environ, {"CLAUDE_PROJECT_DIR": ROOT}), patch("os.path.realpath", lambda p: os.path.normpath(p)):
        try:
            HOOK.main()
        except SystemExit:
            pass
    said = out.getvalue()
    return json.loads(said)["hookSpecificOutput"]["permissionDecisionReason"] if said else ""


class CodeWrites(unittest.TestCase):
    def test_refuses_each_shell_write_of_code(self):
        for command in (
                STUDIO,
                "sed -i '' 's/a/b/' code/api/src/fund.ts",
                "perl -pi -e 's/a/b/' .claude/hooks/guard.py",
                "cat > code/prototypes/src/routes/x/g1/v1.tsx <<'EOF'\nexport {}\nEOF",
                "echo 'x' >> .claude/pages/styles/prototype.css",
                "printf x | tee .claude/lib/hook.py",
                "python3 -c \"from pathlib import Path; Path('code/a.py').write_text('x')\"",
                "node -e \"require('fs').writeFileSync('code/a.js', 'x')\"",
                LOOP,
        ):
            with self.subTest(command=command[:40]):
                self.assertIn("Refused", call(command))

    def test_passes_reads_copies_and_writes_outside(self):
        for command in (
                "grep -n show .claude/pages/scripts/studio.js 2>/dev/null",
                "python3 - <<'EOF'\nfor l in open('.claude/pages/scripts/studio.js'): print(l)\nEOF",
                "cp code/a.ts code/b.ts && mv code/b.ts code/c.ts",
                "echo x > /tmp/scratch.py",
                "cd /tmp && echo x > a.py",
                "npx @biomejs/biome check --write code/a.ts",
                "python3 .claude/tools/clarify-page.py wave 05 > .claude/state/out.json",
                "python3 - <<'EOF'\nopen('.claude/state/sessions/05/run.js','w').write('x')\nEOF",
                "python3 - <<'EOF'\np='notes.json'\nopen(p,'w').write(open('code/a.js').read())\nEOF",
        ):
            with self.subTest(command=command[:40]):
                self.assertEqual("", call(command))


if __name__ == "__main__":
    unittest.main()
