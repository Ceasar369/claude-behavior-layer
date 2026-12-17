#!/usr/bin/env python3
"""Reason: a bug that really happened. Check a page's file is refused until its prototype is locked in, or my words name it."""

import importlib.util
import os
import unittest
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
SPEC = importlib.util.spec_from_file_location("page_first", os.path.join(os.path.dirname(HERE), "hooks", "page-first.py"))
HOOK = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(HOOK)


class PageFirst(unittest.TestCase):
    def test_a_page_is_known_and_a_test_or_logic_file_is_not(self):
        for rel in ("code/shop-console/frontend/src/routes/_app/projects.tsx",
                    "code/admin-console/frontend/src/styles/app.css",
                    "code/docs/pages/quick-start.mdx"):
            self.assertTrue(HOOK.page(rel), rel)
        for rel in ("code/shop-console/frontend/src/routes/_app/projects.test.tsx",
                    "code/shop-console/backend/src/server.ts",
                    "code/prototypes/src/routes/x/g1/v1.tsx",
                    ".claude/tools/say.py"):
            self.assertFalse(HOOK.page(rel), rel)

    # Guards: a session held while I picked in its live-framed prototype.
    def test_a_session_holding_a_prototype_edits_its_pages(self):
        with patch.object(HOOK.prototypes, "subject_of", side_effect=lambda nn: "docs-buttons" if nn == "05" else ""), \
                patch.object(HOOK.prototypes, "winners", return_value=[]):
            self.assertTrue(HOOK.building("05"))
            self.assertFalse(HOOK.building("06"))

    def test_only_a_winners_builder_edits_a_page_unnamed(self):
        with patch.object(HOOK.prototypes, "subject_of", return_value=""), \
                patch.object(HOOK.prototypes, "winners", return_value=["docs-buttons"]), \
                patch.object(HOOK.prototypes, "builder", return_value=("05", "05-docs", True)):
            self.assertTrue(HOOK.building("05"))
            self.assertFalse(HOOK.building("06"))
            self.assertFalse(HOOK.building(""))
        # A winner marked for an old seat's session: a new session on that number builds nothing.
        with patch.object(HOOK.prototypes, "subject_of", return_value=""), \
                patch.object(HOOK.prototypes, "winners", return_value=["docs-buttons"]), \
                patch.object(HOOK.prototypes, "builder", return_value=("05", "", False)):
            self.assertFalse(HOOK.building("05"))


class Named(unittest.TestCase):
    # Guards: "Change theme.css." fell out of the transcript's window behind 35 seconds
    # of tool results, and the refusal it lifted held three times.
    def test_my_words_lift_it_however_much_follows_them(self):
        import json
        import tempfile
        with tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False) as f:
            f.write(json.dumps({"type": "user", "message": {"role": "user", "content": "Change theme.css."}}) + "\n")
            for i in range(60):
                f.write(json.dumps({"type": "user", "message": {"content": [
                    {"type": "tool_result", "tool_use_id": f"t{i}", "content": "x" * 10_000}]}}) + "\n")
        self.addCleanup(os.remove, f.name)
        self.assertGreater(os.path.getsize(f.name), HOOK.registry.TAIL)
        self.assertTrue(HOOK.named(f.name, "code/docs/theme.css"))

    # Guards: a session drew looks on my live pages, I said "Yes.", and the gate held.
    def test_my_yes_to_the_build_lifts_it(self):
        import json
        import tempfile
        for said, lifts in (("Yes.", True), ("Agreed, build it.", True), ("/clarify-items", True),
                            ("What does it look like?", False)):
            with tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False) as f:
                f.write(json.dumps({"type": "user", "message": {"role": "user", "content": said}}) + "\n")
            self.addCleanup(os.remove, f.name)
            with self.subTest(said=said):
                self.assertEqual(HOOK.named(f.name, "code/shop-console/frontend/src/routes/company.tsx"), lifts)

    # Guards: a mission on a ruled page held for its lead's yes, its own file listing that page already.
    def test_a_missions_folder_lifts_each_page_it_lists_and_no_other(self):
        import tempfile
        page = "code/shop-console/frontend/src/routes/{}"
        with tempfile.NamedTemporaryFile("w", suffix=".md") as f:
            f.write("# IJ\n\n## Read first, whole\n\n- `bank.tsx`\n\n## Your folder\n\n- `-page/entry-screen.tsx`'s row\n"
                    "- `_framed/p.tsx`\n\n## The work, in order\n\n- `frame.css` stays\n")
            f.flush()
            with patch.object(HOOK.missions, "file", return_value=f.name):
                self.assertTrue(HOOK.listed("12", page.format("-page/entry-screen.tsx")))
                self.assertTrue(HOOK.listed("12", page.format("_framed/p.tsx")))
                for other in ("-page/bank.tsx", "-page/frame.css", "-page/screen.tsx", "_framed/up.tsx"):
                    self.assertFalse(HOOK.listed("12", page.format(other)), other)
        with patch.object(HOOK.missions, "file", return_value=""):
            self.assertFalse(HOOK.listed("12", page.format("_framed/p.tsx")))


if __name__ == "__main__":
    unittest.main()
