#!/usr/bin/env python3
"""Reason: a ruled flow. Check the Prototype page: its Send press, its head at each width, its big picture, each From, and a flow's walk."""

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
import flow_charts  # noqa: E402
import flow_paths  # noqa: E402
import live  # noqa: E402
import panes  # noqa: E402
import prototype_check  # noqa: E402
import prototypes  # noqa: E402
import registry  # noqa: E402
import serve  # noqa: E402
import trial # noqa: E402

G1 = {"generation": 1, "variations": [
    {"id": "v1", "route": "/trial/g1/v1", "direction": "A grid of <cards>."},
    {"id": "v2", "real": False, "direction": "A list, gone."}]}
G2 = {"generation": 2, "who": [{"name": "Team member", "steps": ["Dashboard"]}],
      "steps": [{"name": "Dashboard", "ways": [{"name": "As drawn", "screens": ["Dashboard"], "press": "", "ends": [
          {"name": "Empty"}, {"name": "Few"}, {"name": "Full"}]}]}], "variations": [
    {"id": "v1", "route": "/trial/g2/v1", "from": "1/v1", "direction": "The grid, denser.",
     "looks": [{"n": "1", "title": "Tight", "group": "A"}, {"n": "2", "title": "Loose", "group": "A"},
               {"n": "3", "title": "Shown only"}]}]}
G3 = {"generation": 3, "variations": [{"id": "v1", "real": False, "direction": "A third try."}]}


# Why the newest round may not be shown, or "".
UNFIT = [""]


@contextlib.contextmanager
def made_up():
    """lib/trial.py's world, with a prototypes app of its own, seat 05 holding its subject."""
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
            stack.enter_context(patch.object(proto.prototype_shown, "unfit", lambda subject: UNFIT[0]))
            w.put("05", registry.PROTOTYPE, "trial\n")
            for g, body in (("g1", G1), ("g2", G2)):
                registry.rewrite(os.path.join(app, "trial", f"{g}.json"), json.dumps(body))
            yield w, app
    finally:
        shutil.rmtree(app, ignore_errors=True)


# A browser's tab on the page, its scripts from the layer. OTHER answers any other address, null for one it took itself.
SERVED = r"""
const url = 'http://proto.test/', html = (body) => ({contentType: 'text/html', body});
const still = {contentType: 'image/svg+xml', body: '<svg xmlns="http://www.w3.org/2000/svg"/>'};
async function tab(b, other = () => html('<p>frame</p>'), drawn = process.env.PAGE) {
  const page = await b.newPage();
  await page.setViewportSize({width: 1440, height: 900});
  await page.route('**/*', async (r) => {
    const at = new URL(r.request().url()), js = at.pathname.match(/^\/pages\/(.+\.js)$/), got = await other(at, r);
    if (got === null) return;
    if (at.href === url) return r.fulfill(html(fs.readFileSync(drawn, 'utf8')));
    return r.fulfill(js ? {contentType: 'text/javascript', path: process.env.SCRIPTS + '/' + js[1]} : got);
  });
  return page;
}
"""


def said(script: str, drawn: str = "", **more) -> list:
    """What a browser SCRIPT says of the page DRAWN, one value a line; MORE holds other pages, by the name it reads each by."""
    if not drawn:
        with made_up():
            drawn = proto.drawn("subject=trial&session=05")
    with tempfile.TemporaryDirectory(prefix="prototype-page-") as tmp:
        env = {"SCRIPTS": os.path.join(HERE, "..", "pages", "scripts")}
        for name, body in {"PAGE": drawn, **more}.items():
            env[name] = os.path.join(tmp, f"{name}.html")
            with open(env[name], "w") as f:
                f.write(body)
        r = trial.browsers(SERVED + script, env)
    seen = [json.loads(line) for line in r.stdout.splitlines() if line[:1] in ("{", "[")]
    if not seen:
        raise AssertionError(r.stderr[-1500:])
    return seen


class Presses(unittest.TestCase):

    def setUp(self):
        world = made_up()
        self.w, self.app = world.__enter__()
        self.addCleanup(world.__exit__, None, None, None)
        self.typed, self.panes = [], []
        p = patch.object(panes, "say", lambda pane, line, **more: self.typed.append(line) or self.panes.append(pane[:2]) or True)
        p.start()
        self.addCleanup(p.stop)

    def press(self, **form):
        """A press's answer, its typing finished as the server would."""
        got = live.Table(proto.LIVE).take({k: [v] for k, v in {"session": "05", **form}.items()}, "/proto/")
        return got.run() if isinstance(got, serve.Typing) else got

    # Guards: my typed feedback dropped from the line, or a lock-in typed over it, which deletes variations.
    def test_send_types_my_pick_its_looks_and_my_feedback(self):
        mine = json.dumps([{"to": ["05"], "from": [], "words": "Keep it."}])
        self.assertEqual(self.press(act="send", pick="2/v1", looks="A:1", messages=mine), "")
        self.assertEqual(self.typed, ["g2/v1 · A: look 1 — Keep it."])

    # Guards: typing into a pane for a press that names no session; a lock-in typed while a
    # group is still open, which deletes variations I had not ruled out.
    def test_no_session_types_nothing_and_an_open_group_types_no_lock_in(self):
        self.assertEqual(self.press(session="", act="send", pick="1/v1"), "There is no session 00. Nothing was typed.")
        self.assertEqual(self.typed, [])
        self.assertEqual(self.press(act="send", pick="2/v1", looks="A:1,B:"), "Group B has no look picked. Nothing was typed.")
        self.assertEqual(self.typed, [])

    # Guards a flow I ruled, from its start to its end: my note reaches who draws, alone, its round claimed in that
    # name, my words kept for its check; the session holding the prototype hears my lock-in, and nothing before.
    def test_my_note_goes_straight_to_who_draws_and_my_lock_in_to_who_holds(self):
        self.w.held["10"]["ai"] = "codex-1"
        self.w.put("10", registry.RECORD, json.dumps(self.w.held["10"]))
        home = os.path.join(self.app, "trial")
        drawn = {**G2, "variations": [{**G2["variations"][0], "by": "Codex", "session": "10"}]}
        registry.rewrite(os.path.join(home, "g2.json"), json.dumps(drawn))
        mine = json.dumps([{"to": ["10"], "from": ["2/v1"], "words": "Make it smaller."}])
        self.assertEqual(self.press(act="send", subject="trial", pick="2/v1", looks="A:2", messages=mine), "")
        self.assertEqual(self.panes, ["10"])
        line = self.typed[0]
        self.assertTrue(line.startswith("g2/v1 · A: look 2 — Make it smaller. Start from g2/v1 "), line)
        for part in ("Draw g3 now, yourself", "g3 is claimed already", '"by": "Codex" and "session": "10"', '"notes" listing'):
            self.assertIn(part, line)
        with open(os.path.join(home, "g3.claim")) as f:
            self.assertEqual(f.read(), "10")
        self.assertEqual(registry.loaded(os.path.join(home, prototypes.NOTES)), {"sent": [{"on": 2, "words": "Make it smaller."}]})
        self.assertEqual(self.press(act="send", subject="trial", pick="2/v1", looks="A:2"), "")
        self.assertEqual((self.panes[1:], self.typed[1:]), (["05"], ["g2/v1 · A: look 2 — I lock it in; this is my lock-in"]))

    # Guards: a round in colours that were not mine, on my tab before its check had read it.
    def test_a_round_not_proved_never_shows(self):
        UNFIT[0] = "trial g2: never checked"
        self.addCleanup(UNFIT.__setitem__, 0, "")
        page = proto.drawn("subject=trial&session=05")
        self.assertIn('<b>G2</b><span class="dim">Being drawn.', page)
        self.assertNotIn("/trial/g2/v1", page)
        self.assertIn("/trial/g1/v1", page)


# The stage's frames drawn as a screen that itself frames an email, as the admin page's email
# part does, and the page loaded with Point on: a part in the nested frame, hovered, then clicked.
NESTED = r"""
(async () => {
  const b = await engines[0].launch(), page = await tab(b, () => html('<h1>Outer title</h1>'
    + '<iframe srcdoc="<p>Hello from the mail</p>" style="width:300px;height:100px"></iframe>'));
  await page.goto(url);
  await page.click('#point');
  const inner = async () => {
    for (let i = 0; i < 100; i++) {
      const f = page.frames().find((x) => x.parentFrame() && x.parentFrame().parentFrame());
      if (f && await f.evaluate(() => document.body && document.body.textContent.includes('Hello')).catch(() => false)) return f;
      await page.waitForTimeout(100);
    }
    throw new Error('no nested frame');
  };
  const mail = await inner(), seen = {};
  await page.waitForTimeout(500);
  await mail.locator('p').hover();
  seen.hovered = await mail.evaluate(() => document.querySelectorAll('.pp-hover').length);
  seen.tag = await mail.evaluate(() => { const t = document.getElementById('pp-tag'); return t && !t.hidden ? t.textContent : null; });
  await mail.locator('p').click();
  seen.pinned = await mail.evaluate(() => document.querySelector('p').dataset.ppPart || null);
  const outer = page.frames().find((x) => x.parentFrame() && !x.parentFrame().parentFrame() && x.parentFrame() === page.mainFrame());
  await outer.locator('h1').hover();
  seen.outerHovered = await outer.evaluate(() => document.querySelectorAll('.pp-hover').length);
  console.log(JSON.stringify(seen));
  await b.close();
})();
"""

# Two looks of a docs page, the second with one block added near the top, compared by Differences.
ADDED = r"""
(async () => {
  const lines = Array.from({length: 40}, (_, i) => `<p>Paragraph ${i} says its own words.</p>`).join('');
  // The two looks are the frames' show=1 and show=2.
  const added = (at) => at.searchParams.get('show') === '2' ? '<h2>One block added near the top</h2>' : '';
  const b = await engines[0].launch(), page = await tab(b, (at) => html(`<main><h1>Title</h1>${added(at)}${lines}</main>`));
  await page.goto(url);
  await page.evaluate(() => document.querySelector('.pp-thumb:not(:has(.pp-tick.on)) .pp-tick').click());
  await page.waitForTimeout(1500);
  await page.evaluate(() => document.getElementById('diff').click());
  await page.waitForTimeout(1500);
  const marked = await page.evaluate(() => [...document.querySelectorAll('#stage iframe')].map((f) =>
    [...f.contentDocument.querySelectorAll('.pp-diff, .pp-only')].map((e) => e.textContent.slice(0, 30))));
  console.log(JSON.stringify({frames: marked.length, marked}));
  await b.close();
})();
"""


class Studio(unittest.TestCase):
    # Guards: Point selected nothing inside an email a screen draws in a frame of its own, and said nothing.
    def test_point_names_and_pins_a_part_inside_a_nested_frame(self):
        [seen] = said(NESTED)
        self.assertIn("Hello", seen["tag"] or "")
        self.assertEqual((seen["hovered"], seen["pinned"] is not None, seen["outerHovered"]), (1, True, 1))

    # Guards: Differences marked 54 parts for one block added near the top of a docs page, because parts
    # matched by their place, so every part below the new one met another.
    def test_differences_marks_the_added_block_alone(self):
        [seen] = said(ADDED)
        self.assertEqual(seen["frames"], 2)
        self.assertEqual(seen["marked"], [[], ["One block added near the top"]])


# The head, drawn in each engine at three widths, in 1100's hub and alone:
# the name whole, every control clear of every other, each one reachable.
HEAD = r"""
(async () => {
  for (const engine of engines) {
    const b = await engine.launch(), page = await b.newPage();
    for (const width of [900, 1100, 1240, 1440]) for (const slim of [true, false]) {
      await page.setViewportSize({width, height: 900});
      await page.setContent(fs.readFileSync(process.env.PAGE, 'utf8'), {waitUntil: 'domcontentloaded'});
      const seen = await page.evaluate((slim) => {
        document.documentElement.classList.toggle('slim', slim);
        // A long name, as a real prototype's, and a two-digit generation.
        document.querySelector('.pp-title b').textContent = 'settings-dashboard-stress';
        document.getElementById('now').textContent = 'G12 · v12';
        const all = [...document.querySelectorAll('header.top .mid > .pp-title, header.top button:not([hidden]), header.top details:not([hidden]) > summary')]
          .filter((e) => !e.closest('.pp-size-list') && e.getBoundingClientRect().width > 0);
        const box = all.map((e) => e.getBoundingClientRect()), crossed = [], hidden = [];
        const named = (e) => e.id || e.parentElement.id || e.className;
        for (let i = 0; i < all.length; i++) {
          for (let j = i + 1; j < all.length; j++) {
            const a = box[i], c = box[j];
            if (a.left < c.right - 1 && c.left < a.right - 1 && a.top < c.bottom - 1 && c.top < a.bottom - 1)
              crossed.push(named(all[i]) + ' x ' + named(all[j]));
          }
          const at = document.elementFromPoint(box[i].left + box[i].width / 2, box[i].top + box[i].height / 2);
          if (!at || !(all[i].contains(at) || at.contains(all[i]))) hidden.push(named(all[i]));
        }
        const t = document.querySelector('.pp-title');
        return {crossed, hidden, cut: t.scrollWidth > t.clientWidth + 1};
      }, slim);
      console.log(JSON.stringify({engine: engine.name(), width, slim, ...seen}));
    }
    await b.close();
  }
})();
"""


class Head(unittest.TestCase):
    # Guards: a bug that happened: at 1440 the name hid under Panel, and Codex
    # covered Dark, so a click on Dark opened Codex.
    def test_the_head_keeps_the_name_whole_and_every_control_clear(self):
        for s in said(HEAD):
            with self.subTest(engine=s["engine"], width=s["width"], hub=s["slim"]):
                self.assertEqual((s["crossed"], s["hidden"], s["cut"]), ([], [], False))


# The stage, in Chromium at 1440 wide, under every Layout, with one or two
# sizes, and one or two options compared: each
# set of frames laid as its Layout names, every frame inside the stage, none
# over another, and the stage's scrollbar shown while its lines run past it.
STAGE = r"""
(async () => {
  const b = await engines[0].launch(), page = await tab(b), errors = [];
  page.on('pageerror', (e) => errors.push(String(e)));
  for (const layout of ['row', 'column', 'grid'])
    for (const sizes of [1, 2]) for (const options of [1, 2]) {
      await page.goto(url);
      await page.evaluate(() => localStorage.clear());
      await page.goto(url);
      await page.evaluate(({layout, sizes, options}) => {
        const click = (q) => {
          if (!document.querySelector(q)) throw new Error('no ' + q);
          document.querySelector(q).click();
        };
        click(`[data-layout="${layout}"]`);
        if (sizes > 1) click('#size [data-size]:not(.on)');
        // A variation opens on its two looks: one option is the other taken off.
        if (options < 2) click('.pp-thumb:has(.pp-tick.on) .pp-tick');
      }, {layout, sizes, options});
      await page.waitForTimeout(150);
      const seen = await page.evaluate(() => {
        const stage = document.getElementById('stage'), s = stage.getBoundingClientRect();
        const lines = [...stage.querySelectorAll('.pp-line')].map((l) =>
          [...l.querySelectorAll('.pp-fw')].map((f) => f.getBoundingClientRect()));
        const boxes = lines.flat(), crossed = [], outside = [];
        boxes.forEach((a, i) => {
          if (a.left < s.left - 1 || a.right > s.right + 1) outside.push(i);
          boxes.slice(i + 1).forEach((c) => {
            if (a.left < c.right - 1 && c.left < a.right - 1 && a.top < c.bottom - 1 && c.top < a.bottom - 1) crossed.push(i);
          });
        });
        return {per: lines.map((l) => l.length), across: lines.map((l) => new Set(l.map((r) => Math.round(r.top))).size),
                crossed, outside, runs: stage.scrollHeight > stage.clientHeight + 1,
                bar: stage.offsetWidth - stage.clientWidth};
      });
      console.log(JSON.stringify({layout, sizes, options, errors: errors.splice(0), ...seen}));
    }
  await b.close();
})();
"""


class Stage(unittest.TestCase):
    # Guards: a bug that happened: Column changed nothing, and the stage's
    # scrollbar never showed.
    def test_every_layout_lays_its_sets_as_named(self):
        seen = said(STAGE)
        self.assertEqual(len(seen), 12)
        for s in seen:
            # The axis compared: options when two, else sizes.
            axis = s["options"] if s["options"] > 1 else s["sizes"]
            sets = s["options"] * s["sizes"] // axis
            per = {"row": [axis] * sets, "column": [sets] * axis,
                   "grid": [k for _ in range(sets) for k in [2] * (axis // 2) + [1] * (axis % 2)]}[s["layout"]]
            with self.subTest(**{k: s[k] for k in ("layout", "sizes", "options")}):
                self.assertEqual(s["errors"], [])
                self.assertEqual(s["per"], per)
                self.assertEqual(s["across"], [1] * len(per))
                self.assertEqual((s["crossed"], s["outside"]), ([], []))
                self.assertEqual(s["bar"] > 0, s["runs"])


# The page, its big picture slow and framing a page of 1100's own, as a
# frozen drawing of 1100 does: what asks 1100 for a watch, and when the
# gallery asks for its stills.
LIGHT = r"""
const seen = {watches: [], stills: 0, early: 0, frames: 0};
(async () => {
  let shown = false;
  const b = await engines[0].launch(), page = await tab(b, async (at) => {
    if (at.pathname === '/heard') {
      seen.watches.push(at.searchParams.get('path'));
      return null;
    }
    if (at.pathname === '/proto/still') {
      seen.stills++;
      if (!shown) seen.early++;
      return still;
    }
    if (at.pathname.startsWith('/proto/')) {
      await wait(500);
      shown = true;
      return html('<iframe src="/p/plan/10"></iframe>');
    }
    return html('<div id="watch" data-key="k"></div><script src="/pages/live.js"></script>');
  });
  await page.goto(url);
  await page.waitForTimeout(2500);
  seen.frames = await page.evaluate(() => document.querySelectorAll('#gallery iframe').length);
  console.log(JSON.stringify(seen));
  await b.close();
})();
"""


class Light(unittest.TestCase):
    # Guards: a bug that happened: each gallery picture was a live page, and each page framed in one
    # held a request to 1100, of the six a browser allows: the big picture waited up to 27.8 seconds.
    def test_the_big_picture_waits_on_no_gallery_and_no_watch(self):
        [seen] = said(LIGHT)
        self.assertEqual(seen, {"watches": ["/"], "stills": 3, "early": 0, "frames": 0})


# My tab, drawn by Claude and Codex: its labels, its Picks, who a message is for, then Full size, the page alone.
FULL = r"""
(async () => {
  const b = await engines[0].launch(), page = await tab(b), seen = {};
  await page.goto(url);
  seen.labels = await page.evaluate(() => [...document.querySelectorAll('#stage .pp-fw')].map((f) => {
    const real = f.querySelector('iframe').getBoundingClientRect().width / 1920;
    return f.querySelector('.pp-w').textContent.endsWith(` · ${Math.round(100 * real)}%`);
  }));
  seen.to = await page.evaluate(() => [...document.querySelectorAll('#pk-feedback .line.to .sq')].map((e) =>
    e.firstChild.textContent + (e.classList.contains('on') ? ' on' : '')));
  const picks = () => page.evaluate(() => [...document.querySelectorAll('.pk-pick')].map((p) => `${p.dataset.k} ${p.dataset.n || 'whole'}`));
  seen.picks = await picks();
  const pick = async (n) => {
    await page.click(`.pk-pick[data-k="2/v1"][data-n="${n}"]`);
    return page.evaluate(() => {
      const b = document.getElementById('send');
      return [document.querySelector('.pk-card[data-k="2/v1"]').classList.contains('picked'), b.textContent, b.disabled];
    });
  };
  // Two groups: Send waits for the second, and names it.
  seen.picked = [await pick(2), await pick(5)];
  seen.let = [await pick(5), await pick(2)];
  await page.click('.pk-row[data-k="2/v1"]');
  await page.context().route('**/full?**', (r) => r.fulfill(html(fs.readFileSync(process.env.WINDOW, 'utf8'))));
  const [alone] = await Promise.all([page.context().waitForEvent('page'), page.click('#open')]);
  await alone.route('**/pages/**', (r) => r.fulfill({contentType: 'text/javascript', path: process.env.SCRIPTS + '/full-size.js'}));
  await alone.route('**/g2/v1?**', (r) => r.fulfill(html('<div id="in" style="height:300px;overflow:auto"><p style="height:3000px">A page</p></div>')));
  const asked = new URL(alone.url()).searchParams;
  seen.asked = [asked.get('subject'), asked.get('session'), ...asked.getAll('show')];
  await alone.setViewportSize({width: 1300, height: 700});
  await alone.reload();
  await alone.waitForFunction(() => [...document.querySelectorAll('iframe')].every((f) => f.contentDocument?.getElementById('in')));
  const stands = () => alone.evaluate(() => [...document.querySelectorAll('iframe')].flatMap((f) =>
    getComputedStyle(f).visibility === 'visible' ? [[f.title, f.contentWindow.innerWidth, f.contentWindow.innerHeight,
      f.getBoundingClientRect().width, f.contentDocument.getElementById('in').scrollTop]] : []));
  await alone.evaluate(() => { document.querySelector('iframe.on').contentDocument.getElementById('in').scrollTop = 400; });
  seen.first = await stands();
  await alone.click('#pill [data-at="1"]');
  seen.second = await stands();
  await alone.keyboard.press('1');
  seen.key = await stands();
  const closed = alone.waitForEvent('close');
  await alone.click('#back');
  await closed;
  console.log(JSON.stringify(seen));
  await b.close();
})();
"""


class FullSize(unittest.TestCase):
    # Guards a flow I ruled, whole, and two bugs that happened: a press on the whole variation's Pick sent
    # no look, and a round Codex drew named no session, so To showed its holder alone.
    def test_each_look_is_picked_alone_both_sessions_show_and_full_size_fills_the_window(self):
        with made_up() as (w, app):
            w.held["10"]["ai"] = "codex-1"
            w.put("10", registry.RECORD, json.dumps(w.held["10"]))
            record = os.path.join(app, "trial", "g2.json")
            two = [{"n": n, "title": t, "group": g} for n, t, g in (
                ("1", "Tight", "A"), ("2", "Loose", "A"), ("4", "Blue", "B"), ("5", "Red", "B"))]
            drawn = {**G2, "variations": [{**G2["variations"][0], "by": "Codex", "looks": two}]}
            registry.rewrite(record, json.dumps(drawn))
            # Its holder's check signs nothing: the drawing is Codex's.
            prototype_check.signed("05", record, registry.loaded(record))
            self.assertNotIn("session", registry.loaded(record)["variations"][0])
            prototype_check.signed("10", record, registry.loaded(record))
            alone = proto.full_size("subject=trial&session=05&look=light&show=2/v1|1&show=2/v1|2")
            page = proto.drawn("subject=trial&session=05")
        [seen] = said(FULL, page, WINDOW=alone)
        self.assertEqual(seen, {
            "labels": [True, True], "to": ["All", "05", "10 on", "+"],
            "picks": ["2/v1 1", "2/v1 2", "2/v1 4", "2/v1 5", "1/v1 whole", "1/v2 whole"],
            "picked": [[True, "Pick a look in B", True], [True, "Send", False]],
            "let": [[True, "Pick a look in B", True], [False, "Send", True]], "asked": ["trial", "05", "2/v1|1", "2/v1|2"],
            "first": [["Tight", 1300, 700, 1300, 400]], "second": [["Loose", 1300, 700, 1300, 400]],
            "key": [["Tight", 1300, 700, 1300, 400]]})


# My messages' From against the gallery's ticks, click by click: drawn by
# one session, then by several.
FROM = r"""
(async () => {
  const b = await engines[0].launch();
  for (const drawn of [process.env.PAGE, process.env.SEVERAL]) {
    const page = await tab(b, undefined, drawn), seen = [];
    page.on('pageerror', (e) => seen.push(String(e)));
    await page.goto(url);
    const read = async (did) => seen.push([did, ...await page.evaluate(() => {
      const said = (from, q) => [...from.querySelectorAll(q)].map((e) => e.textContent).join(' ');
      return [[...document.querySelectorAll('.pp-thumb:has(.pp-tick.on)')].map((t) => t.dataset.k.split('/')[1]).join(' '),
        ...[...document.querySelectorAll('#pk-feedback .msg')].map((m) => said(m, '.line:not(.to) .word.on'))];
    })]);
    const press = async (did, q) => {
      await page.evaluate((q) => document.querySelector(q).click(), q);
      await read(did);
    };
    const pic = (v) => `.pp-thumb[data-k="3/${v}"]`, pick = (v) => `.pk-pick[data-k="3/${v}"]`;
    await read('open');
    // Ticks cross variations: the gallery shows every one.
    await page.evaluate(() => document.querySelector('#gallery-as [data-v="All variations"]').click());
    await press('tick v2', pic('v2'));
    await page.evaluate(() => [...document.querySelectorAll('#pk-feedback .word')].find((w) => w.textContent === 'v3').click());
    await read('From v3');
    await press('untick v2', pic('v2'));
    await press('row v3', '.pk-row[data-k="3/v3"]');
    await press('pick v2', pick('v2'));
    await press('tick v1', pic('v1'));
    await press('pick v1', pick('v1'));
    await press('unpick v1', pick('v1'));
    await press('another', '.word.more');
    await press('untick v1', pic('v1'));
    console.log(JSON.stringify(seen));
    await page.evaluate(() => localStorage.clear());
    await page.close();
  }
  await b.close();
})();
"""


class From(unittest.TestCase):
    # Guards: a bug that happened: with V1 and V2 ticked in the gallery, From
    # named the last one clicked alone, so the session started from one drawing.
    def test_from_names_the_pictures_ticked(self):
        def drawn(other):
            with made_up() as (_, app):
                registry.rewrite(os.path.join(app, "trial", "g3.json"), json.dumps({"generation": 3, "variations": [
                    {"id": v, "route": f"/trial/g3/{v}", "direction": v.upper(), "session": n}
                    for v, n in (("v1", "05"), ("v2", other), ("v3", "05"))]}))
                return proto.drawn("subject=trial&session=05")
        seen = said(FROM, drawn("05"), SEVERAL=drawn("10"))
        # Each press, the pictures ticked after it, then each message's From.
        clicks = [["tick v2", "v1 v2", "v1 v2"], ["From v3", "v1 v2", "v1 v2 v3"], ["untick v2", "v1", "v1"],
                  ["row v3", "v3", "v3"], ["pick v2", "v2", "v2"], ["tick v1", "v1 v2", "v1 v2"],
                  ["pick v1", "v1 v2", "v1 v2"], ["unpick v1", "v1 v2", "v1 v2"],
                  ["another", "v1 v2", "v1 v2", "v1 v2"], ["untick v1", "v2", "v1 v2", "v1 v2"]]
        # Several sessions: none named until my first click, so each improves its own.
        for got, opened in zip(seen, ("v1", ""), strict=True):
            with self.subTest(opened=opened or "empty"):
                self.assertEqual(got, [["open", "v1", opened], *clicks])


# Flow 1's chart, as the almanac writes one, and a prototype walking it: one
# situation drawn, one left out, and one edge case.
CHART = """export default {
  chart: {
    mermaid: `flowchart TB
    A["\\`1 · Your team\\`"] --> Q{What the search finds?}
    Q -- found --> B["\\`2 · Profile\\`"]
    Q -- "nothing found" --> C["\\`2 · The invite\\`"]
    Q -- archived --> T2[["\\`We can't continue\\`"]]
    A --> T1[["\\`The search does not answer
    The app: asks again\\`"]]`,
"""
# A step with two ways, an end that leads to the second, one that stays.
WHO ={"generation": 3, "flows": ["1"],
       "who": [{"name": "Reader", "steps": ["Welcome", "Profile"]},
               {"name": "Team", "steps": ["Welcome", "Your team", "Profile"]}],
       "steps": [
           {"name": "Welcome", "ways": [{"name": "On this device", "screens": ["Welcome"], "press": "Continue", "ends": [
               {"group": "well", "name": "Happy path", "then": "They read their steps"}]}]},
           {"name": "Your team", "ways": [
               {"name": "In the list", "screens": ["Your team"], "press": "Continue", "chart": ["1 Q · found", "1 T1"],
                "ends": [{"group": "well", "name": "Happy path", "then": "The search finds it"},
                         {"group": "fails", "name": "The directory lacks it", "then": "They send an invite",
                          "fill": "Not in the directory", "to": "Your team/By invite", "chart": "1 Q · nothing found"},
                         {"group": "fails", "name": "No answer", "then": "They try again", "stays": True, "chart": "1 T1"}]},
               {"name": "By invite", "screens": ["Waiting"]}]},
           {"name": "Profile", "ways": [{"name": "By link · English", "screens": ["Profile"]},
                                        {"name": "By link · Spanish", "screens": ["Perfil"]}]}],
       "unknowns": [{"id": "u1", "text": "Who sends the invite.", "step": "Your team"}],
       "changed": ["Profile"],
       "variations": [{"id": "v1", "route": "/trial/g3/v1", "direction": "Walked"}]}
# The page inside, as the app's src/flow-walk.ts speaks: it shows its address, and each button moves it by itself.
INSIDE = """<p id="at"></p><button>Profile</button><button>Waiting</button><i>A link</i><b>Profile</b><script>
const q = new URLSearchParams(location.search);
document.getElementById('at').textContent = q.get('who') + ' / ' + q.get('step');
for (const b of document.querySelectorAll('button')) b.onclick = () => parent.postMessage({proto: 'at', step: b.textContent}, location.origin);
document.querySelector('i').onclick = () => parent.postMessage({proto: 'said', words: 'Quickstart is not drawn in this prototype.'}, location.origin);
document.querySelector('b').onclick = () => parent.postMessage({proto: 'open', step: 'Profile'}, location.origin);
</script>"""
ASKED = r"""
(async () => {
  const b = await engines[0].launch(), seen = [], page = await tab(b, (at) => at.pathname === '/proto/still' ? still
    : html(fs.readFileSync(at.pathname === '/gone' ? process.env.GONE : process.env.INSIDE, 'utf8')));
  page.on('pageerror', (e) => seen.push(String(e)));
  // A prototype its builder took down, its page still open: it says so, and throws nothing.
  const threw = [];
  page.on('console', (m) => /TypeError/.test(m.text()) && threw.push(m.text().split('\n')[0]));
  await page.goto(url + 'gone');
  await page.waitForTimeout(300);
  seen.push(['gone', threw.length]);
  await page.goto(url);
  const inner =() => page.frames().find((f) => f.url().includes('/trial/'));
  // What the frame's own address last opened.
  const read = async (did) => {
    await page.waitForTimeout(200);
    seen.push([did, await inner().evaluate(() => document.getElementById('at').textContent)]);
  };
  const menu = async (id, name) => {
    await page.click(`#${id}-sw summary`);
    await page.click(`#${id} button:has-text("${name}")`);
    await read(name);
  };
  const languages = async () => seen.push(['languages', await page.isVisible('#language-sw')]);
  seen.push(['tabs', ...await page.evaluate(() => [...document.querySelectorAll('#tabs button')].map((x) => x.textContent))]);
  await page.click('#tabs [data-tab=edit]');
  await page.focus('#tab-edit .pk-grip');
  await page.keyboard.press('ArrowDown');
  seen.push(['edit', ...await page.evaluate(() => [...[...document.getElementById('tab-edit').children].map((x) => x.id),
    document.getElementById('tab-edit').style.getPropertyValue('--cut')])]);
  await read('open');
  await languages();
  // Its own button moves it, never loaded again. A change of light then opens it where it stood.
  await inner().click('button:has-text("Profile")');
  await read('its button');
  await menu('look', 'Dark');
  // A step drawn in both languages alone brings the menu.
  await languages();
  await menu('language', 'Spanish');
  await menu('language', 'English');
  await inner().click('button:has-text("Waiting")');
  await menu('look', 'Light');
  await page.click('#tabs [data-tab=review]');
  // Each page has its row, one for both languages, and a press opens it.
  seen.push(['rows', ...await page.evaluate(() => [...document.querySelectorAll('.pk-row[data-step]')].map((x) => x.textContent))]);
  for (const row of ['Your team', 'Profile · Reader', 'Welcome · Team']) {
    await page.click(`.pk-row[data-step]:has-text("${row}")`);
    await read(row);
  }
  await inner().click('i');
  await page.waitForTimeout(200);
  seen.push(['said', await page.textContent('#refusal')]);
  await inner().click('b');
  await read('its link');
  // An older round keeps its own steps, one naming nobody too.
  for (const k of ['2/v1', '1/v1']) {
    await page.click(`.pk-row[data-k="${k}"][data-n=""]`);
    await read(k);
  }
  console.log(JSON.stringify(seen));
  await b.close();
})();
"""


class Walk(unittest.TestCase):
    # Guards a flow I ruled: a prototype's own buttons walk it, from one person's step to another's, on every round,
    # each with its own steps. A step in both languages takes the Language menu. Edit holds Parts under it.
    # Guards: six docs pages on one round, their rows plain text, so five of them never opened.
    def test_a_prototype_is_walked_by_its_own_buttons(self):
        with tempfile.TemporaryDirectory(prefix="prototype-who-") as tmp:
            os.makedirs(os.path.join(tmp, "M1-a-team"))
            with open(os.path.join(tmp, "M1-a-team", "1-check-a-team.ts"), "w") as f:
                f.write(CHART)
            with made_up() as (_, app), patch.object(flow_charts, "FLOWS", tmp):
                registry.rewrite(os.path.join(app, "trial", "g3.json"), json.dumps(WHO))
                page, gone = (proto.drawn(f"subject={one}&session=05") for one in ("trial", "gone"))
                self.assertEqual(flow_paths.gaps(WHO), ["Your team, In the list: Archived, not drawn"])
        seen = said(ASKED, page, GONE=gone, INSIDE=INSIDE)
        self.assertEqual(seen[0], [
            ["gone", 0],
            ["tabs", "Review", "Edit"],
            ["edit", "pk-edit", "", "pk-parts", "61%"],
            ["open", "Reader / Welcome"],
            ["languages", False],
            ["its button", "Reader / Welcome"],
            ["Dark", "Reader / Profile"],
            ["languages", True],
            ["Spanish", "Reader / Perfil"],
            ["English", "Reader / Profile"],
            ["Light", "Team / Waiting"],
            ["rows", "Welcome · Reader", "Profile · Reader", "Welcome · Team", "Your team", "Waiting", "Profile · Team"],
            ["Your team", "Team / Your team"],
            ["Profile · Reader", "Reader / Profile"],
            ["Welcome · Team", "Team / Welcome"],
            ["said", "Quickstart is not drawn in this prototype."],
            ["its link", "Team / Profile"],
            ["2/v1", "Team member / Dashboard"],
            ["1/v1", "Anyone / null"]])


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0], *sys.argv[1:]])
