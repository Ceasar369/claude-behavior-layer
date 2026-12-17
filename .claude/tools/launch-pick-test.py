#!/usr/bin/env python3
"""Checks that Launch starts the rows I picked alone, on a made-up page, in WebKit and Chromium; no session starts."""

import json
import os
import re
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "lib"))
import launch  # noqa: E402
import live  # noqa: E402
import page  # noqa: E402
import registry  # noqa: E402
import serve  # noqa: E402
import trial  # noqa: E402

lp = page.tool("launch-page")

NN = (next((a for a in sys.argv[1:] if re.fullmatch(r"\d{2}", a)), None)
      or registry.number_of(os.environ.get("CLAUDE_CODE_SESSION_ID", "")) or "02")
PORT = 1100 + int(NN) + serve.ports.SHIFT
SKILL = f"launch-pick-test-{NN}"
STARTER = "p:05000000-0000-0000-0000-000000000000"


def five() -> list:
    """Five rows, each beside the one before it."""
    return [{"uid": i, "n": f"6{i}", "name": f"stand-in {word}", "message": f"Made up, {word}.", "account": "1",
             "model": trial.MODEL, "effort": "high", "win": "L:w1", "tab": "L:t1", "pos": i - 1,
             "at": {"anchor": f"r:{i - 1}" if i > 1 else STARTER, "side": "right"}}
            for i, word in enumerate(("one", "two", "three", "four", "five"), 1)]


BROWSERS = trial.SERVER + trial.CAUGHT + r"""
const url = '/p/launch/05';
const face = p => p.evaluate(() => ({
  go: document.getElementById('launch').textContent, off: document.getElementById('launch').disabled,
  rows: [...document.querySelectorAll('#rows .row')].map(r => [Number(r.dataset.uid), r.querySelector('[data-pick]')?.textContent ?? 'no pick']),
  lands: [...document.querySelectorAll('#rows .row')].map(r => r.querySelector('.lands').textContent.split(' · ').pop()),
  ghosts: document.querySelectorAll('#map .ghost').length,
  wide: document.documentElement.scrollWidth - innerWidth}));
const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
const ON = '✓ Picked', NO = 'Pick', STAYS = 'stays on this page';

(async () => {
  for (const engine of engines) {
    const browser = await engine.launch({headless: true});
    for (const [name, size] of [['mac', {viewport: {width: 1280, height: 860}}],
      ['phone', {viewport: {width: 390, height: 844}, hasTouch: true, isMobile: true, deviceScaleFactor: 2}]]) {
      await post('/trial/five', {});
      const c = await browser.newContext(size), p = await c.newPage();
      p.setDefaultTimeout(6000);
      const press = sel => name === 'phone' ? p.tap(sel) : p.click(sel);
      const pick = u => press(`#row-${u} [data-pick]`);
      const reads = words => stands(p, w => document.getElementById('launch').textContent === w, words);
      await p.goto(base + url);
      await reads('Launch · 5');
      const first = await face(p);
      await p.fill('#msg-3', 'My own words, kept.');
      for (const [u, n] of [[1, 4], [3, 3], [4, 2]]) { await pick(u); await reads('Launch · ' + n); }
      await p.reload();
      await reads('Launch · 2');
      const two = await face(p);
      const taps = await p.evaluate(() => [...document.querySelectorAll('[data-pick]')].map(b => {
        const r = b.getBoundingClientRect(); return [Math.round(r.width), Math.round(r.height)]; }));
      if (process.env.SHOTS) await p.screenshot({path: `${process.env.SHOTS}/${engine.name()}-${name}.png`, fullPage: true});
      await press('#launch');
      await stands(p, () => document.querySelectorAll('#rows .row').length === 3);
      const after = await face(p), began = await (await fetch(base + '/trial/began')).json();
      await pick(1);
      await reads('Launch · 1');
      const again = await face(p);
      const held = same(first.rows.map(r => r[1]), [ON, ON, ON, ON, ON])
        && same(two.rows.map(r => r[1]), [NO, ON, NO, NO, ON]) && two.ghosts === 2
        && same(two.lands, [STAYS, 'between 05 and 10', STAYS, STAYS, 'between 62 and 10'])
        && same(began.launched, [[2, 'p:' + began.starter], [5, 'r:2']]) && same(began.left, [1, 3, 4])
        && began.words === 'My own words, kept.' && same(after.rows, [[1, NO], [3, NO], [4, NO]])
        && after.go === 'Launch · 0' && after.off && same(again.rows[0], [1, ON])
        && [first, two, after].every(f => f.wide <= 0) && (name === 'mac' || taps.every(([w, h]) => w >= 44 && h >= 44));
      console.log(JSON.stringify({engine: engine.name(), name, held, seen: JSON.stringify({first, two, taps, began, after, again})}));
      await c.close();
    }
    await browser.close();
  }
})().catch(e => { console.error(e); process.exit(1); });
"""


def serving(tmp: str) -> None:
    """A made-up launch page on the contract, each launched row standing at once as a made-up session."""
    began = {}
    with trial.world() as w:
        def stand() -> None:
            for n in [n for n in w.held if n[0] == "6"]:
                del w.held[n]
                shutil.rmtree(registry.folder(n), ignore_errors=True)
            began.clear()
            w.put("05", launch.FILE, json.dumps({"rows": five()}))

        def begin(nn, fd, resume=False) -> None:
            os.close(fd)
            rows = [r for r in launch.load(nn) if r.get("status") == "booting"]
            began["launched"] = [[r["uid"], r["at"]["anchor"]] for r in rows]
            for r in rows:
                launch.mark(nn, r["uid"], None, {"pane": w.session(r["n"], "stand-in")["pane"]})
            left = launch.load(nn)
            began.update(left=sorted(r["uid"] for r in left), starter=STARTER[2:],
                         words=next((r["message"] for r in left if r["uid"] == 3), ""))

        def route(at: str):
            if at == "/trial/began":
                return json.dumps(began).encode(), "application/json"
            return b"Nothing lives at this address.\n", "text/plain; charset=utf-8", 404

        def take(form: dict, at: str) -> str:
            stand()
            return ""

        stand()
        with patch.object(launch, "begin", begin):
            serve.run(SKILL, PORT, lambda: "home", recheck=1, **live.Table([lp.LIVE]).riding(route=route, take=take))


class Picking(unittest.TestCase):
    # Guards: every row of my launch page starting, when I wanted two of five.
    def test_two_picked_rows_launch_and_three_stay(self):
        tmp = tempfile.mkdtemp(prefix="launch-pick-test-")
        try:
            with trial.kept_up([sys.executable, os.path.abspath(__file__), NN, "serve", tmp], PORT, tmp):
                r = trial.browsers(BROWSERS, {"TRIAL_BASE": f"http://127.0.0.1:{PORT}"})
        finally:
            shutil.rmtree(os.path.dirname(serve.pidfile(SKILL)), ignore_errors=True)
            shutil.rmtree(tmp, ignore_errors=True)
        seen = [json.loads(line) for line in r.stdout.splitlines() if line.startswith("{")]
        for s in seen:
            self.assertTrue(s["held"], f"{s['name']}, in {s['engine']}: {s['seen']}")
            print(f"held: {s['name']}, in {s['engine']}", flush=True)
        self.assertEqual(sorted((s["engine"], s["name"]) for s in seen),
                         [(e, n) for e in ("chromium", "webkit") for n in ("mac", "phone")], r.stderr[-1500:])

    # Guards: a plan's page losing its own rule, its ready missions alone; a picked row failing
    # to open, because it was placed beside one left behind.
    def test_a_plans_page_holds_no_pick_and_a_row_never_lands_beside_one_left(self):
        with trial.world() as w:
            w.put("05", launch.FILE, json.dumps({"rows": five()}))
            ran = []
            form = {"act": ["launch"], "rows": [json.dumps(five())], "seen": ["[1, 2, 3, 4, 5]"], "only": ["[2, 5]"]}
            self.assertEqual(lp.take_for("05", [""], run=lambda nn, fd: (os.close(fd), ran.append(nn)))(form), "")
            went = {r["uid"]: r["at"]["anchor"] for r in launch.load("05") if r.get("status") == "booting"}
            self.assertEqual((ran, went), (["05"], {2: STARTER, 5: "r:2"}))
            w.put("05", launch.FILE, json.dumps({"rows": five()}))
            self.assertEqual(lp.drawn("05").count('data-pick=""'), 5)
            w.put("05", launch.FILE, json.dumps({"rows": [{**five()[0], "mission": "AA"}, five()[1]]}))
            self.assertNotIn("data-pick", lp.drawn("05"))


if __name__ == "__main__":
    if "serve" in sys.argv[1:]:
        serving(sys.argv[sys.argv.index("serve") + 1])
    else:
        unittest.main(argv=[sys.argv[0]] + [a for a in sys.argv[1:] if a != NN])
