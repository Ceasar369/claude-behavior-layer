#!/usr/bin/env python3
"""Check that library-check.py refuses a page speaking of this project."""

import importlib.util
import os
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("library_check", os.path.join(HERE, "library-check.py"))
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)


def page(line="scrypt is a deliberately slow password scrambler."):
    """A whole page, with the given line under What it is."""
    return (
        "# scrypt\n\nUp: [[library-MOC|Library]]\n\n## What it is\n\n"
        f"{line}\n\n## What it is not\n\nIt is not encryption.\n\n"
        "Source: https://www.rfc-editor.org/rfc/rfc7914\n"
    )


class Faults(unittest.TestCase):
    # Guards: a library page speaking of this project passing unrefused; export.py rewrites lines named here.
    def test_words_of_this_project_are_refused(self):
        for line in (
            "We run scrypt.",
            "Our server uses it.",
            "It protects us.",
        ):
            self.assertIn("speaks of this project", tool.faults(page(line))[0], line)


if __name__ == "__main__":
    unittest.main()
