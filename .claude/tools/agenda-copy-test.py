#!/usr/bin/env python3
"""Check tools/agenda-copy.py mirrors my agenda into a folder git keeps, and never loses the last copy."""

import importlib.util
import os
import shutil
import subprocess
import tempfile
import unittest

TOOL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "agenda-copy.py")
spec = importlib.util.spec_from_file_location("agenda_copy", TOOL)
agenda_copy = importlib.util.module_from_spec(spec)
spec.loader.exec_module(agenda_copy)


class AgendaCopy(unittest.TestCase):
    """A made-up agenda of three files, and a made-up copy beside it."""

    def setUp(self):
        top = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, top)
        self.agenda, self.copy = os.path.join(top, "agenda"), os.path.join(top, "agenda-copy", "agenda")
        for path, text in (("README.md", "Read me.\n"), ("bookmarks-after-a-clear.md", "What: Fix.\n"),
                           ("topics.json", "[]\n")):
            self.write(self.agenda, path, text)

    def write(self, folder, path, text):
        os.makedirs(os.path.dirname(os.path.join(folder, path)), exist_ok=True)
        with open(os.path.join(folder, path), "w") as f:
            f.write(text)

    def files(self, folder):
        found = {}
        for d, _, names in os.walk(folder):
            for n in names:
                with open(os.path.join(d, n)) as f:
                    found[os.path.relpath(os.path.join(d, n), folder)] = f.read()
        return found

    # Guards: a backup of my agenda silently missing files, as a nested one.
    def test_a_ship_copies_my_agenda_whole(self):
        self.write(self.agenda, "flows/book-a-room.md", "Rule 1: booked once.\n")
        said = agenda_copy.copy(self.agenda, self.copy)
        self.assertEqual(self.files(self.copy), self.files(self.agenda))
        self.assertEqual(len(self.files(self.copy)), 4)
        self.assertEqual(said, "My agenda is copied: 4 files in agenda-copy/agenda/.")

    # Guards: an emptied or missing agenda overwriting its last copy.
    def test_an_empty_agenda_keeps_the_last_copy(self):
        agenda_copy.copy(self.agenda, self.copy)
        last = self.files(self.copy)
        for name in os.listdir(self.agenda):
            os.remove(os.path.join(self.agenda, name))
        self.assertEqual(agenda_copy.copy(self.agenda, self.copy),
                         "My agenda's folder is empty: the ship kept its last copy.")
        self.assertEqual(self.files(self.copy), last)
        shutil.rmtree(self.agenda)
        self.assertEqual(agenda_copy.copy(self.agenda, self.copy),
                         "My agenda's folder is missing: the ship kept its last copy.")
        self.assertEqual(self.files(self.copy), last)

    # Guards: git ignoring the copy, so my agenda's backup is never committed.
    @unittest.skipIf(os.path.isfile(os.path.join(agenda_copy.ROOT, "fix-base.json")),
                     "a fix copy holds no git: this check runs live")
    def test_the_copys_folder_is_not_ignored_by_git(self):
        inside = os.path.relpath(os.path.join(agenda_copy.COPY, "bookmarks-after-a-clear.md"), agenda_copy.ROOT)
        r = subprocess.run(["git", "-C", agenda_copy.ROOT, "check-ignore", "-q", inside])
        self.assertEqual(r.returncode, 1, f"git ignores {inside}")


if __name__ == "__main__":
    unittest.main()
