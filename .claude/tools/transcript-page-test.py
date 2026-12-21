#!/usr/bin/env python3
"""Check the transcript page: its refusals, and its page in WebKit and Chromium."""

import argparse
import importlib.util
import json
import os
import re
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("transcript_page_test", os.path.join(HERE, "transcript-page.py"))
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)
import follow  # noqa: E402
import live  # noqa: E402
import panes  # noqa: E402
import registry  # noqa: E402
import serve  # noqa: E402
import successor  # noqa: E402
import trial  # noqa: E402

HELP = """
Presses: a .env file never copied, a dialog's plain Send and an empty Send refused.

Browser: a server on this session's port, 11NN, draws the made-up transcript on the contract, as a program of
its own. Each engine checks:

  My unsent words come back after 1100 dies mid-word, show under no other session on the same number, and are
  gone once sent.

  transcript-page-test.py [NN] [Browser]

NN is this session's number, 12 when none is given. advisor-page-test.py serves its own page through this
file's server.
"""
if {"-h", "--help"} & set(sys.argv[1:]):
    argparse.ArgumentParser(prog="transcript-page-test.py", description=__doc__, epilog=HELP,
                            formatter_class=argparse.RawDescriptionHelpFormatter).parse_args(["-h"])
NN = next((a for a in sys.argv[1:] if re.fullmatch(r"\d{2}", a)), "12")
PORT = 1100 + int(NN) + serve.ports.SHIFT
SKILL = f"transcript-page-test-{NN}"
SERVING = "serve" in sys.argv[1:]


class CopyFileTest(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.TemporaryDirectory()
        self.addCleanup(self.root.cleanup)
        p = patch.object(tool.registry, "ROOT", self.root.name)
        p.start()
        self.addCleanup(p.stop)
        os.makedirs(os.path.join(self.root.name, "code"))
        for name in ("code/.env", "code/.env.example"):
            with open(os.path.join(self.root.name, name), "w") as f:
                f.write("words")

    # Guards: a .env file's secrets copied off the transcript page by Copy file.
    def test_a_env_file_is_refused(self):
        for name in ("code/.env", "code/.env.example"):
            self.assertIsNone(tool.filed(name))
            self.assertNotIn("Copy file", tool.handoff("file", "", name))
        os.symlink(os.path.join(self.root.name, "code/.env"), os.path.join(self.root.name, "code/plain.txt"))
        self.assertIsNone(tool.filed("code/plain.txt"))


class WarningTest(unittest.TestCase):
    # Guards: a warning drew Copy, Type and Send under "Never type" and its command; one press could run it.
    def test_no_button_after_a_warning(self):
        for lead in ("Never type", "never type", "Do not type", "do not type", "Don't type", "Don\u2019t type",
                     "Not type", "I never type", "You must not type"):
            self.assertEqual(tool.handed(f"{lead} `/9-stop` in session 10."), [], lead)
            self.assertEqual(tool.handed(f"{lead} `/9-stop`."), [], lead)

    def test_the_same_buttons_after_a_true_hand_off(self):
        self.assertEqual(tool.handed("Type `/9-stop`."), [("type", "", "/9-stop")])
        self.assertEqual(tool.handed("Type `/9-stop` in session 20."), [("type", "20", "/9-stop")])
        self.assertEqual(tool.handed("Never type it. Then type `/9-stop` here."), [("type", "", "/9-stop")])


class HandOffTest(unittest.TestCase):
    # Guards: words for another session in a code fence drew no Copy, Type or Send.
    def test_a_fence_under_its_send_line_draws_the_buttons(self):
        words = [("p", "Send to session 02."), ("paste", ("02", "Go on."))]
        self.assertEqual(tool.blocks("Send to session 02.\n\n```\nGo on.\n```"), words)
        self.assertEqual(tool.blocks(f"Send to session 02.\n\n{tool.START}\n\nGo on.\n\n{tool.END}"), words)
        self.assertEqual(tool.blocks("Run this.\n\n```\nls\n```")[1], ("pre", "ls"))


class RefusedTest(unittest.TestCase):
    """Send while a dialog waits, plain=yes, or with no words: refused."""

    def send(self, **extra):
        form = {"act": ["send"], "text": ["Go on"], **{k: [v] for k, v in extra.items()}}
        with patch.object(tool, "status", return_value="waiting"), \
                patch.object(tool.page, "typable", return_value=("", {}, "pane-5")) as typable, \
                patch.object(tool.serve, "Typing", side_effect=lambda f: f) as typing, \
                patch.object(tool, "amend", return_value="") as amend:
            said = tool.take("05", form)
            if callable(said):
                said = said()
        return said, typable.called, typing.called, amend.called

    def press(self, form):
        with patch.object(tool.page, "typable") as typable:
            said = tool.take("05", {k: [v] for k, v in form.items()})
        self.assertFalse(typable.called)
        return said

    # Guards: words typed into a session's waiting question by a sender that cannot see it;
    # a bare Return typed into a session's pane by an empty Send.
    def test_a_plain_send_at_a_question_or_an_empty_send_types_nothing(self):
        self.assertEqual(self.send(plain="yes"),
                         ("Session 05 has a question open; answer it first.", False, False, False))
        self.assertEqual(self.press({"act": "send", "text": "  "}),
                         "There were no words or files to send. Nothing was typed.")


# ---- the made-up states, one name each ------------------------------------------

# The second session on 05's number, after the first stopped.
OTHER = "00000000-0000-4000-8000-000000000095"
# How many lines of trial.spoken() state "a" keeps: its first turns only.
EARLY = 12


def lines(sid: str, title: str, working: bool = False, cut: int = 0) -> str:
    said = trial.spoken(sid, title, working)
    return "".join(json.dumps(x) + "\n" for x in (said[:cut] if cut else said))


def stand(w, name: str) -> None:
    """Stand-in 05, and the advisor 01, as state `name` holds them."""
    # a: its first turns; b: its whole transcript; c: working again, a line of mine unanswered; d: whole, with
    # its status line; n: another session on its number, newly started. The advisor's own: f, 01 follows 05;
    # g, 01 also drives 11; l, 01's list names 05 alone.
    if name == "n":
        rec = w.session("05", "trial")
        heard = os.path.join(os.path.dirname(rec["transcript"]), OTHER + ".jsonl")
        registry.rewrite(heard, lines(OTHER, "05-fresh", cut=2))
        w.held["05"] = {**rec, "session_id": OTHER, "title": "05-fresh", "transcript": heard}
        registry.rewrite(os.path.join(w.work, "05", registry.RECORD), json.dumps(w.held["05"], indent=2) + "\n")
        with open(os.path.join(w.account, "sessions", "40005.json")) as f:
            d = json.load(f)
        registry.rewrite(os.path.join(w.account, "sessions", "40005.json"),
                         json.dumps({**d, "sessionId": OTHER, "name": "05-fresh"}))
        return
    if name in "abcd":
        rec = w.session("05", "trial", "busy" if name == "c" else "idle")
        registry.rewrite(rec["transcript"], lines(rec["session_id"], rec["title"], name == "c",
                                                  EARLY if name == "a" else 0))
        status = os.path.join(w.work, "05", registry.STATUSLINE)
        if name == "d":
            registry.rewrite(status, "Opus 5.5 · 40% context\nwork · 3 files changed\n")
        elif os.path.exists(status):
            os.remove(status)
        return
    if name == "f":
        follow.take("01", "05", "its report", "it stops")
    elif name == "g":
        successor.take("01", ["11"], "the port")
    elif name == "l":
        tool.advisor.keep_list("01", ["05"])
    elif name == "0":
        for p in (follow.path("01"), successor.path("01"), os.path.join(w.work, "01", tool.advisor.LIST)):
            if os.path.exists(p):
                os.remove(p)


# ---- the page in both engines ----------------------------------------------------

# A page as it stands, node by node: what a fresh draw and a changed one must agree on.
SNAP = r"""
const snap = p => p.evaluate(() => {
  const walk = n => n.nodeType === 3 ? n.data : n.nodeType !== 1 ? null
    : [n.tagName, [...n.attributes].filter(a => !['style', 'class', 'data-busy', 'data-got'].includes(a.name))
         .map(a => a.name + '=' + a.value).sort(),
       [...n.classList].sort(), n.style ? n.style.cssText : '', n.matches('input, textarea') ? n.value : null,
       [...n.childNodes].map(walk).filter(x => x !== null)];
  return JSON.stringify(walk(document.getElementById('tx')));
});
const state = name => post('/trial/state', {name});
const typedLine = async () => (await fetch(base + '/trial/said')).text();
const said = (name, held, seen) => console.log(JSON.stringify({engine: ENGINE, name, held: !!held, seen}));
let ENGINE = '';
// The page stands: 1100's last picture in place, nothing fetched.
const settled = async (p, check) => {
  await p.waitForFunction(c => !!document.getElementById('tx') && !('busy' in (document.getElementById('watch') || {dataset: {}}).dataset)
    && (!c || document.querySelector(c)), check || '', {timeout: 8000});
  await wait(500);
};
const opener = context => async () => {
  const p = await context.newPage();
  p.loads = 0;
  p.on('request', r => { if (r.isNavigationRequest() && r.frame() === p.mainFrame()) p.loads++; });
  return p;
};
"""

BROWSERS = trial.SERVER + SNAP + r"""
const url = base + '/p/transcript/05';

(async () => {
  for (const engine of engines) {
    ENGINE = engine.name();
    const browser = await engine.launch({headless: true});
    // My unsent words, on a device of their own: back after 1100 dies
    // mid-word, shown under no other session on the same number, back
    // under their own, and gone once sent.
    const own = await browser.newContext({viewport: {width: 1000, height: 760}});
    await state('b');
    const d = await opener(own)();
    await d.goto(url);
    await settled(d);
    await d.click('#words');
    await d.keyboard.type('Keep these words');
    await die(1);
    await up();
    await d.reload();
    await settled(d);
    const back = await d.evaluate(() => document.getElementById('words').value);
    await state('n');
    await d.waitForFunction(() => document.getElementById('tx').dataset.t.startsWith('00000000-0000-4000-8000-000000000095'), null, {timeout: 8000});
    await settled(d);
    const other = await d.evaluate(() => document.getElementById('words').value);
    await state('b');
    await d.waitForFunction(() => !document.getElementById('tx').dataset.t.startsWith('00000000-0000-4000-8000-000000000095'), null, {timeout: 8000});
    await d.reload();
    await settled(d);
    const again = await d.evaluate(() => document.getElementById('words').value);
    await d.focus('#words');
    await d.keyboard.press('Enter');
    await d.waitForFunction(() => document.getElementById('words').value === '', null, {timeout: 8000}).catch(() => {});
    await wait(300);
    const line = await typedLine();
    const left = await d.evaluate(() => Object.keys(localStorage).filter(k => k.startsWith('draft:') && k.endsWith(':words')).length);
    await d.reload();
    await settled(d);
    const after = await d.evaluate(() => document.getElementById('words').value);
    said('drafts', back === 'Keep these words' && other === '' && again === 'Keep these words' && line === 'Keep these words'
         && left === 0 && after === '',
         `after 1100 died: "${back}"; another session on 05: "${other}"; the first one again: "${again}"; `
         + `Return typed "${line}", ${left} draft left, and a reload shows "${after}"`);
    await own.close();
    await browser.close();
  }
})().catch(e => { console.error(e); process.exit(1); });
"""

NAMES = {"fresh": "A changed page, put in place, equals the page drawn fresh",
         "drafts": "My unsent words", "panel": "The panel"}


def serving(tmp: str) -> None:
    """The made-up folder on the contract, its parts, and the test's own presses, beside an advisor, 01."""
    # Each line typed into a pane is kept for /trial/said.
    typed = []
    with trial.world() as w, patch.object(panes, "say", lambda pane, line, **more: typed.append(line) or True):
        tool.ENDED.clear()
        w.session("01", "advisor")
        table = live.Table([tool.LIVE])
        sub = re.compile(serve.address("transcript", r"(\d{2})") + r"(/[\w/-]+)")

        def old_route(at: str):
            bare, _, query = at.partition("?")
            if m := sub.fullmatch(bare):
                got = tool.answer(m.group(1), m.group(2), query)
                if got is not None:
                    return got
            if bare == "/trial/said":
                return (typed[-1] if typed else "").encode(), "text/plain; charset=utf-8"
            return b"Nothing lives at this address.\n", "text/plain; charset=utf-8", 404

        def old_take(form: dict, at: str) -> str:
            if at == "/trial/state":
                stand(w, form["name"][0])
                return ""
            if at == "/trial/die":
                trial.die(tmp, form["down"][0])
            return "Nothing at this address takes a press."

        serve.run(SKILL, PORT, lambda: "home", recheck=1, **table.riding(route=old_route, take=old_take))


def run_browsers(script: str, here: str, names: dict) -> tuple:
    """`script` in both engines against this file's server: each check seen, how the run ended, any engine missing, the server's log."""
    tmp = tempfile.mkdtemp(prefix="transcript-page-test-")
    try:
        with trial.kept_up([sys.executable, os.path.abspath(__file__), NN, "serve", tmp], PORT, tmp):
            r = trial.browsers(script, {"TRIAL_BASE": f"http://127.0.0.1:{PORT}"})
        with open(os.path.join(tmp, "server.log"), errors="replace") as f:
            logged = f.read()
    finally:
        shutil.rmtree(os.path.dirname(serve.pidfile(SKILL)), ignore_errors=True)
        shutil.rmtree(tmp, ignore_errors=True)
    seen = [json.loads(line) for line in r.stdout.splitlines() if line.startswith("{")]
    for s in seen:
        print(("" if s["held"] else "FAILED: ") + f"{names[s['name']]}, in {s['engine']}: {s['seen']}.", flush=True)
    missing = [line.split()[0] for line in r.stdout.splitlines() if line.endswith(" missing")]
    return seen, r.stderr.strip()[-1500:] if r.returncode else "", missing, logged


class Engines(unittest.TestCase):
    """A page in each engine: one run, then each check read."""
    SCRIPT = BROWSERS

    @classmethod
    def setUpClass(cls):
        cls.seen, cls.ended, cls.missing, cls.logged = run_browsers(cls.SCRIPT, HERE, NAMES)

    def held(self, name: str) -> None:
        self.assertEqual(self.missing, [], "an engine's build is not installed")
        mine = [s for s in self.seen if s["name"] == name]
        self.assertEqual(sorted(s["engine"] for s in mine), ["chromium", "webkit"],
                         f"the browsers ended early. {self.ended} {self.logged[-800:] if 'Traceback' in self.logged else ''}")
        for s in mine:
            self.assertTrue(s["held"], f"{NAMES[name]}, in {s['engine']}: {s['seen']}")


class Browser(Engines):
    # Guards: my unsent words lost when 1100 dies, or typed into another session on the same number.
    def test_my_unsent_words_wait_on_my_device(self):
        self.held("drafts")


if __name__ == "__main__":
    if SERVING:
        serving(sys.argv[sys.argv.index("serve") + 1])
    else:
        unittest.main(argv=[sys.argv[0]] + [a for a in sys.argv[1:] if a != NN])
