#!/usr/bin/env python3
"""Check every protocol names the skills that run it on its line six, and every skill naming a protocol is named back."""

import json
import os
import re
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PLAYBOOK = os.path.join("knowledge", "0010-playbook")
SKILLS = os.path.join(".claude", "skills")
RULES = os.path.join(".claude", "moments")
# Line six of a protocol: Run by: `5-coder`, `team-mission`.
RUN_BY = re.compile(r"^Run by: `[^`]+`(?:, `[^`]+`)*\.$")
NAME = re.compile(r"`([^`]+)`")
# A protocol a skill names, by its file's name.
PROTOCOL = re.compile(r"(?<![\w-])protocol-[a-z0-9]+(?:-[a-z0-9]+)*")
# A MOC a skill names, with the path before it, if any.
MOC = re.compile(r"[\w./-]*?([\w-]+-MOC)\b")


def protocols(root: str) -> dict:
    """Each protocol under the playbook: its name, and its folder from ROOT."""
    return {n[:-3]: os.path.relpath(base, root)
            for base, _, names in os.walk(os.path.join(root, PLAYBOOK))
            for n in names if n.startswith("protocol-") and n.endswith(".md")}


def mocs(root: str) -> dict:
    """Each MOC under the playbook: its name, and its folder from ROOT."""
    return {n[:-3]: os.path.relpath(base, root)
            for base, _, names in os.walk(os.path.join(root, PLAYBOOK))
            for n in names if n.endswith("-MOC.md")}


def skills(root: str) -> dict:
    """Each skill's text, by its folder's name."""
    out = {}
    top = os.path.join(root, SKILLS)
    for name in sorted(os.listdir(top)):
        path = os.path.join(top, name, "SKILL.md")
        if os.path.isfile(path):
            with open(path) as f:
                out[name] = f.read()
    return out


def named_mocs(text: str) -> set:
    """Each playbook MOC TEXT names. A path outside the playbook, like the library's, is none."""
    return {m.group(1) for m in MOC.finditer(text)
            if "/" not in m.group(0) or PLAYBOOK + "/" in m.group(0)}


def above(folder: str, moc_folder: str) -> bool:
    """Whether a MOC in MOC_FOLDER stands over a protocol in FOLDER, at any depth."""
    return folder == moc_folder or folder.startswith(moc_folder + os.sep)


def problems(root: str) -> list:
    """One line per break between the protocols' Run by lines and the skills that name them."""
    found, protos, index, texts = [], protocols(root), mocs(root), skills(root)
    runners = {}
    for stem, folder in sorted(protos.items()):
        with open(os.path.join(root, folder, stem + ".md")) as f:
            lines = f.read().split("\n")
        line = lines[5] if len(lines) > 5 else ""
        if not RUN_BY.match(line):
            found.append(f"Refused: {stem} has no Run by line on its line six.")
            continue
        runners[stem] = NAME.findall(line)
        for name in runners[stem]:
            if name.endswith(".md"):
                if not os.path.isfile(os.path.join(root, RULES, name)):
                    found.append(f"Refused: `{name}`, in {stem}'s Run by line, is no rule file.")
            elif name not in texts:
                found.append(f"Refused: `{name}`, in {stem}'s Run by line, is no skill.")
            elif stem not in set(PROTOCOL.findall(texts[name])) and not any(
                    above(folder, index[m]) for m in named_mocs(texts[name]) if m in index):
                found.append(f"Refused: `{name}`, in {stem}'s Run by line, names neither it nor a MOC above it.")
    for skill, text in texts.items():
        for stem in sorted(set(PROTOCOL.findall(text))):
            if stem not in protos:
                found.append(f"Refused: {stem}, named by `{skill}`, has no file.")
            elif stem in runners and skill not in runners[stem]:
                found.append(f"Refused: {stem}, named by `{skill}`, lists no `{skill}` in its Run by line.")
        for moc in sorted(named_mocs(text) - set(index)):
            found.append(f"Refused: {moc}, named by `{skill}`, has no file.")
    return found


TESTING = "knowledge/0010-playbook/0015-coding/coding-protocols/protocol-testing.md"
# A made-up tree that holds: one protocol, run by the skill naming it, and one reached through its MOC.
TREE = {
    "knowledge/0010-playbook/0015-coding/coding-protocols/coding-protocols-MOC.md": "# Protocols\n",
    TESTING:
        "# Protocol — Testing\n\nUp: [[coding-protocols-MOC|Protocols]]\n\nTest code.\n"
        "Run by: `5-coder`, `team-stages`, `talking.md`.\n\n## The steps, in order\n",
    ".claude/skills/5-coder/SKILL.md": "Read `knowledge/0010-playbook/0015-coding/coding-protocols/protocol-testing.md`.\n",
    ".claude/skills/team-stages/SKILL.md": "Read `knowledge/0010-playbook/0015-coding/coding-protocols/coding-protocols-MOC.md`.\n",
    ".claude/skills/thinker-library/SKILL.md": "Read `library/library-MOC.md`.\n",
    ".claude/moments/talking.md": "# Talking\n",
}


class Links(unittest.TestCase):
    # Guards: 29 of 43 protocols named no skill, and nothing checked either side: a skill
    # could name a protocol gone, and a protocol a skill that never reaches it.
    def test_every_live_protocol_and_skill_agree(self):
        self.assertEqual(problems(ROOT), [])

    def planted(self, change: dict) -> list:
        """The made-up tree's problems, with CHANGE's files written over it: a path, then its text."""
        with tempfile.TemporaryDirectory() as top:
            for rel, text in {**TREE, **change}.items():
                os.makedirs(os.path.join(top, os.path.dirname(rel)), exist_ok=True)
                with open(os.path.join(top, rel), "w") as f:
                    f.write(text)
            return problems(top)

    # Guards: 89 skill descriptions loaded at every session's start.
    def test_a_child_skill_lists_by_its_name_alone(self):
        with open(os.path.join(ROOT, ".claude", "settings.json")) as f:
            listed = json.load(f)["skillOverrides"]
        shown = {name for name in skills(ROOT) if listed.get(name) != "name-only" and not name[0].isdigit()}
        self.assertEqual(shown, {"agenda", "blurb", "session-checklist", "session-message", "session-writer", "snippet"})

    def test_the_made_up_tree_holds(self):
        self.assertEqual(self.planted({}), [])

    def test_a_protocol_with_no_run_by_line_is_refused(self):
        self.assertEqual(self.planted({TESTING: "# Protocol — Testing\n\nUp: x\n\nTest code.\n\n## The steps\n"}),
                         ["Refused: protocol-testing has no Run by line on its line six."])

    def test_a_run_by_name_that_is_no_skill_or_rule_is_refused(self):
        self.assertEqual(self.planted({TESTING: TREE[TESTING].replace("`talking.md`", "`tester`, `walking.md`")}),
                         ["Refused: `tester`, in protocol-testing's Run by line, is no skill.",
                          "Refused: `walking.md`, in protocol-testing's Run by line, is no rule file."])

    def test_a_listed_skill_reaching_neither_the_file_nor_its_moc_is_refused(self):
        self.assertEqual(self.planted({".claude/skills/team-stages/SKILL.md": "Plan the stages.\n"}),
                         ["Refused: `team-stages`, in protocol-testing's Run by line, names neither it nor a MOC above it."])

    def test_a_named_protocol_gone_or_not_listing_its_skill_is_refused(self):
        self.assertEqual(self.planted({".claude/skills/1-team/SKILL.md": "Read `protocol-stuck` and `protocol-testing.md`.\n"}),
                         ["Refused: protocol-stuck, named by `1-team`, has no file.",
                          "Refused: protocol-testing, named by `1-team`, lists no `1-team` in its Run by line."])

    def test_a_named_moc_with_no_file_is_refused(self):
        self.assertEqual(self.planted({".claude/skills/agenda/SKILL.md": "Read `knowledge/0010-playbook/0016-agenda/agenda-MOC.md`.\n"}),
                         ["Refused: agenda-MOC, named by `agenda`, has no file."])


if __name__ == "__main__":
    unittest.main()
