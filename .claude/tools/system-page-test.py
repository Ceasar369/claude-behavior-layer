#!/usr/bin/env python3
"""Check System: its press, and its page in WebKit and Chromium."""

import argparse
import contextlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "lib"))
import accounts  # noqa: E402
import chart  # noqa: E402
import live  # noqa: E402
import page  # noqa: E402
import registry  # noqa: E402
import serve  # noqa: E402
import trial  # noqa: E402

dashboard = page.tool("sessions-dashboard")
system = page.tool("system-page")

USAGE = """
Presses: a closed finding and a button it never offered are refused, and a
finding's button acts on its finding alone.

Browser: a server on this session's port, 11NN, draws the made-up System
on the contract, as a program of its own. Each engine checks:

  My place holds while it changes: unsent words, a pill pressed, a finding's End.
  A chart picker pairs each pill with the value saved: Opus, then high, saves Opus high.

  system-page-test.py [NN] [Presses|Browser]

NN is the session whose port it takes: the one named, else the session
running it, else 02. A run with no NN once took another session's port,
and both read red.
"""
if sys.argv[1:2] in (["-h"], ["--help"]):
    argparse.ArgumentParser(description=__doc__, epilog=USAGE,
                            formatter_class=argparse.RawDescriptionHelpFormatter).parse_args()

NN =(next((a for a in sys.argv[1:] if re.fullmatch(r"\d{2}", a)), None)
      or registry.number_of(os.environ.get("CLAUDE_CODE_SESSION_ID", "")) or "02")
PORT = 1100 + int(NN) + serve.ports.SHIFT
SKILL = f"system-page-test-{NN}"
SERVING = "serve" in sys.argv[1:]

# What trial.world() stands in for that System reads for itself, as found
# before any block stands them in.
REAL = {"effort": accounts.effort, "model": accounts.model, "rule": accounts.rule}
POPEN = subprocess.Popen
# Band 00 and the other ports, as the reader would have read them.
SEEN = ({**{p: p % 200 == 0 for p in system.PORTS}, system.ports.POSTGRES: True},
        [(1105, "Python"), (1207, "node"), (63000, "Chrome")])
# Each state the browser asks for by name: the guard's findings.
FOUND = {"id": "warn-1", "level": "warn", "title": "Memory is low", "line": "15:00 · 2 GB free.",
         "buttons": [{"verb": "tell", "label": "Tell 05", "note": "Stop."},
                     {"verb": "end", "label": "End", "again": {"question": "End it?", "yes": "End", "no": "Keep"}}],
         "sessions": [{"number": "05", "gb": 1.5, "idle": 12}]}
STATES = {
    "a": {"found": [FOUND]},
    "b": {"found": []},
}


class Stood:
    """System's outside reads, each a file in the made-up folder."""

    def __init__(self, w):
        self.w, self.root = w, os.path.join(w.root, "system")
        os.makedirs(os.path.join(self.root, "accounts"))
        self.findings = os.path.join(self.root, "findings.json")
        self.guard = [sys.executable, "-c", "import sys; print(sys.argv[3].capitalize() + 'ed ' + sys.argv[2])"]

    def patches(self) -> list:
        acct = os.path.join(self.root, "accounts")
        return [mock.patch.object(accounts, "EFFORT", os.path.join(acct, "effort.json")),
                mock.patch.object(accounts, "MODEL", os.path.join(acct, "model.json")),
                mock.patch.object(accounts, "RULE", os.path.join(acct, "rule.json")),
                mock.patch.object(accounts, "BANS", os.path.join(acct, "bans.json")),
                mock.patch.object(chart, "FILE", os.path.join(acct, "chart.json")),
                *(mock.patch.object(accounts, k, fn) for k, fn in REAL.items()),
                mock.patch.object(system, "FINDINGS", self.findings),
                mock.patch.object(system, "GUARD", self.guard),
                mock.patch.object(system, "seen", lambda: SEEN),
                mock.patch.object(system, "looked", lambda: SEEN)]

    def state(self, name: str) -> None:
        """One named state, every file written whole, the chart as seeded."""
        self.write(self.findings, {"findings": STATES[name]["found"]})
        self.write(chart.FILE, {})

    @staticmethod
    def write(path: str, data) -> None:
        with open(path + ".new", "w") as f:
            json.dump(data, f)
        os.replace(path + ".new", path)


@contextlib.contextmanager
def made_up():
    """The made-up folder, System's reads stood in for, in state a."""
    with trial.world() as w, contextlib.ExitStack() as stack:
        s = Stood(w)
        for p in s.patches():
            stack.enter_context(p)
        s.state("a")
        yield w, s


class Presses(unittest.TestCase):
    def setUp(self):
        world = made_up()
        self.w, self.s = world.__enter__()
        self.addCleanup(world.__exit__, None, None, None)

    # Guards: a closed finding's button, or one never offered, reaching the guard, which can end a program;
    # a finding's End reaching another finding, and ending the wrong program.
    def test_a_button_acts_on_its_own_open_finding_alone(self):
        self.assertEqual(system.pressed({"act": ["end"], "finding": ["warn-9"]}),
                         "This finding is already closed. Nothing was done.")
        self.assertEqual(system.pressed({"act": ["kill"], "finding": ["warn-1"]}),
                         "This finding offers no such button. Nothing was done.")
        # The guard stood in for is the one program a press may start.
        with mock.patch.object(subprocess, "Popen", POPEN):
            got = system.pressed({"act": ["end"], "finding": ["warn-1"]}).outside()
        self.assertIsInstance(got, serve.Said)
        self.assertEqual(str(got), "Ended warn-1")

    # Guards: a clock watch's finding never reaching me, or its button reaching the guard, which can end a program.
    def test_a_clock_finding_shows_beside_the_guards_and_offers_its_own_buttons_alone(self):
        os.makedirs(system.clock_folder(), exist_ok=True)
        self.s.write(os.path.join(system.clock_folder(), "unused.json"), {"findings": [
            {"id": "unused", "level": "unused", "title": "Unused: 1 build copy", "line": "15:00 · Unused: 1 build copy.",
             "lines": ["1 build copy: Job-build-07"], "buttons": [{"verb": "dismiss", "label": "Dismiss"}]}]})
        drawn = system.memory_parts(system.findings())[1]
        for words in ("2 GB free.", "Unused: 1 build copy.", "1 build copy: Job-build-07"):
            self.assertIn(words, drawn)
        self.assertEqual(system.pressed({"act": ["end"], "finding": ["unused"]}),
                         "This finding offers no such button. Nothing was done.")


# Every check, in each engine: its name, whether it held, and what was seen.
BROWSERS = trial.SERVER + r"""
const url = base + '/system';
const state = name => post('/trial/state', {name});
const said = (name, held, seen) => console.log(JSON.stringify({engine: ENGINE, name, held: !!held, seen}));
let ENGINE = '';
const settled = async p => {
  await p.waitForFunction(() => document.getElementById('watch') && !('busy' in document.getElementById('watch').dataset), null, {timeout: 6000});
  await wait(500);
};

(async () => {
  for (const engine of engines) {
    ENGINE = engine.name();
    const browser = await engine.launch({headless: true, args: ENGINE === 'chromium' ? ['--disable-partial-raster'] : []});
    const context = await browser.newContext({viewport: {width: 1200, height: 800}});
    const open = async () => {
      const p = await context.newPage();
      p.loads = 0;
      p.on('request', r => { if (r.isNavigationRequest() && r.frame() === p.mainFrame()) p.loads++; });
      return p;
    };

    // My place holds while it changes: unsent words, a pill pressed, a finding's End.
    await state('a');
    const a = await open();
    await a.goto(url);
    await settled(a);
    await a.click('#threshold');
    await a.fill('#threshold', '7');
    await state('b');
    await a.waitForFunction(() => !document.getElementById('f-warn-1'), null, {timeout: 6000});
    await settled(a);
    const kept = await a.evaluate(() => ({active: document.activeElement.id, words: document.getElementById('threshold').value}));
    const pill = await a.evaluate(() => [...document.querySelectorAll('#effort button')].find(b => !b.classList.contains('on')).dataset.v);
    await a.click(`#effort button[data-v="${pill}"]`);
    const pilled = await a.waitForFunction(v => document.querySelector(`#effort button[data-v="${v}"]`).classList.contains('on'), pill, {timeout: 6000}).then(() => true, () => false);
    await state('a');
    await a.waitForSelector('#f-warn-1 [data-verb="end"]', {timeout: 6000});
    await settled(a);
    await a.click('#f-warn-1 > .bs [data-verb="end"]');
    const asked = await a.evaluate(() => !document.querySelector('#f-warn-1 > .q').hidden);
    await a.click('#f-warn-1 [data-sure]');
    const ended = await a.waitForFunction(() => (document.querySelector('#f-warn-1 .said') || {}).textContent === 'Ended warn-1', null, {timeout: 6000}).then(() => true, () => false);
    said('place', kept.active === 'threshold' && kept.words === '7' && pilled && asked && ended && a.loads === 1,
         `my cursor stayed in ${kept.active}, its words "${kept.words}"; the ${pill} pill took: ${pilled}; End asked first: ${asked}, then ended: ${ended}; ${a.loads} load`);
    await a.close();

    // A chart picker pairs each pill with the value saved: Opus, then high, saves Opus high.
    await state('a');
    const c = await open();
    await c.goto(url);
    await settled(c);
    const runs = '#chart .val[data-work="Thinking with me"][data-part="runs"]';
    const reads = want => c.waitForFunction(([s, w]) => document.querySelector(s).textContent === w, [runs, want], {timeout: 6000}).then(() => true, () => false);
    await c.click(runs);
    await c.click('#chart .pick button[data-model="opus"]');
    const opus = await reads('Opus med');
    await c.waitForSelector('#chart .pick button[data-model="opus"].on:not([disabled])', {timeout: 6000}).catch(() => {});
    await c.click('#chart .pick button:text-is("high")');
    const high = await reads('Opus high');
    said('chart', opus && high, `after Opus: ${opus}; after high, Opus high: ${high}; runs reads ${await c.textContent(runs)}`);
    await c.close();

    await browser.close();
  }
})().catch(e => { console.error(e); process.exit(1); });
"""

NAMES = {"place": "My place holds while it changes",
         "chart": "A chart picker pairs each pill with the value saved"}


def serving(tmp: str) -> None:
    """The made-up System on the contract, with the test's own presses."""
    # The guard stood in for is the one program a press may start.
    with made_up() as (w, s), mock.patch.object(subprocess, "Popen", POPEN):
        table = live.Table([system.LIVE])

        def old_route(at: str):
            return b"Nothing lives at this address.\n", "text/plain; charset=utf-8", 404

        def old_take(form: dict, at: str):
            if at == "/trial/state":
                s.state(form["name"][0])
                return ""
            if at == "/trial/die":
                trial.die(tmp, form["down"][0])
            return dashboard.take(form, at)

        serve.run(SKILL, PORT, lambda: "home", recheck=1,
                  **table.riding(route=old_route, take=old_take, hears=system.files))


class Browser(unittest.TestCase):
    """The page itself, in each engine: one run, then each check read."""

    @classmethod
    def setUpClass(cls):
        tmp = tempfile.mkdtemp(prefix="system-page-test-")
        try:
            with trial.kept_up([sys.executable, os.path.abspath(__file__), NN, "serve", tmp], PORT, tmp):
                r = trial.browsers(BROWSERS, {"TRIAL_BASE": f"http://127.0.0.1:{PORT}"})
            with open(os.path.join(tmp, "server.log"), errors="replace") as f:
                cls.logged = f.read()
        finally:
            shutil.rmtree(os.path.dirname(serve.pidfile(SKILL)), ignore_errors=True)
            shutil.rmtree(tmp, ignore_errors=True)
        cls.seen = [json.loads(line) for line in r.stdout.splitlines() if line.startswith("{")]
        cls.ended = r.stderr.strip()[-1500:] if r.returncode else ""
        cls.missing = [line.split()[0] for line in r.stdout.splitlines() if line.endswith(" missing")]
        for s in cls.seen:
            print(("" if s["held"] else "FAILED: ") + f"{NAMES[s['name']]}, in {s['engine']}: {s['seen']}.", flush=True)

    def held(self, name: str) -> None:
        self.assertEqual(self.missing, [], "an engine's build is not installed")
        mine = [s for s in self.seen if s["name"] == name]
        self.assertEqual(sorted(s["engine"] for s in mine), ["chromium", "webkit"],
                         f"the browsers ended early. {self.ended} {self.logged[-800:] if 'Traceback' in self.logged else ''}")
        for s in mine:
            self.assertTrue(s["held"], f"{NAMES[name]}, in {s['engine']}: {s['seen']}")

    # Guards: a session ended by one stray press of End, no question asked first, its work lost.
    def test_my_place_holds_while_it_changes(self):
        self.held("place")

    # Bug: a picker kept the value it opened on, so Opus then high saved Fable high.
    def test_a_chart_picker_pairs_each_pill_with_the_value_saved(self):
        self.held("chart")


if __name__ == "__main__":
    if SERVING:
        serving(sys.argv[sys.argv.index("serve") + 1])
    else:
        unittest.main(argv=[sys.argv[0]] + [a for a in sys.argv[1:] if a != NN])
