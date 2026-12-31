#!/usr/bin/env python3
"""Reason: a bug that really happened. Check a drawing bringing its own menus is refused, and a fair one passes."""

import contextlib
import http.server
import importlib.util
import io
import json
import os
import shutil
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
  e.textContent = text; if (tag === 'button') e.className = 'btn'; if (fiber) { e.__reactFiber$t = fiber; e.__reactProps$t = {onClick: press}; }
  if (press) e.onclick = press; home.append(e); return e; };
const own = props => wrote('%s', props), real = owner => wrote('%s', {}, owner);
const email = words => { const e = put('iframe', '', own()); e.srcdoc = `<p>${words}</p>`; e.title = words; return e; };
""" % (OWN, REAL)
# Each drawing, by what it draws: the kind of switch it is refused for, or None for a fair one.
DRAWINGS = [
    ("its own languages", "language", "put('button', 'English', own()); put('button', 'Spanish', own());"),
    ("its own sizes", "size", "put('button', 'Computer', own()); put('button', 'Phone', own());"),
    ("its own light and dark", "look", "put('button', 'Light', own()); put('button', 'Dark, as Apple Mail draws it', own());"),
    ("a real button it hands the words", "language",
     "for (const w of ['English', 'Spanish']) put('button', w, real(own({children: w})));"),
    ("a real row of choices it hands the words", "look",
     "for (const w of ['Light', 'Dark']) put('button', w, real(own({options: [{label: 'Light'}, {label: 'Dark'}]})));"),
    ("one button that flips", "look", "const b = put('button', 'Dark', own(), () => { b.textContent = 'Light'; });"),
    ("a menu that opens", "language", "put('button', 'English', own(), () => { put('button', 'Spanish', own()); });"),
    ("its data sets", "data", "for (const w of ['Empty', 'Full']) put('button', w, own());"),
    ("what happens", "which", "for (const w of ['Happy path', 'Wrong code']) put('button', w, own());"),
    ("a list of emails", "list", "email('Confirm your email'); email('A ticket was opened');"),
    ("one email, and a menu of them", "which",
     "const e = email('Confirm your email'); put('button', 'A ticket was opened', own(), () => { e.srcdoc = '<p>Ticket</p>'; });"),
    ("a state under each heading", "list", "put('h2', 'Happy path', own()); put('h2', 'Wrong code', own());"),
    ("our public page, its real language menu", None,
     "const page = own({children: ['The page']}); put('button', 'English', real(page), () => put('button', 'Español', real(page)));"),
    ("a page frozen from a real one", None, "for (const w of ['Light', 'Dark', 'English', 'Spanish']) put('button', w);"),
    ("one email", None, "email('Confirm your email');"),
    ("a field taking a phone", None, "put('label', 'Phone', own()); put('label', 'Mobile', own());"),
    ("a page's own answers", None, "put('button', 'Approve', own()); put('button', 'Decline', own());"),
    ("a page's own tabs", None, "for (const w of ['Teams', 'Projects']) put('button', w, own());"),
    ("one button", None, "put('button', 'Save', own());"),
]
# A flow: its happy path fills Continue and opens Done, its wrong code stays, and three ends lead where its record never says.
FLOW = """const at = () => new URL(location.href), es = navigator.language.startsWith('es');
  document.documentElement.lang = es ? 'es' : 'en';
  const go = step => { const u = at(); u.searchParams.set('step', step); history.replaceState(null, '', u); draw(); };
  const draw = (fill = at().searchParams.get('data')) => { const step = at().searchParams.get('step') || 'Code';
    document.body.replaceChildren(); put('h1', es ? `${step}, en español` : step, own());
    if (step === 'Done') return;
    put('button', es ? 'Continuar' : 'Continue', own(), () => fill === 'Wrong code' ? put('p', 'That code is wrong.', own()) : go('Done')).disabled = fill === 'Faded'; };
  addEventListener('message', e => e.data.proto === 'fill' && draw(e.data.situation)); draw();"""
DRAWINGS.append(("a flow", None, FLOW))
WALKED = {"who": [{"name": "Company", "steps": ["Code", "Done"]}, {"name": "Reader", "steps": ["Email"]}], "changed": ["Code", "Email"], "variations": [{"id": f"v{len(DRAWINGS)}"}],
          "steps": [{"name": "Code", "ways": [{"name": "By text", "press": "Continue", "ends": [
              {"group": "well", "name": "Happy path"}, {"group": "fails", "name": "Wrong code", "stays": True}]}]},
              {"name": "Done", "ways": [{"name": "As drawn", "press": ""}]}, {"name": "Email", "ways": [{"name": "As drawn"}]}]}
RECORD = {"changed": [], "who": [{"name": "Company", "steps": ["Code"]}], "steps": [{"name": "Code", "ways": [
    {"name": "By text", "press": "", "ends": [
        {"group": "well", "name": "Happy path"}, {"group": "fails", "name": "Wrong code"},
        {"group": "well", "name": "Approve", "press": "Approve"}, {"group": "rejected", "name": "Decline", "press": "Decline"}]}]}]}
# A step two viewers walk, after the one they open on.
LATER = {"changed": ["Later"], "who": [{"name": n, "steps": ["Open", "Later"]} for n in ("Company", "Person")],
         "steps": [{"name": s, "ways": [{"name": "As drawn", "press": ""}]} for s in ("Open", "Later")]}


# Each page draws its own words, by the step or the look its address names.
PAGES = """const q = new URL(location.href).searchParams;
  put('h1', q.get('step') === 'Search' || q.get('show') === '2' ? 'Find a file' : q.get('show') === '3' ? 'Your team' : 'Your profile', own());
  put('div', '').style = 'height:9000px'; const far = document.createElement('iframe'); far.loading = 'lazy'; far.src = '/proto/far'; document.body.append(far);"""


SERVED = []
# The look each drawing brings, as a page of 1100's: one colour, one size, one button.
LOOK = ":root { --bg: #000; --dim: #999 }\n.btn { color: var(--dim); font-size: 12px }\n"
BRINGS = 'import look from "../../../../../../.claude/pages/styles/shell.css?inline";\n'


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
            # Once kept, the drawing's address answers with its finished copy: here, a blank one for a broken build.
            if files.get("broken") and os.path.exists(os.path.join(app, "trial", "kept", "g1", f"v{at}.json")):
                return self.wfile.write(b"<!doctype html><body></body>")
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
                       os.path.join(app, "keep-drawn.ts"): "",
                       os.path.join(work, "08", "prototype"): "trial\n",
                       os.path.join(work, "08", "record.json"): json.dumps({"number": "08", "session_id": "s08"}),
                       os.path.join(root, ".claude", "pages", "styles", "shell.css"): LOOK,
                       **{os.path.join(routes, "trial", "g1", n): BRINGS + t for n, t in files.items()}}.items():
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(text)
    try:
        with contextlib.ExitStack() as stack:
            for target, name, value in ((pc, "APP", app), (pc, "ROUTES", routes), (pc, "PORT", server.server_port),
                                        (prototypes, "APP", app), (prototypes, "ROUTES", routes),
                                        (pc.prototype_kept, "APP", app), (pc.prototype_kept, "PORT", server.server_port),
                                        (pc.prototype_proof, "PAGES", os.path.join(root, ".claude", "pages", "styles")),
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
        places = {"size": "Size menu", "look": "Look menu", "language": "Language menu", "data": "shows one case",
                  "which": "a variation of its own", "list": "a variation each"}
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
        with made_up({**LATER, "variations": [{"id": f"v{fair}"}]}, {f"v{fair}.tsx": "v"}):
            self.assertIn(f"trial g1/v{fair} draws ", refusal())

    # Guards: a round of 32 steps, opened as 94 pages, its 10 processors full for 80 seconds.
    def test_a_step_two_viewers_walk_is_opened_once_and_one_the_round_left_alone_never(self):
        fair = len(DRAWINGS)
        for changed, opened in ((None, ["Later"]), ([], [])):
            with self.subTest(changed), made_up({**LATER, "changed": changed, "variations": [{"id": f"v{fair}"}]}, {f"v{fair}.tsx": "v"}):
                SERVED.clear()
                self.assertEqual(f"trial g1/v{fair} draws " in refusal(), bool(opened))
                self.assertEqual([p.split("step=")[1].split("&")[0] for p in SERVED if "step=" in p], opened)

    # Guards: six docs pages named as looks in no group, five of them opened by no press, and the check clean. A frame
    # that never loads, far down the page, held a check for eight minutes.
    def test_a_page_or_a_look_no_press_opens_is_refused_by_name(self):
        DRAWINGS.append(("a page a step", None, PAGES))
        self.addCleanup(DRAWINGS.pop)
        v = f"v{len(DRAWINGS)}"
        steps = [{"name": s, "ways": [{"name": "As drawn", "press": ""}]} for s in ("Profile", "Search", "Team")]
        look = lambda n, title: {"n": n, "title": title}
        for what, walked, parts, wrong in (
                ("nobody walks it", ["Profile", "Search"], [], ["no press of mine opens its page Team: nobody in `who` walks it."]),
                ("the drawing never reads it", ["Profile", "Search", "Team"], [], ["its page Team opens Profile again"]),
                ("a page named as a look", ["Profile", "Search"], [look("1", "Profile"), look("2", "The search"), look("3", "Team")],
                 ["its look 2, The search, is its page Search", "its look 3, Team, stands on no page"]),
                ("a page a step, and a part of one", ["Profile", "Search"], [look("1", "Profile")], [])):
            held = steps if len(walked) > 2 or "nobody" in what else steps[:2]
            with self.subTest(what), made_up({"changed": None, "who": [{"name": "Reader", "steps": walked}], "steps": held,
                                              "variations": [{"id": v, "looks": parts}]}, {f"{v}.tsx": "v"}):
                said = refusal()
                for words in wrong:
                    self.assertIn(words, said)
                self.assertEqual(bool(said), bool(wrong), said)

    def test_a_switch_its_user_truly_has_passes_once_its_record_names_it(self):
        one = {"variations": [{"id": "v1"}]}
        with made_up(one, {"v1.tsx": "v1"}) as root:
            self.assertIn("language switch: english, spanish", refusal())
            with open(os.path.join(root, "code", "prototypes", "trial", "g1.json"), "w") as f:
                json.dump({**RECORD, **one, "controls": {"language": "The reader picks the page's language."}}, f)
            said, well = pc.check("08", "trial", 1, "", [], "", "")
            self.assertTrue(well, said)
            self.assertIn("kept: its own language switch", said)


# Wrong on each line of the checklist, then the same drawing in my look.
WRONG = """const css = `
.walk { --bg: var(--surface); color: #f59e0b; border: 1px solid color-mix(in srgb, var(--bg) 55%, var(--dim)) }
.walk p { font-size: 19px; font-family: Arial }
.walk i { color: var(--mint) }
`;"""
RIGHT = "const css = `.walk p { color: var(--dim); font-size: 12px }`;"
CARD = """const b = put('button', 'A card of its own', own()); b.className = 'card';
  put('p', 'Words running past the right edge of it', own()).style = 'width:50px;overflow:hidden;white-space:nowrap';"""
FAIR = "put('button', 'Save', own());"


class Checklist(unittest.TestCase):
    """The flow I ruled: a round shows once a script proved its colours, its fonts, its components, its words and my notes."""

    # Guards: a page of 1100's that reached me in colours of its own, its check clean.
    def test_a_round_failing_a_line_is_refused_by_name_and_one_in_my_look_passes_counted(self):
        DRAWINGS.extend([("made up", None, CARD), ("in my look", None, FAIR)])
        self.addCleanup(lambda: DRAWINGS.__delitem__(slice(-2, None)))
        bad, good = f"v{len(DRAWINGS) - 1}", f"v{len(DRAWINGS)}"
        with made_up({"variations": [{"id": bad}]}, {f"{bad}.tsx": "the first round"}) as root:
            app = os.path.join(root, "code", "prototypes")

            def put(v: str, text: str, **record) -> None:
                for path, words in ((os.path.join(app, "trial", "g2.json"), json.dumps(
                        {**RECORD, "changed": ["Code"], "steps": [{"name": "Code", "ways": [{"name": "As drawn", "press": ""}]}],
                         "variations": [{"id": v}], **record})),
                                    (os.path.join(app, "src", "routes", "trial", "g2", f"{v}.tsx"), BRINGS + text)):
                    os.makedirs(os.path.dirname(path), exist_ok=True)
                    with open(path, "w") as f:
                        f.write(words)

            def refused() -> str:
                with self.assertRaises(SystemExit) as stop:
                    pc.check("08", "trial", 2, "", [], "", "")
                return str(stop.exception.code)
            with open(os.path.join(app, "trial", prototypes.NOTES), "w") as f:
                json.dump({"sent": [{"on": 1, "words": "1. Make the button smaller.\n2. The title is hard to read."}]}, f)
            notes = [{"said": "Make the button smaller.", "answer": "It is 12px."},
                     {"said": "The title is hard to read.", "answer": "It is white."}]
            put(bad, WRONG, notes=notes[:1])
            said = refused()
            for line in (f"{bad}.tsx:3 --bg is my colour, given another value: var(--surface)", "#f59e0b is a colour typed here",
                         "color-mix(in srgb, var(--bg) 55%, var(--dim)) is a mix typed here", "19px is none of my type sizes",
                         "Arial is none of my faces", "--mint is no colour of mine",
                         'button.card is no component of mine: "A card of its own"',
                         'its words are cut: "Words running past the right edge of it', 'no answer to "2 the title is hard to read"'):
                self.assertIn(line, said)
            self.assertIn("is no component of mine", pc.prototype_shown.unfit("trial"))
            put(good, RIGHT, notes=[*notes, {"said": "Paint it red.", "answer": "Red."}])
            self.assertIn('a note I never wrote: "Paint it red."', refused())
            put(good, RIGHT, notes=notes)
            said, well = pc.check("08", "trial", 2, "", [], "", "")
            self.assertTrue(well, said)
            self.assertIn(f"{good} · checklist: 1 of 1 colours and 1 of 1 fonts from 1100’s look · components: .btn · words fit at "
                          "2 sizes · 2 of 2 notes answered", said)
            self.assertEqual(pc.prototype_shown.unfit("trial"), "")


def taken(root: str, nn: str = "08") -> list:
    """Each picture session NN's Screenshots tab holds."""
    return sorted(n for _, _, names in os.walk(os.path.join(root, ".claude", "state", "sessions", nn, "walk")) for n in names if n.endswith(".png"))


JUDGED = ["01-code-mac-en.png", "01-code-phone-en.png", "02-email-mac-en.png", "02-email-phone-en.png"]


class Walked(unittest.TestCase):
    """The flow I ruled: a draft is walked from its record alone, where it changed, each press once; its lock-in, whole, once."""

    def check(self, *ends, **record) -> tuple:
        """What the check says of the flow, its step Code holding these ends too; and each picture it leaves."""
        code, *rest = json.loads(json.dumps(WALKED["steps"]))
        code["ways"][0]["ends"] += ends
        with made_up({**WALKED, "steps": [code, *rest], **record}, {f"{WALKED['variations'][0]['id']}.tsx": "a flow"}) as root:
            said, well = pc.check("08", "trial", 1, "", [], "", "")
            return said.splitlines(), well, taken(root)

    def test_a_draft_tries_each_press_once_and_pictures_what_i_see_first_and_the_changed_part(self):
        said, well, pictures = self.check()
        self.assertTrue(well, said)
        self.assertIn('walk: Code · Happy path: press "Continue": Done (1512)', said)
        self.assertIn('walk: Code · Wrong code: press "Continue": Code (1512)', said)
        self.assertFalse([x for x in said if "whole" in x])
        self.assertEqual(pictures, JUDGED)
        self.assertTrue(said[-1].startswith("Open the 4 pictures named above, and no other."), said[-1])

    def test_each_different_fault_fails_the_round_and_is_pictured_once_four_at_most(self):
        ends = [{"group": "well", "name": "By email", "press": "Email me"}, {"group": "fails", "name": "Faded"},
                {"group": "well", "name": "Emailed", "to": "Email"}]
        said, well, pictures = self.check(*ends)
        self.assertFalse(well)
        wrong = [x for x in said if x.startswith("error: walk: ")]
        self.assertEqual(len(wrong), 3, wrong)
        for one in ('By email (1512): no button "Email me". It shows: Continue', 'Faded (1512): "Continue" stays faded',
                    'Emailed (1512): "Continue" lands on Done, where its record says Email'):
            self.assertTrue(any(one in x for x in wrong), (one, wrong))
        faults = [f"{n:02d}-code-fault-mac-en.png" for n in (5, 6, 7, 8)]
        self.assertEqual(pictures, [*JUDGED, *faults[:3]])
        more = [{"group": "well", "name": w, "press": w} for w in ("Call me", "Write me", "Visit me")]
        said, _, pictures = self.check(*ends, *more)
        self.assertEqual(len([x for x in said if x.startswith("error: walk: ")]), 6)
        self.assertEqual(pictures, [*JUDGED, *faults])

    # Guards: 386 pictures of one drawing whose map alone had changed, its record naming no changed step.
    def test_a_later_round_naming_no_change_opens_no_browser_and_one_naming_it_replaces_the_older_rounds_pictures(self):
        v = WALKED["variations"][0]["id"]
        with made_up(WALKED, {f"{v}.tsx": "a flow"}) as root:
            app, sessions = os.path.join(root, "code", "prototypes"), os.path.join(root, ".claude", "state", "sessions")
            old = os.path.join(sessions, "12", "walk", "prototype", "trial", "g1-v1")
            os.makedirs(old)
            open(os.path.join(old, "01-code-mac-en.png"), "w").close()
            shutil.copytree(os.path.join(app, "src", "routes", "trial", "g1"), os.path.join(app, "src", "routes", "trial", "g2"))

            def second(changed) -> str:
                with open(os.path.join(app, "trial", "g2.json"), "w") as f:
                    json.dump({**RECORD, **WALKED, "changed": changed, "notes": [{"said": "Bigger.", "answer": "It is."}]}, f)
                SERVED.clear()
                try:
                    return pc.check("08", "trial", 2, "", [], "", "")[0]
                except SystemExit as stop:
                    return str(stop.code)
            for changed, why in ((None, "names nothing in `changed`"), ([], "names nothing in `changed`"), (["The map"], "no step of it in `changed`: The map")):
                with self.subTest(changed):
                    self.assertIn(why, second(changed))
                    self.assertEqual((SERVED, len(taken(root, "12"))), ([], 1))
            self.assertIn("Open the 4 pictures", second(["Email"]))
            self.assertEqual((taken(root), taken(root, "12")), (JUDGED, []))

    def test_a_locked_winner_is_checked_whole_once_with_no_picture(self):
        both = "(1512, 390, 1512 in Spanish, 390 in Spanish)"
        with made_up({**WALKED, "locked": True}, {f"{WALKED['variations'][0]['id']}.tsx": "a flow"}) as root:
            said, well = pc.check("08", "trial", 1, "", [], "", "")
            self.assertTrue(well, said)
            for line in (f'walk: Code · Happy path: press "Continue": Done {both}', f'walk: Code · Wrong code: press "Continue": Code {both}',
                         "walk: Company, whole: Code → Done (1512, 390)", "words fit at 13 sizes"):
                self.assertIn(line, said)
            self.assertEqual(taken(root), [])
            SERVED.clear()
            said, well = pc.check("08", "trial", 1, "", [], "", "")
            self.assertEqual((well, SERVED), (True, []), said)

    def test_a_locked_winner_cut_at_a_size_no_draft_tried_is_refused_pictured_and_mended_where_it_failed_alone(self):
        DRAWINGS.append(("cut on the smallest phone", None, FLOW + " if ((at().searchParams.get('step') || 'Code') === 'Email' && !window.mended) "
                         "put('p', 'A line too wide for it', own()).style = 'width:350px;white-space:nowrap;text-align:right';"))
        self.addCleanup(DRAWINGS.pop)
        v = f"v{len(DRAWINGS)}"
        record = {**WALKED, "variations": [{"id": v}]}
        with made_up(record, {f"{v}.tsx": "a flow"}):
            self.assertEqual(refusal(), "")
        with made_up({**record, "locked": True}, {f"{v}.tsx": "a flow"}) as root:
            self.assertIn('its words are cut: "A line too wide for it"', refusal())
            pictures = taken(root)
            self.assertTrue(0 < len(pictures) <= 4 and all("-email-fault-phone-small" in p for p in pictures), pictures)
            DRAWINGS[-1] = ("mended", None, FLOW)
            with open(os.path.join(root, "code", "prototypes", "src", "routes", "trial", "g1", f"{v}.tsx"), "a") as f:
                f.write("\nmended")
            SERVED.clear()
            said, well = pc.check("08", "trial", 1, "", [], "", "")
            self.assertTrue(well, said)
            self.assertFalse([p for p in SERVED if "step=Done" in p], "a screen that passed was opened again")
            self.assertEqual(taken(root), [])

    def test_a_clean_round_whose_finished_copy_is_blank_is_refused_and_leaves_no_copy_no_picture_and_no_check_spent(self):
        v = WALKED["variations"][0]["id"]
        for broken in ("", "yes"):
            with self.subTest(broken or "whole"), made_up(WALKED, {f"{v}.tsx": "a flow", **({"broken": broken} if broken else {})}) as root:
                home, shots = os.path.join(root, "code", "prototypes", "trial"), os.path.join(root, ".claude", "state", "sessions", "08", "walk")
                said = refusal()
                pictures = [n for _, _, names in os.walk(shots) for n in names if n.endswith(".png")]
                self.assertEqual("nothing drew" in said, bool(broken), said)
                self.assertEqual(os.path.exists(pc.prototype_kept.record("trial", 1, v)), not broken)
                self.assertEqual(bool(pictures), not broken, pictures)
                self.assertEqual(pc.prototype_shown.kept(home).get(f"g1/{v}", 0), 0 if broken else 1)
                self.assertEqual("never checked" in pc.prototype_shown.unfit("trial"), bool(broken))

    def test_a_first_round_of_two_looks_pictures_both_each_labelled(self):
        looks = {**WALKED, "changed": None, "variations": [{"id": "v20", "looks": [{"n": n, "title": n, "group": "A"} for n in ("1", "2")]}]}
        with made_up(looks, {"v20.tsx": "a flow"}) as root:
            said, well = pc.check("08", "trial", 1, "", [], "", "")
            shots = os.path.join(root, ".claude", "state", "sessions", "08", "walk", "prototype", "trial", "g1-v20")
            self.assertTrue(well, said)
            self.assertEqual(taken(root), [f"0{n}-code-look-{n}-{w}-en.png" for n in (1, 2) for w in ("mac", "phone")])
            file = os.path.join(shots, "02-code-look-2-phone-en.png")
            label = pc.shot_labels.of(pc.shot_labels.read(shots), os.path.basename(file), file)
            self.assertEqual((label["kind"], label["site"]), ("Prototype", "trial"))
            self.assertIn("Code, look 2", label["screen"])


MENU = """const menu = (words, open) => { const b = put('button', words, own(), () => { b.setAttribute('aria-expanded', b.ariaExpanded !== 'true'); open(b); });
  b.setAttribute('aria-expanded', 'false'); };
"""


class Menus(unittest.TestCase):
    # Guards: a menu that crashed under my own press, on a round its check had read clean.
    def test_each_menu_is_opened_and_one_that_crashes_or_stays_shut_refuses_the_round(self):
        DRAWINGS.extend([
            ("a menu that crashes", None, MENU + "menu('Zoom', () => {}); menu('Layout', () => { null.contains(1); });"),
            ("a menu that stays shut", None, "const b = put('button', 'Layout', own()); b.setAttribute('aria-expanded', 'false');"),
            ("menus that open", None, MENU + "menu('Zoom', () => {}); menu('Layout', () => {});")])
        self.addCleanup(lambda: DRAWINGS.__delitem__(slice(-3, None)))
        last = len(DRAWINGS)
        for n, said in ((last - 2, 'its menu "Layout" breaks when pressed: '), (last - 1, 'its menu "Layout" does not open'), (last, "")):
            with self.subTest(DRAWINGS[n - 1][0]), made_up({"variations": [{"id": f"v{n}"}]}, {f"v{n}.tsx": "v"}) as root:
                got = refusal()
                self.assertIn(said, got)
                self.assertEqual(bool(got), bool(said), got)
                self.assertNotIn('"Zoom"', got)
                self.assertEqual(any("-fault-" in p for p in taken(root)), bool(said))
                self.assertIn(said, pc.prototype_shown.unfit("trial"))


class FourPictures(unittest.TestCase):
    # Guards: 82 pictures left of one round, where I judge it on four.
    def test_a_fifth_picture_no_fault_explains_refuses_the_round(self):
        v = WALKED["variations"][0]["id"]
        with made_up(WALKED, {f"{v}.tsx": "a flow"}) as root:
            self.assertEqual(refusal(), "")
            home = os.path.join(root, ".claude", "state", "sessions", "08", "walk", "prototype", "trial", f"g1-{v}")
            put = lambda name: open(os.path.join(home, name), "w").close()
            put("05-code-fault-mac-en.png")
            self.assertEqual(refusal(), "")
            put("05-map-mac-en.png")
            said = f"trial g1/{v} holds 5 pictures no fault explains, four at most"
            self.assertIn(said, refusal())


class Named(unittest.TestCase):
    # Guards: a step named "On a phone" refused, its drawer left renaming what I had named.
    def test_a_screen_whose_name_ends_on_a_size_is_checked_under_its_own_name(self):
        v = WALKED["variations"][0]["id"]
        steps = [WALKED["steps"][0], WALKED["steps"][1], {"name": "On a phone", "ways": [{"name": "As drawn"}]}]
        who = [WALKED["who"][0], {"name": "Reader", "steps": ["On a phone"]}]
        with made_up({**WALKED, "who": who, "steps": steps, "changed": ["Code", "On a phone"]}, {f"{v}.tsx": "a flow"}) as root:
            self.assertEqual(refusal(), "")
            self.assertIn("02-on-a-phone-screen-mac-en.png", taken(root))


class Waits(unittest.TestCase):
    # Guards: a check waiting three minutes in line, its session saying no end to it.
    def test_a_wait_in_line_is_said_with_its_end(self):
        import heavy
        with tempfile.TemporaryDirectory() as home:
            door = os.path.join(home, "door.mjs")
            with open(door, "w") as f:
                f.write("process.stdin.on('end', () => process.exit(0)).resume();\n"
                        "console.error('test-limit: a hidden browser of session 08 waits for the run ahead of it.');\n"
                        "setTimeout(() => console.log('yours x'), 300);\n")
            lines = ["2026-01-05 10:00:00 · waits for the run ahead of it · a hidden browser of session 07",
                     "2026-01-05 10:00:40 · takes its turn · a hidden browser of session 07 · calm",
                     # One that died waiting says nothing of the next.
                     "2026-01-05 11:00:00 · waits for the run ahead of it · a hidden browser of session 07",
                     "2026-01-05 12:00:00 · takes its turn · a hidden browser of session 07 · calm"]
            for log, end in ((lines, r"its turn comes about \d\d:\d\d, 40 seconds after it asked, the middle of the last 1 wait"),
                             ([], "when its turn comes is unknown: no wait like it was timed")):
                with open(os.path.join(home, "log"), "w") as f:
                    f.write("\n".join(log) + "\n")
                err = io.StringIO()
                with self.subTest(end), patch.object(heavy, "DOOR", door), patch.object(heavy, "LOG", os.path.join(home, "log")), \
                        patch.dict(os.environ), contextlib.redirect_stderr(err):
                    os.environ.pop(heavy.HELD, None)
                    with heavy.turn("a hidden browser"):
                        pass
                    self.assertIn("waits for the run ahead of it.", err.getvalue())
                    self.assertRegex(err.getvalue(), end)


class NoWait(unittest.TestCase):
    # Guards: a round whose check waited nine minutes in my Mac's line, for one minute of work.
    def test_a_round_takes_no_turn_in_line_and_a_lock_ins_whole_check_takes_one(self):
        import heavy
        spec = importlib.util.spec_from_file_location("prototype_tool", os.path.join(CLAUDE, "tools", "prototype.py"))
        tool = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(tool)

        def check(*_):
            with heavy.turn("a hidden browser"):
                return "", True
        for winner, turns in (("", []), ("g1/v1", ["a hidden browser"])):
            took = []
            with self.subTest(winner), patch.object(tool, "APP", CLAUDE), patch.object(tool, "winner", lambda _: winner), \
                    patch.object(pc, "check", check), patch.object(heavy, "INSIDE", []), \
                    patch.object(heavy, "taken", lambda what, told: took.append(what)), \
                    patch.object(sys, "argv", ["prototype.py", "check", "08", "trial", "g1"]), contextlib.redirect_stdout(io.StringIO()):
                with self.assertRaises(SystemExit) as stop:
                    tool.main()
                self.assertEqual((stop.exception.code, took), (0, turns))


class AlmanacLook(unittest.TestCase):
    # Guards: a drawing of the almanac refused for 1100's own greys and button, which the almanac borrows whole.
    def test_a_drawing_wearing_the_almanacs_look_takes_the_looks_it_borrows(self):
        with made_up({"variations": [{"id": "v1"}]}, {}) as root:
            look, home = os.path.join(root, "code", "almanac", "src", "look.ts"), os.path.join(root, "code", "prototypes", "src", "routes", "trial", "g1")
            for path, text in ((look, 'import shell from "../../../.claude/pages/styles/shell.css?inline";\n'),
                               (os.path.join(home, "v1.tsx"), 'import { LOOK } from "../../../../../almanac/src/look.ts";\n'
                                                              "const css = `.a { color: var(--dim) } .b { color: #f59e0b }`;\n")):
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path, "w") as f:
                    f.write(text)
            with patch.object(pc.prototype_proof, "ALMANAC", look):
                wrong, _ = pc.prototype_proof.proof("trial", 1, "v1", {}, [])
                self.assertEqual(wrong, ["v1.tsx:2 #f59e0b is a colour typed here, none of mine"])
                self.assertIn(".btn", pc.prototype_proof.rules("trial", 1, "v1"))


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
        for named, old in (("`viewers`", {"viewers": ["Sends", "Receives"]}), ("`data`", {"data": ["Empty", "Full"]}),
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


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0], *sys.argv[1:]])
