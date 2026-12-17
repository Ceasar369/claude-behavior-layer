#!/usr/bin/env python3
"""Check hooks/words-added.py counts a code comment as a document."""

import json
import os
import subprocess
import sys
import unittest

CLAUDE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOOK = os.path.join(CLAUDE, "hooks", "words-added.py")
ROOT = os.path.dirname(CLAUDE)
sys.path.insert(0, os.path.join(CLAUDE, "hooks"))
words_added = __import__("words-added")


def said(path: str, lines: list = None, content: str = None) -> str:
    """What the hook says after an Edit of PATH with hunk LINES, or a Write of CONTENT."""
    response = ({"type": "create", "content": content} if content is not None
                else {"type": "update", "structuredPatch": [{"lines": lines}]})
    event = {"tool_name": "Edit" if content is None else "Write",
             "tool_input": {"file_path": os.path.join(ROOT, path)}, "tool_response": response}
    got = subprocess.run([sys.executable, HOOK], input=json.dumps(event), capture_output=True, text=True, timeout=30)
    return json.loads(got.stdout)["hookSpecificOutput"]["additionalContext"] if got.stdout.strip() else ""


class WordsAdded(unittest.TestCase):
    # Guards: item 92: thinking.md counts a code comment as a document, and the hook never read one.
    def test_a_code_comment_counts_and_code_alone_stays_silent(self):
        got = said("code/x/list.ts", [" export function first(xs) {", "+  // Guards the empty list.",
                                      "   if (!xs.length) return null;"])
        self.assertIn("This edit added 5 comment words to `code/x/list.ts`.", got)
        self.assertIn(words_added.QUESTIONS, got)
        self.assertEqual(said("code/x/list.ts", ["+  if (!xs.length) return null;"]), "")
        docstring = '"""One two three four five six seven eight nine ten eleven twelve."""'
        self.assertIn("added 12 comment words", said("code/x/new.py", content=f"{docstring}\n\nX = 1\n"))
        self.assertEqual(said("code/x/node_modules/y.js", ["+// Guards the empty list."]), "")
        self.assertEqual(said("code/x/list.ts", ["+  return xs[0]; // Guards the empty list."]), "")
        print("counted: a comment's words; silent: code, a trailing comment, node_modules")

    def test_a_vault_edit_counts_every_word_as_before(self):
        got = said("knowledge/standard.md", ["+A new line of five words.", " A kept line."])
        self.assertIn("This edit added 6 words to `knowledge/standard.md`.", got)
        print("counted: every word a vault edit adds")


if __name__ == "__main__":
    unittest.main()
