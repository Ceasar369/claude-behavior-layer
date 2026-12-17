#!/usr/bin/env python3
"""Reason: a bug that really happened. Check a drawing bringing its own menus is refused, a fair one passes, and no turn ends on a round its check never read."""

import contextlib
import http.server
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

CLAUDE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(CLAUDE, "lib"))
import prototype_check as pc  # noqa: E402
import prototypes  # noqa: E402

OWN, REAL = "src/routes/trial/g1/v1.tsx", "@fs/code/app/language-picker.tsx"
# React's own marks on a part, as the app's pages carry them: the file that wrote it, its props, and who drew it.
PAGE = """<!doctype html><meta name="viewport" content="width=device-width"><body style="display:grid;justify-items:center"><p>The thing</p><script>
const wrote = (file, props = {}, owner = null) => ({memoizedProps: props, _debugOwner: owner,
  _debugStack: {stack: `Error: react-stack-top-frame\\n    at jsx (${location.origin}/proto/node_modules/.vite/deps/react.js:1:1)\\n    at X (${location.origin}/proto/${file}:9:9)`}});
const put = (tag, text, fiber, press, home = document.body) => { const e = document.createElement(tag);
  e.textContent = text; if (fiber) { e.__reactFiber$t = fiber; e.__reactProps$t = {onClick: press}; }
  if (press) e.onclick = press; home.append(e); return e; };
const own = props => wrote('%s', props), real = owner => wrote('%s', {}, owner);
const email = words => { const e = put('iframe', '', own()); e.srcdoc = `<p>${words}</p>`; e.title = words; return e; };
""" % (OWN, REAL)
# Each drawing, by what it draws: the kind of switch it is refused for, or None for a fair one.
DRAWINGS = [
    ("its own languages", "language", "put('button', 'English', own()); put('button', 'French', own());"),
    ("its own sizes", "size", "put('button', 'Computer', own()); put('button', 'Phone', own());"),
    ("its own light and dark", "look", "put('button', 'Light', own()); put('button', 'Dark, as Apple Mail draws it', own());"),
    ("a real button it hands the words", "language",
     "for (const w of ['English', 'French']) put('button', w, real(own({children: w})));"),
    ("a real row of choices it hands the words", "look",
     "for (const w of ['Light', 'Dark']) put('button', w, real(own({options: [{label: 'Light'}, {label: 'Dark'}]})));"),
    ("one button that flips", "look", "const b = put('button', 'Dark', own(), () => { b.textContent = 'Light'; });"),
    ("a menu that opens", "language", "put('button', 'English', own(), () => { put('button', 'French', own()); });"),
    ("its data sets", "data", "for (const w of ['Empty', 'Full']) put('button', w, own());"),
    ("what happens", "which", "for (const w of ['Happy path', 'Wrong code']) put('button', w, own());"),
    ("a list of emails", "list", "email('Confirm your email'); email('A ticket was opened');"),
    ("one email, and a menu of them", "which",
     "const e = email('Confirm your email'); put('button', 'A ticket was opened', own(), () => { e.srcdoc = '<p>Ticket</p>'; });"),
    ("a state under each heading", "list", "put('h2', 'Happy path', own()); put('h2', 'Wrong code', own());"),
    ("our hosted page, its real language menu", None,
     "const page = own({children: ['The page']}); put('button', 'English', real(page), () => put('button', 'Français', real(page)));"),
    ("a page frozen from a real one", None, "for (const w of ['Light', 'Dark', 'English', 'French']) put('button', w);"),
    ("one email", None, "email('Confirm your email');"),
    ("a field taking a phone", None, "put('label', 'Phone', own()); put('label', 'Mobile', own());"),
    ("a page's own answers", None, "put('button', 'Approve', own()); put('button', 'Decline', own());"),
    ("a page's own tabs", None, "for (const w of ['Teams', 'Projects']) put('button', w, own());"),
    ("one button", None, "put('button', 'Save', own());"),
]
# A flow: its happy path fills Continue and opens Done, its wrong code stays, and three ends lead where its record never says.
FLOW = """const at = () => new URL(location.href), fr = navigator.language.startsWith('fr');
  document.documentElement.lang = fr ? 'fr' : 'en';
  const go = step => { const u = at(); u.searchParams.set('step', step); history.replaceState(null, '', u); draw(); };
  const draw = (fill = at().searchParams.get('data')) => { const step = at().searchParams.get('step') || 'Code';
    document.body.replaceChildren(); put('h1', fr ? `${step}, en français` : step, own());
    if (step === 'Done') return;
    put('button', fr ? 'Continuer' : 'Continue', own(), () => fill === 'Wrong code' ? put('p', 'That code is wrong.', own()) : go('Done')).disabled = fill === 'Faded'; };
  addEventListener('message', e => e.data.proto === 'fill' && draw(e.data.situation)); draw();"""
DRAWINGS.append(("a flow", None, FLOW))
WALKED = {"who": [{"name": "Company", "steps": ["Code", "Done"]}], "changed": ["Code"], "variations": [{"id": f"v{len(DRAWINGS)}"}],
          "steps": [{"name": "Code", "ways": [{"name": "By text", "press": "Continue", "ends": [
              {"group": "well", "name": "Happy path"}, {"group": "fails", "name": "Wrong code", "stays": True}]}]},
              {"name": "Done", "ways": [{"name": "As drawn", "press": ""}]}, {"name": "Email", "ways": [{"name": "As drawn"}]}]}
RECORD = {"changed": [], "who": [{"name": "Company", "steps": ["Code"]}], "steps": [{"name": "Code", "ways": [
    {"name": "By text", "press": "", "ends": [
        {"group": "well", "name": "Happy path"}, {"group": "fails", "name": "Wrong code"},
        {"group": "well", "name": "Approve", "press": "Approve"}, {"group": "rejected", "name": "Decline", "press": "Decline"}]}]}]}


SERVED = []


@contextlib.contextmanager
def made_up(generation: dict, files: dict):
    """A made-up prototypes app holding subject trial's g1, seat 08 holding it, and the app itself serving DRAWINGS."""
    class App(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            SERVED.append(self.path)
            address = self.path.split("?")[0]
            at = address.rsplit("/v", 1)[-1]
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            # As the real app answers an address no drawing's file stands at: its router's own page, served 200.
            if not os.path.exists(os.path.join(routes, address.removeprefix(prototypes.BASE) + ".tsx")):
                return self.wfile.write(b'<!doctype html><body><div id="root"><p>Not Found</p></div></body>')
            # Step "Later" brings its own languages, whatever the drawing opens on.
            later = DRAWINGS[0][2] if "step=Later" in self.path else ""
            self.wfile.write((PAGE + (DRAWINGS[int(at) - 1][2] if at.isdigit() else "") + later + "</script>").encode())

        def log_message(self, *a):
            pass
    root = os.path.realpath(tempfile.mkdtemp(prefix="guard-"))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), App)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    app, work = os.path.join(root, "code", "prototypes"), os.path.join(root, ".claude", "state", "sessions")
    routes = os.path.join(app, "src", "routes")
    for path, text in {os.path.join(app, "trial", "g1.json"): json.dumps({**RECORD, **generation}),
                       os.path.join(work, "08", "prototype"): "trial\n",
                       os.path.join(work, "08", "record.json"): json.dumps({"number": "08", "session_id": "s08"}),
                       **{os.path.join(routes, "trial", "g1", n): t for n, t in files.items()}}.items():
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(text)
    try:
        with contextlib.ExitStack() as stack:
            for target, name, value in ((pc, "APP", app), (pc, "ROUTES", routes), (pc, "PORT", server.server_port),
                                        (prototypes, "APP", app), (prototypes, "ROUTES", routes),
                                        (pc.registry, "ROOT", root), (pc.registry, "WORK", work)):
                stack.enter_context(patch.object(target, name, value))
            yield root
    finally:
        server.shutdown()
        server.server_close()
        shutil.rmtree(root, ignore_errors=True)


def refusal() -> str:
    """What the check refuses the round with, or "" when it lets it through."""
    try:
        pc.check("08", "trial", 1, "", [], "", "")
    except SystemExit as stop:
        return str(stop.code)
    return ""


class OwnMenus(unittest.TestCase):
    # Guards: an email prototype, a page inside my page: its own sizes, lights, languages and list of emails.
    def test_each_drawing_bringing_a_switch_of_my_tab_is_refused_and_each_fair_one_passes(self):
        names = [f"v{n}" for n in range(1, len(DRAWINGS) + 1)]
        places = {"size": "Size menu", "look": "Look menu", "language": "one way of a step", "data": "under Fill",
                  "which": "each one a step.", "list": "one on the stage at a time"}
        with made_up({"variations": [{"id": v} for v in names]}, {f"{v}.tsx": v for v in names}):
            said = refusal()
            for v, (drawing, kind, _) in zip(names, DRAWINGS):
                with self.subTest(drawing):
                    mine = [x for x in said.splitlines() if x.startswith(f"trial g1/{v} draws ")]
                    self.assertEqual(len(mine), 1 if kind else 0, mine)
                    if kind:
                        self.assertIn(places[kind], mine[0])

    # Guards: the check reading only the screen a round opens on, so a menu on a later step slipped through.
    def test_a_menu_drawn_only_on_a_later_step_is_refused(self):
        fair = len(DRAWINGS)
        walks = {"who": [{"name": "Company", "steps": ["Code", "Later"]}], "variations": [{"id": f"v{fair}"}]}
        with made_up(walks, {f"v{fair}.tsx": "v"}):
            self.assertIn(f"trial g1/v{fair} draws ", refusal())

    # Guards: our hosted page's four people, 32 steps, opened as 94 pages, its 10 processors full for 80 seconds.
    def test_a_step_two_viewers_walk_is_opened_once(self):
        fair = len(DRAWINGS)
        both = {"who": [{"name": n, "steps": ["Code", "Later"]} for n in ("Company", "Person")],
                "variations": [{"id": f"v{fair}"}]}
        with made_up(both, {f"v{fair}.tsx": "v"}):
            SERVED.clear()
            self.assertIn(f"trial g1/v{fair} draws ", refusal())
            self.assertEqual(sorted(p.split("step=")[1].split("&")[0] for p in SERVED if "step=" in p), ["Code", "Later"])

    def test_a_switch_its_user_truly_has_passes_once_its_record_names_it(self):
        one = {"variations": [{"id": "v1"}]}
        with made_up(one, {"v1.tsx": "v1"}) as root:
            self.assertIn("language switch: english, french", refusal())
            with open(os.path.join(root, "code", "prototypes", "trial", "g1.json"), "w") as f:
                json.dump({**RECORD, **one, "controls": {"language": "The reader picks the page's language."}}, f)
            said, well = pc.check("08", "trial", 1, "", [], "", "")
            self.assertTrue(well, said)
            self.assertIn("kept: its own language switch", said)


class Walked(unittest.TestCase):
    """The flow I ruled: a round is walked from its record alone, at both sizes and in French, and a wrong button fails it."""

    def check(self, *ends, last=False) -> tuple:
        """What the check says of the flow, its step Code holding these ends too; and each picture it leaves, by its time."""
        code, *rest = json.loads(json.dumps(WALKED["steps"]))
        code["ways"][0]["ends"] += ends
        v = WALKED["variations"][0]["id"]
        with made_up({**WALKED, "steps": [code, *rest]}, {f"{v}.tsx": "a flow"}) as root:
            if last:
                pc.prototype_shown.keep(os.path.join(root, "code", "prototypes", "trial"), {f"g1/{v}": pc.MOST - 1})
            said, well = pc.check("08", "trial", 1, "", [], "", "")
            shots = os.path.join(root, ".claude", "state", "sessions", "08", "walk", "prototype", f"trial-g1-{v}")
            kept = {os.path.relpath(os.path.join(here, n), shots): os.stat(os.path.join(here, n)).st_mtime
                    for here, _, names in os.walk(shots) for n in names if n.endswith(".png")}
            return said.splitlines(), well, kept

    def test_each_press_lands_where_its_record_says_and_a_clean_round_keeps_one_picture_a_screen(self):
        said, well, pictures = self.check()
        both = "(1512, 390, 1512 in French, 390 in French)"
        self.assertTrue(well, said)
        self.assertIn(f'walk: Code · Happy path: press "Continue": Done {both}', said)
        self.assertIn(f'walk: Code · Wrong code: press "Continue": Code {both}', said)
        self.assertIn("walk: Company, whole: Code → Done (1512, 390)", said)
        # Each screen its record names, the one it opens on first, at my Mac's size and my phone's; no press's.
        self.assertEqual(sorted(pictures), sorted(f"as-drawn/{k}-{screen}-{w}.png" for k, screen in enumerate(("code", "done", "email"), 1)
                                                  for w in (1512, 390)))

    def test_a_missing_a_faded_and_a_misleading_button_each_fail_the_round_and_keep_their_pictures_first(self):
        said, well, pictures = self.check({"group": "well", "name": "By email", "press": "Email me"}, {"group": "fails", "name": "Faded"},
                                          {"group": "well", "name": "Emailed", "to": "Email"}, last=True)
        self.assertFalse(well)
        wrong = [x for x in said if x.startswith("error: walk: ")]
        self.assertEqual(len(wrong), 3, wrong)
        for one in ('By email (1512, 390): no button "Email me". It shows: Continue', 'Faded (1512, 390): "Continue" stays faded',
                    'Emailed (1512, 390): "Continue" lands on Done, where its record says Email'):
            self.assertTrue(any(one in x for x in wrong), (one, wrong))
        # The last check shown: each faulty press's pictures stay, before every screen's, and no fair press's.
        faulty = {p for p in pictures if p.startswith("code/")}
        self.assertEqual({p.split("/")[1][:2] for p in faulty}, {"03", "04", "05"}, sorted(pictures))
        self.assertEqual(len(pictures) - len(faulty), 6, sorted(pictures))
        self.assertLess(max(pictures[p] for p in faulty), min(t for p, t in pictures.items() if p not in faulty))

    def test_a_repeated_picture_is_kept_once_naming_each_look_it_stands_for(self):
        looks = {**WALKED, "variations": [{"id": "v20", "looks": [{"n": n, "title": n, "group": "A"} for n in ("1", "2")]}]}
        with made_up(looks, {"v20.tsx": "a flow"}) as root:
            said, well = pc.check("08", "trial", 1, "", [], "", "")
            shots = os.path.join(root, ".claude", "state", "sessions", "08", "walk", "prototype", "trial-g1-v20", "as-drawn")
            self.assertTrue(well, said)
            # Both looks draw the same page here: look 2's pictures go, and look 1's name it.
            self.assertEqual(sorted(n for n in os.listdir(shots) if n.endswith(".png")),
                             sorted(f"{k}-{s}-look-1-{w}.png" for k, s in enumerate(("code", "done", "email"), 1) for w in (1512, 390)))
            label = pc.shot_labels.of(pc.shot_labels.read(shots), "2-done-look-1-390.png")
            self.assertIn("Done, look 1, the same as look 2", label["screen"])


class NoDrawing(unittest.TestCase):
    # Guards: a record naming v1 whose file a hook refused, read clean as four pictures of "Not Found", one check spent.
    def test_a_variation_with_no_drawing_is_refused_and_keeps_its_checks(self):
        with made_up({"variations": [{"id": "v1"}]}, {}) as root:
            self.assertIn("trial g1/v1 draws nothing: no drawing stands at its address", refusal())
            self.assertEqual(pc.prototype_shown.kept(os.path.join(root, "code", "prototypes", "trial")).get("g1/v1", 0), 0)


class OneShape(unittest.TestCase):
    """The flow I ruled: every prototype, one button's look or a whole sequence, takes one record shape."""

    def test_each_old_shape_is_refused_naming_the_one_shape_and_one_look_of_one_thing_passes(self):
        whole = {"subject": "trial", "built": [], "variations": [{"id": "v1"}], **RECORD}
        for named, old in (("`viewers`", {"viewers": ["Pays", "Is paid"]}), ("`data`", {"data": ["Empty", "Full"]}),
                           ("`paths`", {"paths": [{"name": "Happy path", "steps": ["Code"]}]}),
                           ("steps with no `ways`", {"steps": [{"name": "Code", "situations": []}]}),
                           ("no `who`, no `steps`", {"who": [], "steps": []})):
            with self.subTest(named), made_up({**whole, **old}, {"v1.tsx": "one button"}):
                self.assertIn(f"old shape: {named}. One shape", refusal())
                self.assertIn(f"old shape: {named}. One shape", pc.prototype_shown.unfit("trial"))
        button = {"who": [{"name": "Reader", "steps": ["Button"]}],
                  "steps": [{"name": "Button", "ways": [{"name": "As drawn", "ends": [{"name": "Empty"}]}]}]}
        with made_up({**whole, **button}, {"v1.tsx": "one button"}):
            self.assertNotIn("old shape", refusal())


class NoTurnEnds(unittest.TestCase):
    """The flow I ruled: no session, Claude or Codex, shows me a round its check never read, or refused."""

    def stop(self, root: str, again: bool, codex: str = "") -> str:
        """What a turn's end is held with, its own hook run as its company runs it, or ""; CODEX is its seat."""
        event = {"hook_event_name": "Stop", "session_id": "s08", "stop_hook_active": again, "last_assistant_message": ""}
        env = {k: v for k, v in os.environ.items() if not k.startswith("CLAUDE")}
        command = ["tools/outside-stop.py", "codex"] if codex else ["hooks/prototype-hold.py"]
        env.update({"LAYER_SESSION": codex, "LAYER_ROOT": root} if codex else {})
        r = subprocess.run([sys.executable, *command], input=json.dumps(event), capture_output=True, text=True,
                           cwd=os.path.join(root, ".claude"), env=env)
        self.assertEqual(r.stderr, "")
        return json.loads(r.stdout)["reason"] if r.stdout.strip() else ""

    def layer(self, root: str) -> None:
        for part in ("hooks", "lib", "tools", "pages"):
            shutil.copytree(os.path.join(CLAUDE, part), os.path.join(root, ".claude", part),
                            ignore=shutil.ignore_patterns("__pycache__", "node_modules", "*-test.py"))
        shutil.copy(os.path.join(CLAUDE, "project.json"), os.path.join(root, ".claude", "project.json"))

    def test_a_round_is_held_until_its_check_reads_it_clean_and_again_once_edited(self):
        fair = f"v{len(DRAWINGS)}"
        with made_up({"variations": [{"id": fair}]}, {f"{fair}.tsx": "one button"}) as root:
            self.layer(root)
            drawing = os.path.join(root, "code", "prototypes", "src", "routes", "trial", "g1", f"{fair}.tsx")
            self.assertIn("never checked", self.stop(root, False))
            self.assertIn("never checked", self.stop(root, False, "08"))
            self.assertEqual(refusal(), "")
            self.assertEqual((self.stop(root, True), self.stop(root, True, "08")), ("", ""))
            # Checked twice, and edited again: read once more for its switches alone, then shown.
            for said in ("", "was checked twice"):
                with open(drawing, "a") as f:
                    f.write("\nand a change")
                self.assertIn("never checked as drawn now", self.stop(root, False))
                self.assertIn(said, refusal())
                self.assertEqual(self.stop(root, True), "")

    def test_a_refused_round_leaves_my_tab_past_three_ends(self):
        with made_up({"variations": [{"id": "v1"}]}, {"v1.tsx": "its own languages"}) as root:
            self.layer(root)
            self.assertIn("language switch", refusal())
            held = [self.stop(root, again) for again in (False, True, True)]
            self.assertTrue(all("language switch" in why for why in held))
            self.assertIn("left my Prototype tab", held[2])
            self.assertEqual((prototypes.subject_of("08"), self.stop(root, True)), ("", ""))

    def test_a_round_codex_claimed_on_a_prototype_claude_holds_holds_codexs_turn(self):
        with made_up({"variations": [{"id": "v1"}]}, {"v1.tsx": "its own languages"}) as root:
            self.layer(root)
            os.makedirs(os.path.join(root, ".claude", "state", "sessions", "23"))
            with open(os.path.join(root, "code", "prototypes", "trial", "g1.claim"), "w") as f:
                f.write("23")
            self.assertIn("never checked", self.stop(root, False, "23"))


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0], *sys.argv[1:]])
