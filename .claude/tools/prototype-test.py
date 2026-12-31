#!/usr/bin/env python3
"""Reason: a ruled flow. Check prototype.py's look verb snaps off-scale values to stored ones, and a generation's record."""

import contextlib
import importlib.util
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("prototype_test", os.path.join(HERE, "prototype.py"))
proto = importlib.util.module_from_spec(spec)
spec.loader.exec_module(proto)
import prototype_shown  # noqa: E402
import prototype_start as begin  # noqa: E402
import prototypes  # noqa: E402
import ties  # noqa: E402
import transcripts  # noqa: E402

TOKENS = """
:root {
  --page: #ffffff;
  --text: #0f172a;
  --border: #e5e7eb;
  --type-small: 13px / 20px;
  --type-body: 15px / 24px;
  --space: 4px;
  --radius-sm: 6px;
  --radius: 8px;
}
@media screen {
  :root[data-look="dark"] { --page: #121212; }
}
"""

OUTSIDE = """// header: color: #123456; padding: 5px
const css = `
  .a { color: #0f172b; background: #f9fafb; padding: 6px; margin: calc(var(--space) * 2); }
  .b { font-size: 14px; border-radius: 10px; gap: 8px; width: 3px; }
  /* padding: 7px; color: #abcdef */
  .c { color: var(--text); border: 1px solid var(--border); font-size: 13px; border-radius: var(--radius); }
  @media (max-width:767px) { .d { color: var(--text); } }
`;
export const A = () => <div style={{ padding: 6, fontSize: 15, borderRadius: "999px", color: "rgb(1, 2, 3)", background: "#ff00aa" }} />;
"""

INSIDE = """import look from "./-look.css?raw";
const css = `.a { color: var(--text); padding: calc(var(--space) * 3); margin: 0; font-size: 15px; border-radius: 6px; }
@media (max-width:767px) { .a { gap: 16px } }`;
export const A = () => <div style={{ padding: 8, fontSize: 13, background: "var(--page)" }} />;
"""


@contextlib.contextmanager
def made_up(**variations):
    """A tokens.css and a routes folder of its own, holding subject trial's g1 with these variations."""
    root = tempfile.mkdtemp(prefix="look-")
    tokens = os.path.join(root, "tokens.css")
    with open(tokens, "w") as f:
        f.write(TOKENS)
    folder = os.path.join(root, "routes", "trial", "g1")
    os.makedirs(folder)
    for name, body in variations.items():
        with open(os.path.join(folder, f"{name}.tsx"), "w") as f:
            f.write(body)
    try:
        with patch.object(proto, "TOKENS", tokens), patch.object(proto, "ROUTES", os.path.join(root, "routes")):
            yield
    finally:
        shutil.rmtree(root, ignore_errors=True)


def said(*argv) -> str:
    out = io.StringIO()
    with patch.object(sys, "argv", ["prototype.py", *argv]), patch.object(proto, "APP", HERE), \
            contextlib.redirect_stdout(out):
        proto.main()
    return out.getvalue()


class Look(unittest.TestCase):
    def test_each_value_outside_my_look_comes_out_with_its_nearest_stored_value(self):
        with made_up(v1=OUTSIDE):
            lines = said("look", "trial", "g1").splitlines()
        self.assertEqual(lines, [
            "Outside my look: v1.tsx:3 #0f172b — var(--text)",
            "Outside my look: v1.tsx:3 #f9fafb — var(--page)",
            "Outside my look: v1.tsx:3 6px — calc(var(--space) * 1) or calc(var(--space) * 2)",
            "Outside my look: v1.tsx:4 14px — var(--type-small) or var(--type-body)",
            "Outside my look: v1.tsx:4 10px — var(--radius)",
            "Outside my look: v1.tsx:4 3px — calc(var(--space) * 1)",
            "Outside my look: v1.tsx:9 6px — calc(var(--space) * 1) or calc(var(--space) * 2)",
            "Outside my look: v1.tsx:9 999px — none",
            "Outside my look: v1.tsx:9 rgb(1, 2, 3) — none",
            "Outside my look: v1.tsx:9 #ff00aa — none",
        ])

    def test_a_variable_a_comment_a_breakpoint_and_an_imported_look_come_out_with_nothing(self):
        with made_up(v1=INSIDE):
            self.assertEqual(said("look", "trial", "g1"), "Inside my look: g1.\n")

    def test_every_variation_of_the_generation_is_read_in_order(self):
        with made_up(v2="a { padding: 5px }\n", v10="a { color: #010101 }\n", v1=INSIDE):
            lines = said("look", "trial", "g1").splitlines()
        self.assertEqual([l.split()[3] for l in lines], ["v2.tsx:1", "v10.tsx:1"])

    def test_a_generation_with_no_variation_says_so(self):
        with made_up():
            with self.assertRaises(SystemExit) as stop:
                said("look", "trial", "g1")
        self.assertIn("holds no variation", str(stop.exception))


class Start(unittest.TestCase):
    """The flow I ruled: a small piece starts ready to draw, from its real part."""

    def test_a_button_starts_with_its_drawing_its_record_its_look_and_its_rules(self):
        root = tempfile.mkdtemp(prefix="start-")
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        app, part = os.path.join(root, "code", "prototypes"), "code/web-console/frontend/src/parts/button.tsx"
        for path, text in {part: 'export const SIZES = [];\nexport function Button() { return <b className={`button button-${size}`} />; }\n',
                           "code/web-console/frontend/src/base/styles.css": ".button { color: red; }\n.button-sm { top: 0 }\n.rail { left: 0; }\n",
                           os.path.join(begin.STACK, "the-look.md"): "# The Look\n"}.items():
            os.makedirs(os.path.dirname(os.path.join(root, path)), exist_ok=True)
            with open(os.path.join(root, path), "w") as f:
                f.write(text)
        with patch.object(begin, "APP", app), patch.object(begin, "ROUTES", os.path.join(app, "src", "routes")), \
                patch.object(begin.registry, "ROOT", root):
            printed = begin.start("save-button", part, "Team member", ["Outline", "Solid"])
            for again in (("save-button", part), ("other", "code/web-console/backend/src/x.ts")):
                with self.assertRaises(SystemExit):
                    begin.start(*again, "Team member", [])
        for words in (".button {", ".button-sm {", "# The Look", "export function Button"):
            self.assertIn(words, printed)
        self.assertNotIn(".rail", printed)
        with open(os.path.join(app, "src", "routes", "save-button", "g1", "v1.tsx")) as f:
            drawing = f.read()
        self.assertIn('import { Button } from "../../../../../web-console/frontend/src/parts/button.tsx";', drawing)
        self.assertEqual(drawing.count("<Button />"), 2)
        with open(os.path.join(app, "save-button", "g1.json")) as f:
            record = json.load(f)
        self.assertEqual((prototype_shown.outdated(record), [l["title"] for l in record["variations"][0]["looks"]]), ("", ["Outline", "Solid"]))

    # Guards: two looks named in two --looks, the first dropped, the check then measuring one.
    def test_a_new_page_starts_in_its_consoles_frame_and_each_look_named_is_drawn(self):
        root = tempfile.mkdtemp(prefix="start-")
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        app = os.path.join(root, "code", "prototypes")
        for path, text in {"code/prototypes/src/shells/admin-console.tsx": "export function AdminConsoleShell() {}\n",
                           os.path.join(begin.STACK, "the-look.md"): "# The Look\n"}.items():
            os.makedirs(os.path.dirname(os.path.join(root, path)), exist_ok=True)
            with open(os.path.join(root, path), "w") as f:
                f.write(text)
        with patch.object(begin, "APP", app), patch.object(begin, "ROUTES", os.path.join(app, "src", "routes")), \
                patch.object(begin.registry, "ROOT", root), patch.object(proto, "APP", app), patch.object(proto, "hold"):
            # A mission claims its drawer's first round before it opens.
            proto.claim("team-days")
            printed = said("start", "08", "team-days", "operator", "--who", "Operator", "--looks", "List", "--looks", "Month")
        self.assertIn("export function AdminConsoleShell", printed)
        with open(os.path.join(app, "src", "routes", "team-days", "g1", "v1.tsx")) as f:
            drawing = f.read()
        self.assertIn('import { AdminConsoleShell } from "../../../shells/admin-console.tsx";', drawing)
        self.assertIn('<AdminConsoleShell screen="/team-days"', drawing)
        self.assertIn('label: "Team days"', drawing)
        with open(os.path.join(app, "team-days", "g1.json")) as f:
            record = json.load(f)
        self.assertEqual((prototype_shown.outdated(record), [l["title"] for l in record["variations"][0]["looks"]]), ("", ["List", "Month"]))


class Builder(unittest.TestCase):
    """The flow I ruled: a winner's builder is marked by code, and that builder alone takes it down."""
    # Guards: built winners stayed unmarked, since only a session remembering prototype.py build marked one.

    def setUp(self):
        root = tempfile.mkdtemp(prefix="builder-")
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        app = os.path.join(root, "code", "prototypes")
        routes = os.path.join(app, "src", "routes")
        self.home, self.routes = os.path.join(app, "trial"), os.path.join(routes, "trial")
        for d in (self.home, os.path.join(self.routes, "g1"),
                  os.path.join(root, ".claude", "state", "sessions", "10", "missions")):
            os.makedirs(d)
        with open(os.path.join(self.home, "g1.json"), "w") as f:
            json.dump({"generation": 1, "variations": [{"id": "v1"}, {"id": "v2"}]}, f)
        with open(os.path.join(self.home, prototypes.STAMP), "w") as f:
            json.dump({"number": "05", "title": "05-maker"}, f)
        for v in ("v1", "v2"):
            open(os.path.join(self.routes, "g1", f"{v}.tsx"), "w").close()
        self.mission = ".claude/state/sessions/10/missions/AD-dashboard.md"
        with open(os.path.join(root, self.mission), "w") as f:
            f.write("## Read first, whole\n- `code/prototypes/src/routes/trial/g1/v1.tsx`\n")
        held = {nn: {"session_id": f"s{nn}", "title": f"{nn}-seat"} for nn in ("05", "07", "09")}
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        for target, name, value in ((prototypes, "APP", app), (prototypes, "ROUTES", routes),
                                    (proto, "APP", app), (proto, "ROUTES", routes),
                                    (prototypes.registry, "ROOT", root),
                                    (prototypes.registry, "WORK", os.path.join(root, "sessions")),
                                    (prototypes.registry, "entries", lambda: held),
                                    (prototypes.registry, "claude_records", lambda: {})):
            stack.enter_context(patch.object(target, name, value))

    # Guards: one of five moments saved deleted the whole look, and reading a report that named a look made its builder.
    def test_lock_in_my_words_and_a_mission_move_the_builder_who_alone_takes_it_down(self):
        self.assertIn("Session 05 builds it.", proto.lock_in("trial", "g1/v1"))
        self.assertEqual(prototypes.builder("trial")[0], "05")

        self.assertEqual(prototypes.told("Good. Session 07 builds trial, from tomorrow.", "s05"), [("trial", "07")])
        self.assertEqual(prototypes.builder("trial")[0], "07")
        self.assertEqual(prototypes.told("Session 07 reviews trial.", "s05"), [])

        self.assertEqual(prototypes.told(f"Read your mission, {self.mission}, whole.", "s09"), [("trial", "09")])
        self.assertEqual(prototypes.builder("trial")[0], "09")
        self.assertEqual([e["builder"] for e in prototypes.shelf()[0]], ["09"])

        root, report = prototypes.registry.ROOT, self.mission.replace("missions/AD-dashboard", "report")
        shutil.copy(os.path.join(root, self.mission), os.path.join(root, report))
        self.assertEqual(prototypes.told(f"Read the end of {report}.", "s05"), [])
        self.assertEqual(prototypes.landed({"09"}, ["code/web-console/src/dashboard.tsx"]), [])
        self.assertEqual([prototypes.ends("trial", nn) for nn in ("07", "09")], [False, True])
        # A fresh session on a gone builder's number never deletes its look; that seat's own successor does.
        seat, before = prototypes.registry.entries()["09"], []
        with patch.dict(seat, session_id="another"), patch.object(transcripts, "copied_from", lambda nn: before):
            self.assertFalse(prototypes.ends("trial", "09"))
            before.append("/x/s09.jsonl")
            self.assertTrue(prototypes.ends("trial", "09"))

    def test_a_look_one_plan_shares_stays_until_its_last_mission_lands(self):
        proto.lock_in("trial", "g1/v1")
        folder = prototypes.registry.folder("10")
        os.makedirs(folder, exist_ok=True)

        def stand(second: dict) -> None:
            with open(os.path.join(folder, "stages.json"), "w") as f:
                json.dump({"stages": [{"missions": [{"id": "AA", "name": "one", "session": "07", "title": "07-seat"},
                                                    {"id": "AB", "name": "two", **second}]}]}, f)
        saved = ["code/web-console/src/dashboard.tsx"]
        with patch.dict(prototypes.registry.entries(), {"10": {"session_id": "s10", "title": "10-lead"}}):
            stand({})
            prototypes.mark("trial", "07")
            self.assertEqual(prototypes.landed({"07"}, saved), [])
            stand({"session": "09", "title": "09-seat"})
            self.assertEqual(prototypes.landed({"07"}, saved), [])
            self.assertEqual(prototypes.landed({"05"}, saved), [])
            self.assertFalse(prototypes.ends("trial", "07"))
            prototypes.registry.entries().pop("07")
            self.assertEqual(prototypes.landed({"09"}, saved), ["trial"])


class Hub(Builder):
    """A closed session keeps the prototype it holds in its hub; the library no longer lists it."""

    def test_a_held_prototype_stays_on_its_hub_closed_and_off_the_library(self):
        with patch.object(prototypes, "subject_of", lambda nn: "trial" if nn == "05" else ""):
            self.assertEqual(prototypes.on_hub("05"), "trial")
            self.assertEqual(prototypes.on_hub("07"), "")
            self.assertEqual(prototypes.shelf(), ([], []))
        with patch.object(prototypes, "subject_of", lambda nn: ""):
            self.assertEqual([e["subject"] for e in prototypes.shelf()[1]], ["trial"])


    # Bug: a drawer of another company's AI may not remove another session's file, so two sessions showed one prototype.
    def test_a_prototype_two_sessions_took_shows_in_one_alone_and_bare_status_names_it(self):
        held = prototypes.registry.entries()
        for nn in held:
            os.makedirs(prototypes.registry.folder(nn), exist_ok=True)

        def shows() -> list:
            return [nn for nn in held if prototypes.on_hub(nn) == "trial"]

        def took(*numbers: str) -> None:
            """Each takes it in turn, inside the lock: no other session's file goes."""
            for nn in held:
                with contextlib.suppress(OSError):
                    os.remove(prototypes.subject_file(nn))
            with patch.object(prototypes.os, "remove", side_effect=PermissionError):
                for nn in numbers:
                    prototypes.hold(nn, "trial")
        took("05", "07")
        self.assertEqual(shows(), ["07"], "the last to take it")
        # Drawn by 05 for 07: it stays with the one that asked, whoever took it last.
        with patch.dict(held["05"], ties.tie("07", held, draws=True)):
            took("07", "05")
            self.assertEqual(shows(), ["07"])
            self.assertEqual(said("status").strip(), "trial · session 07")
            # Its asker holding none, its drawer shows it.
            took("05")
            self.assertEqual(shows(), ["05"])
        took()
        self.assertEqual(said("status").strip(), "No session shows a prototype.")


class Claim(unittest.TestCase):
    """Two writers at once, Claude and Codex, each take their own generation number."""
    # One overwriting the other's g<N>.json would lose its round.

    def setUp(self):
        self.app = tempfile.mkdtemp(prefix="claim-")
        self.addCleanup(shutil.rmtree, self.app, ignore_errors=True)
        os.makedirs(os.path.join(self.app, "trial-subject"))
        with open(os.path.join(self.app, "trial-subject", "g1.json"), "w") as f:
            f.write("{}")

    def test_writers_at_once_each_take_their_own_number_past_the_newest(self):
        from concurrent.futures import ThreadPoolExecutor
        with patch.object(proto, "APP", self.app), ThreadPoolExecutor(8) as pool:
            got = list(pool.map(lambda _: proto.claim("trial-subject"), range(8)))
        self.assertEqual(sorted(got), list(range(2, 10)))


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0], *sys.argv[1:]])
