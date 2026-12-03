#!/usr/bin/env python3
"""Check the Prototype page's press: Send types my pick, its looks and my
feedback; a pick with a group open types no lock-in; a press naming no
session types nothing.

  prototype-page-test.py
"""

import contextlib
import importlib.util
import json
import os
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("prototype_page_test", os.path.join(HERE, "prototype-page.py"))
proto = importlib.util.module_from_spec(spec)
spec.loader.exec_module(proto)
import live  # noqa: E402
import panes  # noqa: E402
import prototypes  # noqa: E402
import registry  # noqa: E402
import trial  # noqa: E402

G1 = {"generation": 1, "variations": [
    {"id": "v1", "route": "/trial/g1/v1", "direction": "A grid of <cards>."},
    {"id": "v2", "real": False, "direction": "A list, gone."}]}
G2 = {"generation": 2, "variations": [
    {"id": "v1", "route": "/trial/g2/v1", "from": "1/v1", "direction": "The grid, denser.",
     "looks": [{"n": "1", "title": "Tight", "group": "A"}, {"n": "2", "title": "Loose", "group": "A"},
               {"n": "3", "title": "Shown only"}]}]}
G3 = {"generation": 3, "variations": [{"id": "v1", "real": False, "direction": "A third try."}]}


@contextlib.contextmanager
def made_up():
    """lib/trial.py's world, with a prototypes app of its own, session 05 holding its subject."""
    app = tempfile.mkdtemp(prefix="prototypes-")
    routes, shots = os.path.join(app, "src", "routes"), os.path.join(app, "shots")
    os.makedirs(os.path.join(app, "trial"))
    os.makedirs(os.path.join(app, "saved"))
    os.makedirs(shots)
    with open(os.path.join(app, "saved", "g1.json"), "w") as f:
        json.dump({**G3, "generation": 1}, f)
    try:
        with trial.world() as w, contextlib.ExitStack() as stack:
            for owner in (proto, prototypes):
                stack.enter_context(patch.object(owner, "APP", app))
                stack.enter_context(patch.object(owner, "ROUTES", routes))
            stack.enter_context(patch.object(proto, "SHOTS", shots))
            w.put("05", registry.PROTOTYPE, "trial\n")
            for g, body in (("g1", G1), ("g2", G2)):
                registry.rewrite(os.path.join(app, "trial", f"{g}.json"), json.dumps(body))
            yield w, app
    finally:
        shutil.rmtree(app, ignore_errors=True)


class Presses(unittest.TestCase):

    def setUp(self):
        world = made_up()
        self.w, self.app = world.__enter__()
        self.addCleanup(world.__exit__, None, None, None)
        self.typed = []
        p = patch.object(panes, "say", lambda pane, line, **more: self.typed.append(line) or True)
        p.start()
        self.addCleanup(p.stop)

    def press(self, **form):
        return live.Table([proto.LIVE]).take({k: [v] for k, v in {"session": "05", **form}.items()}, "/proto/")

    # Guards: my typed feedback dropped from the line, or a lock-in typed over it, which deletes variations.
    def test_send_types_my_pick_its_looks_and_my_feedback(self):
        self.assertEqual(self.press(act="send", pick="2/v1", looks="A:1", feedback="Keep it."), "")
        self.assertEqual(self.typed, ["g2/v1 · A: look 1 — Keep it."])

    # Guards: typing into a pane for a press that names no session.
    def test_a_press_naming_no_session_types_into_none(self):
        self.assertEqual(self.press(session="", act="send", pick="1/v1"), "There is no session 00. Nothing was typed.")
        self.assertEqual(self.typed, [])

    # Guards: a lock-in typed while a group is still open, which deletes variations I had not ruled out.
    def test_a_pick_with_a_group_open_types_no_lock_in(self):
        self.assertEqual(self.press(act="send", pick="2/v1", looks="A:"), "")
        self.assertEqual(self.typed, ["g2/v1 · A: open"])


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0], *sys.argv[1:]])
