#!/usr/bin/env python3
"""Reason: a bug that really happened. Check a locked happy path keeps its frame's page, and a later prototype starts from it whole."""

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
spec = importlib.util.spec_from_file_location("prototype_copy", os.path.join(HERE, "prototype.py"))
proto = importlib.util.module_from_spec(spec)
spec.loader.exec_module(proto)
import prototypes  # noqa: E402


class FromALockedOne(unittest.TestCase):
    """The flow I ruled: a happy path locks first, and each later prototype starts from it."""

    def setUp(self):
        root = tempfile.mkdtemp(prefix="copy-")
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        app = os.path.join(root, "code", "prototypes")
        routes = os.path.join(app, "src", "routes")
        self.home, self.routes = os.path.join(app, "trial"), os.path.join(routes, "trial")
        g1 = os.path.join(self.routes, "g1")
        os.makedirs(self.home)
        os.makedirs(g1)
        made = {os.path.join(self.home, "g1.json"): json.dumps({"generation": 1, "variations": [{"id": "v1"}, {"id": "v2"}]}),
                os.path.join(self.home, prototypes.STAMP): json.dumps({"number": "05", "title": "05-maker"}),
                os.path.join(self.home, "journey.json"): "{}",
                os.path.join(g1, "v1.tsx"): "",
                os.path.join(g1, "page.tsx"): 'createFileRoute("/trial/g1/page")\n',
                os.path.join(g1, "v2.tsx"): 'createFileRoute("/trial/g1/v2")\nconst frame = "/proto/trial/g1/page";\n'
                                            'import record from "../../../../trial/journey.json";\n'}
        for path, text in made.items():
            with open(path, "w") as f:
                f.write(text)
        held = {"05": {"session_id": "s05", "title": "05-maker"}}
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        for target, name, value in ((prototypes, "APP", app), (prototypes, "ROUTES", routes),
                                    (proto, "APP", app), (proto, "ROUTES", routes),
                                    (prototypes.registry, "ROOT", root),
                                    (prototypes.registry, "WORK", os.path.join(root, "sessions")),
                                    (prototypes.registry, "entries", lambda: held),
                                    (prototypes.registry, "claude_records", lambda: {})):
            stack.enter_context(patch.object(target, name, value))

    def test_a_lock_in_keeps_its_page_and_a_copy_takes_the_subject_whole(self):
        proto.lock_in("trial", "g1/v2")
        self.assertEqual(sorted(os.listdir(os.path.join(self.routes, "g1"))), ["page.tsx", "v2.tsx"])

        proto.copy("trial", "trial-breaks")
        home, routes = self.home + "-breaks", self.routes + "-breaks"
        self.assertEqual(sorted(os.listdir(home)), ["g1.json", "journey.json"])
        self.assertEqual(sorted(os.listdir(os.path.join(routes, "g1"))), ["page.tsx", "v1.tsx"])
        with open(os.path.join(routes, "g1", "v1.tsx")) as f:
            self.assertEqual(f.read(), 'createFileRoute("/trial-breaks/g1/v1")\nconst frame = "/proto/trial-breaks/g1/page";\n'
                                       'import record from "../../../../trial-breaks/journey.json";\n')
        with open(os.path.join(home, "g1.json")) as f:
            gen = json.load(f)
        self.assertEqual((gen["generation"], [(x["id"], x["route"]) for x in gen["variations"]]),
                         (1, [("v1", "/trial-breaks/g1/v1")]))
        self.assertEqual((prototypes.winner("trial"), prototypes.winner("trial-breaks")), ("g1/v2", ""))

    # Guards: a later prototype waiting on the whole happy path's lock, though the steps it rests on were settled.
    def test_a_later_prototype_starts_from_a_generation_never_locked(self):
        with self.assertRaises(SystemExit):
            proto.copy("trial", "trial-early")
        # A subject whose home holds its records alone, as our page's replica does.
        os.remove(os.path.join(self.home, "journey.json"))
        proto.copy("trial", "trial-early", "g1/v2")
        with open(os.path.join(self.routes + "-early", "g1", "v1.tsx")) as f:
            self.assertIn('createFileRoute("/trial-early/g1/v1")', f.read())
        self.assertEqual(prototypes.winner("trial"), "")


class BuiltScreen(unittest.TestCase):
    # Guards: four lists redrawn from loose parts, their margins drifting from the real console's.
    def test_a_round_showing_a_built_screen_imports_it_whole(self):
        import prototype_check as pc
        root = tempfile.mkdtemp(prefix="built-")
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        routes = os.path.join(root, "code", "prototypes", "src", "routes")
        real = os.path.join(root, "code", "console", "routes", "parties.tsx")
        g1 = os.path.join(routes, "lists", "g1")
        os.makedirs(g1)
        os.makedirs(os.path.dirname(real))
        open(real, "w").close()
        with open(os.path.join(g1, "v1.tsx"), "w") as f:
            f.write('import { Button } from "../../../../../console/parts/button.tsx";\n')
        gen = {"subject": "lists", "variations": [{"id": "v1"}]}
        with patch.object(pc, "ROUTES", routes), patch.object(pc.registry, "ROOT", root):
            self.assertIn("names no `built`", pc.redrawn("lists", 1, gen))
            gen["built"] = ["code/console/routes/parties.tsx"]
            self.assertIn("yet no file of it imports that screen", pc.redrawn("lists", 1, gen))
            with open(os.path.join(g1, "v1.tsx"), "a") as f:
                f.write('import { Parties } from "../../../../../console/routes/parties.tsx";\n')
            self.assertEqual(pc.redrawn("lists", 1, gen), "")
            self.assertEqual(pc.redrawn("lists", 1, {**gen, "built": []}), "")

    # Guards: a record claiming `built: []` while its flow's real screen was redrawn.
    def test_a_round_on_a_flow_imports_each_screen_the_almanac_draws(self):
        import prototype_check as pc
        root = tempfile.mkdtemp(prefix="flow-")
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        routes = os.path.join(root, "code", "prototypes", "src", "routes")
        flow = os.path.join(root, "code", "almanac", "flows", "M4-a-person")
        real = os.path.join(root, "code", "app", "frontend", "src", "routes", "-page", "details.tsx")
        g1 = os.path.join(routes, "page", "g1")
        for d in (g1, flow, os.path.dirname(real)):
            os.makedirs(d)
        for path, text in ((real, ""), (os.path.join(flow, "21-open-a-link.ts"), ""),
                           (os.path.join(flow, "screens.tsx"),
                            'import { Details } from "../../../app/frontend/src/routes/-page/details.tsx";\n'
                            'import css from "../../../app/frontend/src/base/styles.css?inline";\n'),
                           (os.path.join(g1, "v1.tsx"), 'import { Shell } from "../../../shells/shell.tsx";\n')):
            with open(path, "w") as f:
                f.write(text)
        gen = {"subject": "page", "flows": ["21"], "built": [], "variations": [{"id": "v1"}]}
        with patch.object(pc, "ROUTES", routes), patch.object(pc.registry, "ROOT", root):
            self.assertIn("never imports code/app/frontend/src/routes/-page/details.tsx", pc.redrawn("page", 1, gen))
            self.assertEqual(pc.redrawn("page", 1, {**gen, "redrawn": ["code/app/frontend/src/routes/-page/details.tsx"]}), "")
            with open(os.path.join(g1, "v1.tsx"), "a") as f:
                f.write('import { Details } from "../../../../../app/frontend/src/routes/-page/details.tsx";\n')
            self.assertEqual(pc.redrawn("page", 1, gen), "")
            self.assertEqual(pc.redrawn("page", 1, {"subject": "page", "built": []}), "")
            # Guards: our hosted page's round refused for a screen of our staff's, drawn on the same flow.
            with open(os.path.join(flow, "screens.tsx"), "a") as f:
                f.write('import { Decision } from "../../../staff/frontend/src/routes/-decision.tsx";\n')
            self.assertEqual(pc.redrawn("page", 1, gen), "")

    # Guards: a round running our real page through Vite refused as a redrawing, while one typed by hand must be.
    def test_a_round_running_the_real_page_passes_and_one_typed_by_hand_is_refused(self):
        import prototype_check as pc
        root = tempfile.mkdtemp(prefix="runs-")
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        routes = os.path.join(root, "code", "prototypes", "src", "routes")
        flow = os.path.join(root, "code", "almanac", "flows", "M4-a-person")
        app = os.path.join(root, "code", "app", "frontend", "src", "routes")
        v1, up = os.path.join(routes, "page", "g1", "v1.tsx"), "../../../../../"
        for path, text in ((os.path.join(app, "_framed", "p.tsx"), 'import { steps } from "../-page/steps.tsx";\n'),
                           (os.path.join(app, "-page", "steps.tsx"), 'import { Details } from "./details.tsx";\n'),
                           (os.path.join(app, "-page", "details.tsx"), ""),
                           (os.path.join(flow, "21-open-a-link.ts"), ""),
                           (os.path.join(flow, "screens.tsx"),
                            'import { Details } from "../../../app/frontend/src/routes/-page/details.tsx";\n'),
                           (v1, "")):
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w") as f:
                f.write(text)
        built = {"subject": "page", "built": ["code/app/frontend/src/routes/_framed/p.tsx",
                                              "code/app/frontend/src/routes/-page/details.tsx"]}
        flows = {"subject": "page", "flows": ["21"]}
        runs = (f'const page = import.meta.glob<File>(\n  "{up}app/frontend/src/routes/_framed/p.tsx",\n'
                '  { eager: true },\n);\n')
        draws = f'import {{ screens as M4 }} from "{up}almanac/flows/M4-a-person/screens.tsx";\n'
        typed = (f'import type {{ Told }} from "{up}app/frontend/src/routes/_framed/p.tsx";\n'
                 f'import {{ steps }} from "{up}app/frontend/src/routes/-page/steps.tsx";\n'
                 "const Details = () => <input />;\n")
        with patch.object(pc, "ROUTES", routes), patch.object(pc.registry, "ROOT", root):
            for name, text, gen, passes in (("runs the page", runs, built, True), ("runs the page, flows", runs, flows, True),
                                            ("draws the almanac's", draws, flows, True),
                                            ("typed by hand", typed, built, False), ("typed by hand, flows", typed, flows, False)):
                with self.subTest(name):
                    with open(v1, "w") as f:
                        f.write(text)
                    (self.assertEqual if passes else self.assertNotEqual)(pc.redrawn("page", 1, gen), "")


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0], *sys.argv[1:]])
