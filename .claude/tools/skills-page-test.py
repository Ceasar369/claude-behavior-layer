#!/usr/bin/env python3
"""Check tools/skills-page.py: each SKILL.md is read once until written, and each router files the children it names."""

import importlib.util
import os
import shutil
import tempfile
import time
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("skills_page", os.path.join(HERE, "skills-page.py"))
skills_page = importlib.util.module_from_spec(spec)
spec.loader.exec_module(skills_page)


class Heads(unittest.TestCase):
    """Two skills, in a skills folder of their own."""

    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir)
        for name in ("a-one", "b-two"):
            os.makedirs(os.path.join(self.dir, name))
            self.write(name, f"{name} does one thing.")

    def write(self, name: str, description: str, body: str = "Body.\n") -> None:
        path = os.path.join(self.dir, name, "SKILL.md")
        with open(path, "w") as f:
            f.write(f"---\nname: {name}\ndescription: {description}\n---\n\n{body}")
        later = time.time_ns() + 10**9
        os.utime(path, ns=(later, later))

    # Guards: every transcript draw opened every SKILL.md again
    def test_read_once_until_written(self):
        real = open
        with mock.patch.object(skills_page, "SKILLS", self.dir), \
                mock.patch("builtins.open", side_effect=real) as opened:
            for _ in range(3):
                self.assertEqual([h[1] for h in skills_page.heads()], ["a-one does one thing.", "b-two does one thing."])
            self.assertEqual(sum(1 for c in opened.call_args_list if str(c.args[0]).startswith(self.dir)), 2)
            self.write("b-two", "b-two does another thing.")
            self.assertEqual(skills_page.heads()[1][1], "b-two does another thing.")

    # Guards: think-*, code-* and drive sat under No family, filed by a name-* prefix
    def test_router_files_the_children_it_names(self):
        os.makedirs(os.path.join(self.dir, "3-thinker"))
        self.write("3-thinker", "Thinks.", body="| Subject | Thinker |\n|---|---|\n"
                   "| One | `b-two` |\n| Two | `gone-skill` |\n| Three | `3-thinker` |\n")
        with mock.patch.object(skills_page, "SKILLS", self.dir):
            groups = [(d, f, [s[0] for s in ss]) for d, f, ss in skills_page.families(skills_page.heads())]
        self.assertEqual(groups, [("3", "thinker", ["3-thinker", "b-two"]), ("", "no family", ["a-one"])])


if __name__ == "__main__":
    unittest.main()
