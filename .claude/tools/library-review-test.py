#!/usr/bin/env python3
"""Check that library-review.py keeps each mark as the next is made, on a
library and a record of their own, never the real ones."""

import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "lib"))
import page  # noqa: E402

lib = page.tool("library-page")
rv = page.tool("library-review")

MOC = """# Library

## Alpha

### Direct

- Graph: [[flow|Flow]]
- [[one|One]]
- [[two|Two]]

### Other

- [[three|Three]]
"""
GRAPH = "# Flow\n\nUp: [[library-MOC|Library]]\n\n## The text\n\nIt flows.\n\n## The graph\n\n1. Start [[one]]\n"


class Reviews(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = folder.name
        os.mkdir(os.path.join(self.root, lib.GRAPHS))
        self.write(lib.MOC, MOC)
        for name in ("one", "two", "three"):
            self.write(f"{name}.md", f"# {name}\n\n## What it is\n\nThe {name}.\n")
        self.write(os.path.join(lib.GRAPHS, "flow.md"), GRAPH)
        for module, name, value in ((lib, "LIBRARY", self.root),
                                    (rv, "FOLDER", os.path.join(self.root, "state")),
                                    (rv, "RECORD", os.path.join(self.root, "state", "reviews.json"))):
            self.addCleanup(setattr, module, name, getattr(module, name))
            setattr(module, name, value)

    def write(self, name, text):
        with open(os.path.join(self.root, name), "w") as f:
            f.write(text)

    def states(self):
        with open(os.path.join(self.root, lib.MOC)) as f:
            rows = lib.numbered(lib.tree(f.read()))
        return {k: s for k, (s, _) in rv.states(rows, lambda r: rv.text_of(lib, r)).items()}

    # Guards: a new review mark overwriting the marks already kept in my review record.
    def test_a_number_a_file_or_a_name_marks_one(self):
        self.assertEqual(rv.marked("1.1.1", "reviewed"), (True, "Word 1.1.1, One, is marked reviewed."))
        self.assertEqual(rv.marked("graphs/flow", "reviewed"), (True, "Graph 1.1.A, Flow, is marked reviewed."))
        self.assertEqual(rv.marked("Three", "reviewed"), (True, "Word 1.2.1, Three, is marked reviewed."))
        self.assertEqual(self.states(), {"graphs/flow": "ok", "one": "ok", "two": "new", "three": "ok"})


if __name__ == "__main__":
    unittest.main()
