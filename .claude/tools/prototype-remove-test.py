#!/usr/bin/env python3
"""Check hooks/prototype-remove.py removes a locked winner only on the word winner, or for its builder."""

import importlib.util
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from contextlib import ExitStack, redirect_stdout
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "lib"))
import prototypes  # noqa: E402
import registry  # noqa: E402

spec = importlib.util.spec_from_file_location("prototype_remove", os.path.join(
    os.path.dirname(HERE), "hooks", "prototype-remove.py"))
remover = importlib.util.module_from_spec(spec)
spec.loader.exec_module(remover)

SUBJECT = "trial-subject"
NN = "05"


class Remove(unittest.TestCase):

    def setUp(self):
        root = tempfile.mkdtemp(prefix="remove-")
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        app, routes, work = (os.path.join(root, *p) for p in
                             (("app",), ("app", "src", "routes"), ("sessions",)))
        self.home, self.routes = os.path.join(app, SUBJECT), os.path.join(routes, SUBJECT, "g1")
        for d in (self.home, self.routes, os.path.join(work, NN)):
            os.makedirs(d)
        with open(os.path.join(self.home, "g1.json"), "w") as f:
            json.dump({"subject": SUBJECT, "generation": 1, prototypes.LOCKED: True,
                       "variations": [{"id": "v1", "route": f"/{SUBJECT}/g1/v1"}]}, f)
        open(os.path.join(self.routes, "v1.tsx"), "w").close()
        stack = ExitStack()
        self.addCleanup(stack.close)
        for target, name, value in ((prototypes, "APP", app), (prototypes, "ROUTES", routes),
                                    (remover, "APP", app), (remover, "ROUTES", routes),
                                    (registry, "WORK", work), (registry, "number_of", lambda *_: NN)):
            stack.enter_context(patch.object(target, name, value))

    def typed(self, words: str) -> str:
        out = io.StringIO()
        event = json.dumps({"hook_event_name": "UserPromptSubmit", "session_id": "trial",
                            "prompt": f"/prototype-remove {words}"})
        with patch.object(sys, "stdin", io.StringIO(event)), redirect_stdout(out), \
                self.assertRaises(SystemExit):
            remover.main()
        return json.loads(out.getvalue())["reason"]

    # Guards: my ruling: an abandoned winner goes on my word winner,
    # and the plain word keeps it, naming that route, unless this session builds it.
    def test_a_winner_goes_on_the_word_winner_and_stays_on_the_plain_word(self):
        said = self.typed(SUBJECT)
        self.assertIn("Nothing was removed.", said)
        self.assertIn(f"type /prototype-remove {SUBJECT} winner", said)
        self.assertTrue(os.path.isdir(self.home))

        self.assertIn(f"Prototype {SUBJECT} successfully removed", self.typed(f"{SUBJECT} winner"))
        self.assertFalse(os.path.isdir(self.home) or os.path.isdir(self.routes))

    def test_the_session_building_a_winner_removes_it_on_the_plain_word(self):
        with patch.object(registry, "entries", lambda: {NN: {"session_id": "trial"}}), \
                patch.object(registry, "claude_records", lambda: {}):
            prototypes.mark(SUBJECT, NN)
            self.assertIn(f"Prototype {SUBJECT} successfully removed", self.typed(SUBJECT))
        self.assertFalse(os.path.isdir(self.home))


if __name__ == "__main__":
    unittest.main()
