#!/usr/bin/env python3
"""Check one handover value stands alone, in lib/context.py: no code holds a second, and no skill, protocol or rule writes its digits."""

import glob
import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# What names a threshold: every skill, every rule, every playbook protocol.
READ = (".claude/skills/*/SKILL.md", ".claude/rules/*.md", ".claude/moments/*.md", "knowledge/0010-playbook/**/protocol-*.md")
# A percent in digits: "70 percent", "80%".
PERCENT = re.compile(r"\b\d+\s*(?:percent\b|%)", re.I)
# A code span is a state as a tool prints it, "`working, 52% of its context`", never a threshold.
CODE = re.compile(r"`[^`\n]+`")
SPLIT = re.compile(r"(?<=[.!?])\s+")


def found(text: str) -> list:
    """Each sentence of TEXT writing a percent in digits beside the word context."""
    out = []
    for n, line in enumerate(text.split("\n"), 1):
        for sentence in SPLIT.split(CODE.sub("", line)):
            if PERCENT.search(sentence) and re.search(r"\bcontext\b", sentence, re.I):
                out.append(f"{n}: {sentence.strip()}")
    return out


class ContextWords(unittest.TestCase):
    # Guards: the audit's finding: team-mission told a mission "Past 70 percent of your context",
    # while wrap-up.py fired at 80: two numbers for one threshold.
    def test_no_file_writes_a_thresholds_digits(self):
        self.assertTrue(found("Past 70 percent of your context, say what is left."))
        self.assertFalse(found("Past the handover threshold, say what is left."))
        self.assertFalse(found("A state reading `working, 52% of its context` is no finish."))
        bad = []
        for pattern in READ:
            for path in sorted(glob.glob(os.path.join(ROOT, pattern), recursive=True)):
                with open(path) as f:
                    bad += [f"{os.path.relpath(path, ROOT)}:{x}" for x in found(f.read())]
        self.assertEqual(bad, [], "Name the threshold, never its digits: lib/context.py holds them.")
        print("none: no skill, rule or protocol writes a context threshold's digits")

    # Bug: lib/context.py held a second value, 50, for driven seats, which System never showed me.
    def test_one_handover_value_stands_alone_in_the_code(self):
        sys.path.insert(0, os.path.join(ROOT, ".claude", "lib"))
        import context
        held = {k: v for k, v in vars(context).items() if type(v) is int and 1 <= v <= 99}
        self.assertEqual(held, {"FALLBACK": 60})
        # Every reader compares with that one: no file weighs a context's percent against digits of its own.
        own = re.compile(r"\b(?:pct|percent|context\.(?:percent|share)\([^\n]*\))\s*(?:>=?|<=?)\s*\d")
        bad = []
        for path in sorted(glob.glob(os.path.join(ROOT, ".claude", "*", "*.py"))):
            if not path.endswith("-test.py"):
                with open(path) as f:
                    bad += [f"{os.path.relpath(path, ROOT)}: {m.group(0)}" for m in own.finditer(f.read())]
        self.assertEqual(bad, [])
        print("one: lib/context.py's FALLBACK, 60, until System holds another")


if __name__ == "__main__":
    unittest.main()
