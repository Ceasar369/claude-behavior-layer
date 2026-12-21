#!/usr/bin/env python3
"""Checks fix.py's copy, landing and undo on a made-up project, never this one."""

import contextlib
import importlib.util
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
# The project itself, where a fix's copy holds the layer alone.
PROJECT = re.sub(r"-fix-\d\d$", "", os.path.dirname(os.path.dirname(HERE)))
spec = importlib.util.spec_from_file_location("fix_tool_test", os.path.join(HERE, "fix.py"))
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)

# The made-up project: its layer, then what no copy takes.
LAYER = {".claude/tools/say.py": "print('say')\n", ".claude/hooks/stop.py": "print('stop')\n",
         ".claude/skills/session-launch/SKILL.md": "# Launch\n", ".claude/settings.json": "{}\n",
         "CLAUDE.md": "# The project\n", "knowledge/0010-playbook/thinking/axioms.md": "# Axioms\n"}
OTHER = {".claude/state/sessions/05/record.json": "{}\n", ".claude/worktrees/old/file.txt": "old\n",
         ".claude/tools/__pycache__/say.pyc": "bytes\n", ".claude/.DS_Store": "finder\n",
         "knowledge/0020-area/notes.md": "# Notes\n", "code/app/app.ts": "export {}\n"}
# What a browser test reads beside the layer: the project's .mcp.json, its Playwright pin.
MCP = {".mcp.json": '{"mcpServers": {"playwright": {"args": ["npx @playwright/mcp@0.0.82"]}}}\n'}


class Project(unittest.TestCase):
    """A made-up project, and a session's copy beside it."""

    def setUp(self):
        self.top = tempfile.TemporaryDirectory()
        self.addCleanup(self.top.cleanup)
        self.root = os.path.join(self.top.name, "my-project")
        for rel, text in {**LAYER, **OTHER, **MCP}.items():
            path = os.path.join(self.root, rel)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w") as f:
                f.write(text)
        p = patch.object(tool, "ROOT", self.root)
        p.start()
        self.addCleanup(p.stop)
        self.copy = os.path.join(self.top.name, "my-project-fix-05")

    def fresh(self) -> None:
        """The made-up project and its stand-ins, built again from nothing, inside one test."""
        self.doCleanups()
        self.setUp()

    def run_tool(self, *argv) -> tuple:
        out, err = io.StringIO(), io.StringIO()
        with patch.object(sys, "argv", ["fix.py", *argv]), contextlib.redirect_stdout(out), \
                contextlib.redirect_stderr(err):
            code = tool.main()
        return code, out.getvalue(), err.getvalue()

    def tree(self, root: str) -> dict:
        """Every file under ROOT, by its path from there, with its text."""
        found = {}
        for base, _, names in os.walk(root):
            for n in names:
                with open(os.path.join(base, n)) as f:
                    found[os.path.relpath(os.path.join(base, n), root)] = f.read()
        return found


class FixCopy(Project):
    # Guards: a landing writing over live saved state or code, which no copy may hold; a fix
    # being built in the copy, lost to a second copy over it; a copy ended while it still
    # holds a fix not landed, losing that work.
    def test_a_copy_holds_the_layer_alone_and_is_never_lost_unlanded(self):
        code, out, err = self.run_tool("copy", "05")
        self.assertEqual(code, 0, err)
        got = self.tree(self.copy)
        got.pop(tool.BASE)
        self.assertEqual(got, {**LAYER, **MCP})

        say = os.path.join(self.copy, ".claude/tools/say.py")
        with open(say, "w") as f:
            f.write("print('my fix')\n")
        code, out, err = self.run_tool("copy", "05")
        self.assertEqual((code, out), (1, ""))
        self.assertEqual(err, f"Session 05's copy is already there: {self.copy}. Nothing was copied.\n")
        with open(say) as f:
            self.assertEqual(f.read(), "print('my fix')\n")

        code, out, err = self.run_tool("end", "05")
        self.assertEqual((code, out), (1, ""))
        self.assertEqual(err, "Refused: session 05's copy holds a fix not landed, 1 file. "
                              "Land it first: fix.py land 05. Nothing was removed.\n")
        self.assertTrue(os.path.isfile(say))
        with open(say, "w") as f:
            f.write(LAYER[".claude/tools/say.py"])
        code, out, err = self.run_tool("end", "05")
        self.assertEqual(code, 0, err)
        self.assertFalse(os.path.exists(self.copy))
        self.assertEqual(self.run_tool("end", "05")[2],
                         "Session 05 has no copy. Make it first: fix.py copy 05.\n")

    # Guards: copies set aside as -old and -aside after a refusal said to move them aside.
    def test_a_refresh_brings_the_copy_up_to_date_in_place_and_keeps_the_fix(self):
        self.assertEqual(self.run_tool("copy", "05")[0], 0)
        say, other = ".claude/tools/say.py", sorted(r for r in LAYER if r != ".claude/tools/say.py")[0]
        with open(os.path.join(self.copy, say), "w") as f:
            f.write("print('my fix')\n")
        # Another session lands a change to a file the fix never touched.
        with open(os.path.join(self.root, other), "w") as f:
            f.write("their change\n")
        code, out, err = self.run_tool("refresh", "05")
        self.assertEqual(code, 0, err)
        got = self.tree(self.copy)
        self.assertEqual((got[say], got[other]), ("print('my fix')\n", "their change\n"))
        self.assertEqual(tool.fix("05"), ([say], [], []))
        # A file both changed is named, and taken live only on --take.
        with open(os.path.join(self.root, say), "w") as f:
            f.write("their say\n")
        code, out, err = self.run_tool("refresh", "05")
        self.assertEqual(code, 1)
        self.assertIn(f"--take {say}", err)
        self.assertEqual(self.run_tool("refresh", "05", "--take", say)[0], 0)
        self.assertEqual(self.tree(self.copy)[say], "their say\n")
        self.assertFalse([p for p in os.listdir(self.top.name) if "-old" in p or "-aside" in p])


TOOL_BEFORE = ('import argparse\nap = argparse.ArgumentParser()\nap.add_argument("verb", choices=("say", "list"))\n'
               'ap.add_argument("--line")\nap.add_argument("--to")\n')
TOOL_BESIDE = TOOL_BEFORE + 'ap.add_argument("--words")\n'


class FixLand(Project):
    """A session's fix, built in its copy of the made-up project, then landed."""

    def setUp(self):
        super().setUp()
        self.put(self.root, ".claude/tools/say.py", TOOL_BEFORE)
        self.run_tool("copy", "05")
        self.green = True
        for p in (patch.object(tool, "tested", side_effect=lambda nn, paths: (
                      self.green, ["green .claude/tools/say-test.py · 0 s"] if self.green
                      else ["red   .claude/tools/say-test.py · 0 s"])),
                  patch.object(tool, "running", return_value={})):
            p.start()
            self.addCleanup(p.stop)

    def put(self, root: str, rel: str, text: str) -> None:
        path = os.path.join(root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(text)

    def read(self, root: str, rel: str) -> str:
        with open(os.path.join(root, rel)) as f:
            return f.read()

    def a_fix(self) -> None:
        """One file changed, one added, one removed, in the copy."""
        self.put(self.copy, ".claude/tools/say.py", TOOL_BESIDE)
        self.put(self.copy, ".claude/skills/land/SKILL.md", "# Land\n")
        os.remove(os.path.join(self.copy, ".claude/hooks/stop.py"))

    # Guards: part of a fix silently left out, or a file outside it overwritten or removed;
    # an undo overwriting a change made since the landing.
    def test_land_writes_every_file_of_the_fix_and_no_other(self):
        self.a_fix()
        before = self.tree(self.root)
        code, out, err = self.run_tool("land", "05")
        self.assertEqual(code, 0, err)
        self.assertIn("Session 05's fix successfully landed: 3 files. To take it back: fix.py undo 05.\n", out)
        after = self.tree(self.root)
        after = {r: t for r, t in after.items() if not r.startswith(tool.UNDO)}
        self.assertEqual(after, {**{r: t for r, t in before.items() if r != ".claude/hooks/stop.py"},
                                 ".claude/tools/say.py": TOOL_BESIDE, ".claude/skills/land/SKILL.md": "# Land\n"})
        self.put(self.root, ".claude/tools/say.py", TOOL_BESIDE + "# a later edit\n")
        code, out, err = self.run_tool("undo", "05")
        self.assertEqual((code, out), (1, ""))
        self.assertEqual(err, "Refused: .claude/tools/say.py changed since it landed. Nothing was taken back.\n")

    # Guards: finished work refused for its size, waiting on a number I then raised; growth I never hear of.
    def test_a_fix_of_any_size_lands_saying_its_lines_and_my_words_behind_it(self):
        import registry
        said = os.path.join(self.top.name, "05.jsonl")
        self.put(self.top.name, "05.jsonl", "".join(
            json.dumps({"type": "user", "timestamp": at, "message": {"role": "user", "content": words}}) + "\n"
            for at, words in (("2026-12-16T20:00:00Z", "Build Codex's copy tool."), ("2026-12-16T20:05:00Z", "Keep it small."))))
        # say.py and stop.py hold the rest of the 81,170.
        self.put(self.root, ".claude/lib/big.py", "x = 1\n" * (81170 - TOOL_BEFORE.count("\n") - 1))
        tool.end("05")
        tool.copy("05")
        with patch.object(registry, "entries", return_value={"05": {"transcript": said}}):
            self.put(self.copy, ".claude/tools/say.py", TOOL_BEFORE + "x = 1\n" * 197)
            code, out, err = self.run_tool("land", "05")
            self.assertEqual(code, 0, err)
            self.assertIn("  My tools: 197 lines more, 81,367 in all. My words behind them:\n"
                          "    Build Codex's copy tool.\n    Keep it small.\n", out)
            self.assertNotIn("behaviour lead", out)
            # The next landing names only my words since this one, and says the tools passed 10,000 lines more.
            self.put(self.copy, ".claude/tools/more.py", "x = 1\n" * 10000)
            code, out, err = self.run_tool("land", "05")
            self.assertEqual(code, 0, err)
            self.assertNotIn("Build Codex's copy tool.", out)
            self.assertIn("My tools passed 91,175 lines: tell my behaviour lead", out)

    # Guards: a style fault landed from a copy, then holding a stop; one mended by itself, breaking its file.
    @unittest.skipUnless(os.path.isfile(os.path.join(PROJECT, "node_modules/.bin/biome")), "this project holds no Biome")
    def test_a_style_fault_in_the_copy_never_lands_and_is_never_mended(self):
        for rel in (".claude/hooks/lint-edit.py", ".claude/lib/hook.py"):
            self.put(self.root, rel, self.read(os.path.dirname(os.path.dirname(HERE)), rel))
        os.symlink(os.path.join(PROJECT, "node_modules"), os.path.join(self.root, "node_modules"))
        self.put(self.root, "biome.json", "{}\n")
        tool.end("05")
        tool.copy("05")
        script, red = ".claude/skills/session-launch/passkey.js", "var  a = 1\nif (a == 1) { debugger }\n"
        self.put(self.copy, script, red)
        self.put(self.copy, ".claude/skills/session-launch/fine.js", "export const a = 1;\n")
        code, out, err = self.run_tool("land", "05")
        self.assertEqual((code, out), (1, ""))
        self.assertIn(f"Refused: {script} holds a style fault.", err)
        self.assertNotIn("fine.js holds", err)
        self.assertFalse(os.path.exists(os.path.join(self.root, script)))
        self.assertEqual(self.read(self.copy, script), red)
        self.put(self.copy, script, "export const b = 2;\n")
        code, out, err = self.run_tool("land", "05")
        self.assertEqual(code, 0, err)

    # Guards: a removal reported unlinked after three folders were searched, while
    # walks/walks-standard.md still named the removed file.
    def test_a_removed_name_still_named_refuses_the_landing_but_in_state_or_a_sample(self):
        for argv in (["init", "-q"], ["add", "-A"]):
            subprocess.run(["git", *argv], cwd=self.root, check=True, capture_output=True)
        os.remove(os.path.join(self.copy, ".claude/skills/session-launch/SKILL.md"))
        self.put(self.copy, "CLAUDE.md", "# The project\nRun `/session-launch` to start one.\n")
        self.put(self.root, "code/app/app.ts", "// Read .claude/skills/session-launch/SKILL.md first.\n")
        self.put(self.root, ".claude/state/sessions/05/record.json", '{"read": ".claude/skills/session-launch/SKILL.md"}\n')
        self.put(self.copy, ".claude/tools/say-test.py", "SAMPLE = '/session-launch'\n")
        subprocess.run(["git", "add", "-A"], cwd=self.root, check=True, capture_output=True)
        code, out, err = self.run_tool("land", "05")
        self.assertEqual((code, out), (1, ""))
        removed = ".claude/skills/session-launch/SKILL.md"
        for line in (f"Refused: CLAUDE.md:2 still names {removed}, which the fix removes: "
                     "Run `/session-launch` to start one.",
                     f"Refused: code/app/app.ts:1 still names {removed}, which the fix removes: "
                     "// Read .claude/skills/session-launch/SKILL.md first.",
                     f"  .claude/state/sessions/05/record.json:1 still names {removed}, in saved state, "
                     "never refused.",
                     f"  .claude/tools/say-test.py:1 still names {removed}, a test's sample, never refused."):
            self.assertIn(line + "\n", err)
        self.assertTrue(os.path.isfile(os.path.join(self.root, removed)))

        self.put(self.copy, "CLAUDE.md", "# The project\n")
        self.put(self.root, "code/app/app.ts", "export {}\n")
        code, out, err = self.run_tool("land", "05")
        self.assertEqual(code, 0, err)
        self.assertIn(f"  .claude/tools/say-test.py:1 still names {removed}, a test's sample, never refused.\n", out)
        self.assertFalse(os.path.exists(os.path.join(self.root, removed)))

    # Guards: open_tab() and give_back() deleted from lib/sessions_window.py as unused, while
    # tools/chrome-new-window, a program with no ending, still called them: every session lost my Chrome.
    def test_a_deleted_function_a_program_still_uses_refuses_the_landing(self):
        def shown(at: str, rel: str) -> str:
            return subprocess.run(["git", "show", f"{at}:{rel}"], cwd=PROJECT, check=True,
                                  capture_output=True, text=True).stdout
        lib, door = ".claude/lib/sessions_window.py", ".claude/tools/chrome-new-window"
        self.put(self.root, lib, shown("62c39a080^", lib))
        self.put(self.root, door, shown("62c39a080", door))
        self.put(self.root, ".claude/tools/say.py", TOOL_BEFORE + "def unused():\n    return 1\n")
        self.put(self.root, ".claude/hooks/stop.py", "import say\n# say.unused() went long ago.\n")
        tool.end("05")
        tool.copy("05")
        self.put(self.copy, lib, shown("62c39a080", lib))
        code, out, err = self.run_tool("land", "05")
        self.assertEqual((code, out), (1, ""))
        for name, n, text in (("give_back", 22, "window.give_back(10)"), ("open_tab", 29, "if window.open_tab(profile, page):"),
                              ("give_back", 32, "window.give_back(2)")):
            self.assertIn(f"Refused: {lib} loses {name}, which {door}:{n} still uses: {text}\n", err)
        self.assertNotIn("GIVE_BACK", err)
        self.assertEqual(self.read(self.root, lib), shown("62c39a080^", lib))

        self.put(self.copy, lib, shown("62c39a080^", lib))
        self.put(self.copy, ".claude/tools/say.py", TOOL_BEFORE)
        code, out, err = self.run_tool("land", "05")
        self.assertEqual(code, 0, err)
        self.assertEqual(self.read(self.root, ".claude/tools/say.py"), TOOL_BEFORE)

    # Bug: a deleted function named by a plain word refused its landing on 268 lines, none of them using it.
    def test_only_a_line_reaching_the_deleted_name_through_its_file_is_a_use(self):
        path = 'spec_from_file_location("x", os.path.join(HERE, "bell.py"))'
        for text, found in (
                ("import bell\nbell.once()\n", [2]),
                ("import bell as b\nx = b.once\n", [2]),
                ("from bell import once\n", [1]),
                ("from bell import *\nonce()\n", [2]),
                ("from lib import bell\nbell.once()\n", [2]),
                (f"spec = {path}\nmod = module_from_spec(spec)\nmod.once()\n", [3]),
                ("got = page.tool('bell')\ngot.once()\n", [2]),
                ("page.tool('bell').once()\n", [1]),
                ("import bell\npatch.object(bell, 'once', 1)\n", [2]),
                ("import bell\nfor what, name in ((bell, 'once'), (a, 'b')):\n    patch.object(what, name)\n", [2]),
                ("import bell\ndef run(m):\n    m.once()\nrun(bell)\n", [3]),
                ("def load():\n    import bell\n    return bell\nload().once()\n", [4]),
                ("import bell\nclass T:\n    def setUp(self):\n        self.b = bell\n    def go(self):\n        self.b.once()\n", [6]),
                ("RUN = '''\nimport bell\nbell.once()\n'''\n", [3]),
                # The word alone: a name of its own, another module's, a sentence, a comment.
                ("import bell, wake\nonce = 1\nwake.once()\nprint('told once')\n'''Told once.'''\n# bell.once()\n", []),
                ("import bell\nbell.ring()\nself.once()\npatch.object(wake, 'once')\n", []),
                ("import bell\ngot = bell.next_for(1)\ngot.once()\nap = parser('What bell does')\nap.once()\n", []),
                ("wake.once()\n", [])):
            with self.subTest(text):
                self.assertEqual([i for i, _ in tool.uses(text, "a.py", "bell", {"once"})], found)
        # Shell, JavaScript and a program that cannot be read keep the wide reading.
        for rel, text in (("a.sh", "bell.py once\n"), ("a.js", "run('bell', 'once')\n"), ("a.py", "bell once (\n")):
            self.assertEqual(tool.uses(text, rel, "bell", {"once"}), [(1, "once")], rel)
        # JavaScript reaches a Python file by its path alone: the same two words in a page's script are no use of it.
        self.assertEqual(tool.uses("run('bell', 'once')\n", "a.js", "bell", {"once"}, python=True), [])
        self.assertEqual(tool.uses("run('bell.py', 'once')\n", "a.js", "bell", {"once"}, python=True), [(1, "once")])

    # Guards: a file deleted by hand, fix.py refusing it while a session ran,
    # with no way for the user's lift through it; a lift by anything but the user's words.
    def test_only_my_lift_lands_a_delete_a_running_session_used(self):
        import registry
        said = os.path.join(self.top.name, "05.jsonl")
        self.put(self.top.name, "05.jsonl", "")
        removed = ".claude/skills/session-launch/reset.sql"
        self.put(self.root, removed, "TRUNCATE t;\n")
        for p in (patch.object(tool, "users", return_value={removed: ["01"]}),
                  patch.object(registry, "entries", return_value={"05": {"transcript": said}})):
            p.start()
            self.addCleanup(p.stop)
        tool.end("05")
        tool.copy("05")
        os.remove(os.path.join(self.copy, removed))

        def mine(words: str) -> None:
            with open(said, "a") as f:
                f.write(json.dumps({"type": "user", "message": {"role": "user", "content": words}}) + "\n")
        for words in ("Delete reset.sql now.", "Don't lift the hold on reset.sql.", "I lift the hold on deploy.sql."):
            mine(words)
            code, out, err = self.run_tool("land", "05")
            self.assertEqual((code, out), (1, ""), words)
            self.assertIn(f"Refused: {removed} loses the whole file while session 01 still runs, and used it today. "
                          "Only my words lift it: a message of mine to session 05 saying lift, naming the file, or my yes to your Ruling saying it.\n", err)
            self.assertTrue(os.path.isfile(os.path.join(self.root, removed)))
        mine("I lift the hold: delete `reset.sql` now, while session 01 runs.")
        code, out, err = self.run_tool("land", "05")
        self.assertEqual(code, 0, err)
        self.assertIn(f"  Lifted by my words: {removed} goes while session 01 still runs.\n", out)
        self.assertFalse(os.path.exists(os.path.join(self.root, removed)))

    # Guards: my lift ignored: a lift landed a whole file alone,
    # never a removed command, though the refusal said my words lift it.
    def test_my_lift_lands_a_removed_command_a_running_session_used(self):
        import registry
        said = os.path.join(self.top.name, "05.jsonl")
        self.put(self.top.name, "05.jsonl", "")
        tool_file = ".claude/tools/say.py"
        self.put(self.root, tool_file, "sub.add_parser('old')\nsub.add_parser('keep')\n")
        for p in (patch.object(tool, "users", return_value={tool_file: ["01"]}),
                  patch.object(registry, "entries", return_value={"05": {"transcript": said}})):
            p.start()
            self.addCleanup(p.stop)
        tool.end("05")
        tool.copy("05")
        self.put(self.copy, tool_file, "sub.add_parser('keep')\n")
        code, out, err = self.run_tool("land", "05")
        self.assertEqual((code, out), (1, ""))
        self.assertIn(f"Refused: {tool_file} loses old while session 01 still runs, and used it today. "
                      "Only my words lift it: a message of mine to session 05 saying lift, naming the file, or my yes to your Ruling saying it.\n", err)
        with open(said, "a") as f:
            f.write(json.dumps({"type": "user", "message": {"role": "user", "content": "Lift say.py"}}) + "\n")
        code, out, err = self.run_tool("land", "05")
        self.assertEqual(code, 0, err)
        self.assertIn(f"  Lifted by my words: {tool_file} loses old while session 01 still runs.\n", out)
        self.assertEqual(self.read(self.root, tool_file), "sub.add_parser('keep')\n")

    # Guards: a landing that removes a folder's last file, leaving the empty folder behind.
    def test_a_landing_leaves_no_folder_it_emptied(self):
        self.a_fix()
        code, out, err = self.run_tool("land", "05")
        self.assertEqual(code, 0, err)
        self.assertFalse(os.path.exists(os.path.join(self.root, ".claude/hooks")))
        self.assertTrue(os.path.isdir(os.path.join(self.root, ".claude/skills")))
        code, out, err = self.run_tool("undo", "05")
        self.assertEqual(code, 0, err)
        self.assertEqual(self.read(self.root, ".claude/hooks/stop.py"), LAYER[".claude/hooks/stop.py"])

    # Guards: a landing overwriting a new file another session added under the same name; a fix
    # with red tests landing on the live layer; files landed with no record, so what they replaced is lost.
    def test_a_refused_or_crashed_landing_leaves_or_takes_back_the_live_layer(self):
        self.a_fix()
        self.put(self.root, ".claude/skills/land/SKILL.md", "# Another session's skill\n")
        code, out, err = self.run_tool("land", "05")
        self.assertEqual(code, 1)
        self.assertIn("Refused: the live .claude/skills/land/SKILL.md changed since the copy was made.\n", err)
        self.assertEqual(self.read(self.root, ".claude/skills/land/SKILL.md"), "# Another session's skill\n")

        self.fresh()
        self.a_fix()
        self.green = False
        before = self.tree(self.root)
        code, out, err = self.run_tool("land", "05")
        self.assertEqual((code, out), (1, ""))
        self.assertIn("Refused: the copy's tests are not green.\n", err)
        self.assertEqual(self.tree(self.root), before)

        self.fresh()
        self.a_fix()
        before = self.tree(self.root)
        replace = os.replace

        def crash(src, dst):
            if dst.endswith("SKILL.md"):
                raise OSError("the disk is full")
            replace(src, dst)
        with patch.object(os, "replace", side_effect=crash), self.assertRaises(OSError):
            self.run_tool("land", "05")
        with open(os.path.join(self.root, tool.UNDO, "05", "landing.json")) as f:
            was = json.load(f)
        self.assertEqual((was["changed"], was["added"], was["removed"]),
                         ([".claude/tools/say.py"], [".claude/skills/land/SKILL.md"], [".claude/hooks/stop.py"]))
        # The record is what undo takes back from: every file as it was, no leftover.
        code, out, err = self.run_tool("undo", "05")
        self.assertEqual(code, 0, err)
        self.assertEqual(self.tree(self.root), before)

    def refused_by(self, nn: str, by: str) -> str:
        """What a landing by NN is told when session BY landed its file first."""
        at = os.stat(os.path.join(self.root, tool.UNDO, by, "landing.json")).st_mtime
        return (f"  Session {by} landed it at {time.strftime('%H:%M:%S', time.localtime(at))}. "
                f"Bring your copy up to date in place: fix.py refresh {nn}. Then land.\n")

    def two_fixes(self) -> None:
        """Sessions 05 and 06 each change say.py, from copies made together."""
        self.run_tool("copy", "06")
        self.put(self.copy, ".claude/tools/say.py", TOOL_BESIDE)
        self.put(tool.home("06"), ".claude/tools/say.py", TOOL_BEFORE + "# session 06's line\n")

    # Guards: a landing that wrote over one landed while its tests ran; two
    # landings writing at once, one silently overwriting the other.
    def test_a_landing_never_overwrites_one_landed_beside_it(self):
        self.two_fixes()

        def tested(nn, paths):
            if nn == "06":
                self.assertEqual(self.run_tool("land", "05")[0], 0)
            return True, ["green .claude/tools/say-test.py · 0 s"]
        with patch.object(tool, "tested", side_effect=tested):
            code, out, err = self.run_tool("land", "06")
        self.assertEqual((code, out), (1, ""))
        self.assertIn("Refused: the live .claude/tools/say.py changed since the copy was made.\n"
                      + self.refused_by("06", "05"), err)
        self.assertEqual(self.read(self.root, ".claude/tools/say.py"), TOOL_BESIDE)
        self.assertFalse(os.path.exists(os.path.join(self.root, tool.UNDO, "06")))

        self.fresh()
        self.two_fixes()
        replace, said = os.replace, {}

        def other():
            # Called, never run as main: two threads cannot share one redirected stdout.
            try:
                said["06"] = (0, "\n".join(tool.land("06")))
            except RuntimeError as e:
                said["06"] = (1, str(e))

        def first_write(src, dst):
            # One fix lands while another writes: both passed their checks.
            os.replace = replace
            beside = threading.Thread(target=other)
            beside.start()
            beside.join(0.5)
            replace(src, dst)
            said["beside"] = beside
        with patch.object(os, "replace", side_effect=first_write):
            said["05"] = self.run_tool("land", "05")
        said["beside"].join()
        self.assertEqual(said["05"][0], 0, said["05"][2])
        code, err = said["06"]
        self.assertEqual(code, 1, err)
        self.assertIn("Refused: the live .claude/tools/say.py changed since the copy was made.\n"
                      + self.refused_by("06", "05"), err)
        self.assertEqual(self.read(self.root, ".claude/tools/say.py"), TOOL_BESIDE)


# say.py's own test, in the made-up project: it logs each run, and fails on a broken say.py.
SAY_TEST = """import os, sys
here = os.path.dirname(os.path.abspath(__file__))
with open(os.environ["SAY_RUNS"], "a") as f:
    f.write("run\\n")
sys.exit("broken" in open(os.path.join(here, "say.py")).read())
"""
# links-test.py, in the made-up project: it logs each run, and fails on a broken skill.
LINKS_TEST = """import os, sys
here = os.path.dirname(os.path.abspath(__file__))
with open(os.environ["SAY_RUNS"], "a") as f:
    f.write("links\\n")
sys.exit("broken" in open(os.path.join(here, "..", "skills", "session-launch", "SKILL.md")).read())
"""


# page-speed.py, in the made-up project: it logs each run, and ends as home.js says.
SPEED = """import os, sys
at = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "pages", "scripts", "home.js")
with open(os.environ["SAY_RUNS"], "a") as f:
    f.write("speed\\n")
sys.exit({"slow": 1, "heavy": 2}.get(open(at).read() if os.path.exists(at) else "", 0))
"""


class FixGreen(Project):
    """check and land in a copy, its tests run by this project's real tool-tests.py."""

    def setUp(self):
        super().setUp()
        with open(os.path.join(HERE, "tool-tests.py")) as f:
            runner = f.read()
        for rel, text in ((".claude/tools/tool-tests.py", runner), (".claude/tools/say-test.py", SAY_TEST)):
            with open(os.path.join(self.root, rel), "w") as f:
                f.write(text)
        self.runs = os.path.join(self.top.name, "runs")
        # A turn of its own: this test file already holds the Mac's.
        for p in (patch.dict(os.environ, {"SAY_RUNS": self.runs,
                                          "TOOL_TESTS_TURN": os.path.join(self.top.name, "turn")}),
                  patch.object(tool, "running", return_value={})):
            p.start()
            self.addCleanup(p.stop)
        self.run_tool("copy", "05")

    def write(self, rel: str, text: str) -> None:
        with open(os.path.join(self.copy, rel), "w") as f:
            f.write(text)

    def ran(self) -> int:
        with open(self.runs) as f:
            return len(f.readlines())

    # Guards: a changed file's test skipped on an old green, so a broken fix lands unseen.
    def test_a_test_runs_again_only_once_a_file_it_covers_changed(self):
        self.write(".claude/tools/say.py", "print('said')\n")
        self.run_tool("check", "05")
        self.assertEqual(self.ran(), 1)
        self.write(".claude/tools/say-test.py", SAY_TEST + "# a line\n")
        self.run_tool("check", "05")
        self.assertEqual(self.ran(), 2, "its own file changed")
        code, out, err = self.run_tool("check", "05")
        self.assertEqual(self.ran(), 2, "nothing changed since its green")
        self.assertIn("Nothing refuses it.", out)
        self.write(".claude/tools/say.py", "print('broken')\n")
        code, out, err = self.run_tool("land", "05")
        self.assertEqual((code, self.ran()), (1, 3), out + err)
        self.assertIn("Refused: the copy's tests are not green.\n", err)
        code, out, err = self.run_tool("land", "05")
        self.assertEqual((code, self.ran()), (1, 4), "a red is no green")

    # Guards: a skill naming a protocol gone, or a protocol naming a skill that never reaches
    # it, landing unseen: no Python file changed, so no test ran.
    def test_a_changed_skill_runs_the_links_test(self):
        self.write(".claude/tools/links-test.py", LINKS_TEST)
        self.run_tool("check", "05")
        self.assertEqual(self.ran(), 1)
        self.write(".claude/skills/session-launch/SKILL.md", "# Launch\nbroken\n")
        code, out, err = self.run_tool("land", "05")
        self.assertEqual((code, self.ran()), (1, 2), out + err)
        self.assertIn("Refused: the copy's tests are not green.\n", err)

    # Guards: the Prototype tab taking 27.8 seconds, its
    # page changes landed with no check opening it.
    def test_a_slow_page_never_lands_and_a_heavier_one_waits_for_my_lift(self):
        os.makedirs(os.path.join(self.copy, ".claude", "pages", "scripts"))
        self.write(".claude/tools/say.py", "print('said')\n")
        self.write(".claude/tools/page-speed.py", SPEED)
        self.run_tool("check", "05")
        timed = self.ran()
        self.write(".claude/pages/scripts/home.js", "slow")
        code, out, err = self.run_tool("land", "05")
        self.assertEqual((code, self.ran()), (1, timed + 1), out + err)
        self.assertIn("Refused: a page fails to draw, is slow under load, or could not be timed.\n", err)
        # Another session's landing meanwhile is in the copy before its pages are weighed against the live ones.
        skill = os.path.join(".claude", "skills", "session-launch", "SKILL.md")
        with open(os.path.join(self.root, skill), "w") as f:
            f.write("# Launch, landed by another session\n")
        self.write(".claude/pages/scripts/home.js", "heavy")
        code, out, err = self.run_tool("land", "05")
        self.assertEqual(code, 1, out + err)
        self.assertIn("Refused: a page grew heavier.", err)
        with open(os.path.join(self.copy, skill)) as f:
            self.assertIn("landed by another session", f.read())
        with patch.object(tool, "lifted", lambda nn, rel: rel.endswith("home.js")):
            code, out, err = self.run_tool("check", "05")
        self.assertIn("Nothing refuses it.", out)
        was = self.ran()
        self.write(".claude/tools/say.py", "print('said again')\n")
        code, out, err = self.run_tool("land", "05")
        self.assertEqual((code, self.ran()), (0, was + 1), "only say.py's own test ran" + out + err)


if __name__ == "__main__":
    unittest.main()
