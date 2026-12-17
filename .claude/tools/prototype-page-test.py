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
        self.typed = []
        p = patch.object(panes, "say", lambda pane, line, **more: self.typed.append(line) or True)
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
        self.assertEqual(self.press(act="send", pick="2/v1", looks="A:"), "")
        self.assertEqual(self.typed, ["g2/v1 · A: open"])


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
        if (options > 1) click('.pp-thumb:not(:has(.pp-tick.on)) .pp-tick');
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
    A["\\`1 · Your team\\`"] --> Q{What the directory finds?}
    Q -- found --> B["\\`2 · Profile\\`"]
    Q -- "nothing found" --> C["\\`2 · The invite\\`"]
    Q -- archived --> T2[["\\`We can't continue\\`"]]
    A --> T1[["\\`The directory does not answer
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
               {"name": "In the directory", "screens": ["Your team"], "press": "Continue", "chart": ["1 Q · found", "1 T1"],
                "ends": [{"group": "well", "name": "Happy path", "then": "The directory finds it"},
                         {"group": "fails", "name": "The directory lacks it", "then": "They send an invite",
                          "fill": "Not in the directory", "to": "Your team/By invite", "chart": "1 Q · nothing found"},
                         {"group": "fails", "name": "No answer", "then": "They try again", "stays": True, "chart": "1 T1"}]},
               {"name": "By invite", "screens": ["Waiting"]}]},
           {"name": "Profile", "ways": [{"name": "By link", "screens": ["Profile"]}]}],
       "unknowns": [{"id": "u1", "text": "Who sends the invite.", "step": "Your team"}],
       "changed": ["Profile"],
       "variations": [{"id": "v1", "route": "/trial/g3/v1", "direction": "Walked"}]}
# The page inside, as the app's src/flow-walk.ts speaks: it shows its address and its fill, and moves itself by a button.
INSIDE = """<p id="at"></p><p id="fill"></p><button>Continue</button><script>
const q = new URLSearchParams(location.search), $ = (id) => document.getElementById(id);
$('at').textContent = q.get('who') + ' / ' + q.get('step');
addEventListener('message', (e) => { $('fill').textContent = e.data.situation; });
document.querySelector('button').onclick = () => $('fill').textContent === 'No answer' ? 0
  : parent.postMessage({proto: 'at', step: $('fill').textContent === 'Not in the directory' ? 'Waiting' : 'Profile'}, location.origin);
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
  const read = async (did) => {
    await page.waitForTimeout(200);
    const line = await page.evaluate(() => [...['who', 'where', 'how'].map((id) => document.querySelector(`#${id}-sw .pp-now`).textContent),
      document.getElementById('fl-said').textContent]);
    seen.push([did, ...line, ...await inner().evaluate(() => [document.getElementById('at').textContent, document.getElementById('fill').textContent])]);
  };
  const press = async (did, menu, words) => {
    if (menu) await page.click(`#${menu}-sw summary`);
    await page.click(menu ? `#${menu} button:has-text("${words}")` : words);
    await read(did);
  };
  seen.push(['tabs', ...await page.evaluate(() => [...document.querySelectorAll('#tabs button')].map((x) => x.textContent))]);
  await page.click('#tabs [data-tab=edit]');
  await page.focus('#tab-edit .pk-grip');
  await page.keyboard.press('ArrowDown');
  seen.push(['edit', ...await page.evaluate(() => [...[...document.getElementById('tab-edit').children].map((x) => x.id),
    document.getElementById('tab-edit').style.getPropertyValue('--cut')])]);
  await page.click('#tabs [data-tab=steps]');
  await read('open');
  seen.push(['one way', await page.isVisible('#how-sw')]);
  await press('who', 'who', 'Team');
  await press('next', '', '#fl-next');
  seen.push(['stacked', ...await page.evaluate(() => {
    const box = (s) => document.querySelector(s).getBoundingClientRect();
    const who = box('#who-sw > summary'), walk = box('#tab-steps .pp-walk'), how = box('#how-sw > summary'), fill = box('#fl-fill');
    return [walk.top - who.bottom, how.top - walk.bottom, fill.top - how.bottom].map(Math.round);
  })]);
  const ends = () => page.evaluate(() => [...document.querySelectorAll('#fl-ends .fl-head, #fl-ends .fl-end')]
    .map((e) => e.textContent + (e.disabled ? ' (grey)' : e.matches('.on') ? ' (on)' : '')));
  seen.push(await ends());
  await press('fill', '', '.fl-end:has-text("The directory lacks it")');
  await inner().click('button');
  await read('my press');
  await press('how', 'how', 'In the directory');
  await press('fill, stays', '', '.fl-end:has-text("No answer")');
  await inner().click('button');
  await read('my press, stays');
  await page.click('#fl-all');
  await page.waitForTimeout(300);
  const chart = await page.evaluate(() => document.querySelector('.fl-chart pre')?.textContent || '');
  seen.push(['chart', chart.includes('2 · Your team · In the directory · here'), chart.includes('S1W0 -- "The directory lacks it" --> S1W1')]);
  // What to test sits in the chart: the flows a way cites, its endings not drawn, an unknown by its step, a changed step.
  seen.push(['to test', chart.includes('here\nFlow 1'), chart.includes('S1W0N["`Not drawn on purpose · 1\nArchived'),
    chart.includes('J0 -.- S1W0'), /S2W0\["`[^`]*`"\]:::assumed/.test(chart)]);
  await page.click('#fl-all');
  // An older round keeps its own steps: a screen's data sets, then a record naming nobody.
  for (const k of ['2/v1', '1/v1']) {
    await page.click('#tabs [data-tab=review]');
    await page.click(`.pk-row[data-k="${k}"][data-n=""]`);
    await page.click('#tabs [data-tab=steps]');
    await read(k);
    seen.push(await ends());
    if (k === '2/v1') {
      await press('a state', '', '.fl-end:has-text("Few")');
      seen.push(await ends());
    }
  }
  console.log(JSON.stringify(seen));
  await b.close();
})();
"""

# The reader's step A hands over to the editor's step B, which hands back to the reader's C.
HANDED = {"generation": 3,
          "who": [{"name": "Reader", "steps": ["A", "C"]}, {"name": "Editor", "steps": ["B"]}],
          "steps": [
              {"name": "A", "ways": [{"name": "As drawn", "screens": ["A"], "press": "Continue",
                                      "ends": [{"group": "well", "name": "Happy path", "to": "B"}]}]},
              {"name": "B", "ways": [{"name": "As drawn", "screens": ["B"], "press": "Continue",
                                      "ends": [{"group": "well", "name": "Happy path", "to": "C"}]}]},
              {"name": "C", "ways": [{"name": "As drawn", "screens": ["C"]}]}],
          "variations": [{"id": "v1", "route": "/trial/g3/v1", "direction": "Handed over"}]}
# A browser on the Steps tab of HANDED, its pages and scripts routed from the copy. `cut` says what a request meets.
OPENED = r"""
const mermaid = "export default {initialize() {}, registerLayoutLoaders() {}, render: async () => ({svg: '<svg xmlns=\"http://www.w3.org/2000/svg\" viewBox=\"0 0 400 300\"><g/></svg>'})};";
async function opened(cut = () => false) {
  const b = await engines[0].launch(), page = await tab(b, async (at, r) => {
    if (cut(at.href)) { await r.abort(); return null; }
    if (at.host.includes('jsdelivr')) return {contentType: 'text/javascript', headers: {'access-control-allow-origin': '*'}, body: mermaid};
    return at.pathname === '/proto/still' ? still : html('<p>inside</p>');
  });
  await page.goto(url);
  await page.click('#tabs [data-tab=steps]');
  await page.waitForTimeout(200);
  return [b, page];
}
"""
HANDS = OPENED + r"""
(async () => {
  const [b, page] = await opened();
  const said = await page.evaluate(() => [...document.querySelectorAll('#fl-ends .fl-end')].map((e) => e.textContent + ': ' + e.title));
  await page.click('#fl-all');
  await page.waitForTimeout(400);
  const chart = await page.evaluate(() => document.querySelector('.fl-chart pre')?.textContent || '');
  const name = {};
  for (const m of chart.matchAll(/^\s+(S\d+W\d+)\["`\d+ · ([^`\n]+)/gm)) name[m[1]] = m[2].replace(/ · here$/, '');
  const arrows = [...chart.matchAll(/(S\d+W\d+) -- "[^"]*" --> (S\d+W\d+)/g)].map((m) => name[m[1]] + ' -> ' + name[m[2]]);
  console.log(JSON.stringify([said, Object.values(name).sort(), arrows.sort()]));
  await b.close();
})();
"""
# Each time a thing the chart needs is cut once, then answers: charts.js, then Mermaid's own file.
LATE = OPENED + r"""
(async () => {
  const seen = [];
  for (const need of ['nothing', '/pages/charts.js', 'cdn.jsdelivr.net/npm/mermaid']) {
    let cutOnce = true;
    const [b, page] = await opened((u) => u.includes(need) && cutOnce && !(cutOnce = false));
    await page.click('#fl-all');
    let drawn = false;
    for (let i = 0; i < 80 && !drawn; i++) {
      await page.waitForTimeout(100);
      drawn = await page.evaluate(() => !!document.querySelector('#items .chart svg'));
    }
    seen.push([need, drawn]);
    await b.close();
  }
  console.log(JSON.stringify(seen));
})();
"""


class Steps(unittest.TestCase):
    def drawn(self, script):
        with made_up() as (_, app):
            registry.rewrite(os.path.join(app, "trial", "g3.json"), json.dumps(HANDED))
            page = proto.drawn("subject=trial&session=05")
        return said(script, page)[0]

    # Guards a hand-over drawn nowhere: See all steps drew one person's steps, so no arrow led to the other person's
    # step and the happy path dropped off the chart; the tab named no step the hand-over opens.
    def test_see_all_steps_draws_every_persons_steps_and_each_hand_over(self):
        self.assertEqual(self.drawn(HANDS), [["Happy path: B opens"], ["A", "B", "C"], ["A -> B", "B -> C"]])

    # Guards a chart that came late or never: a cut load of charts.js, or of Mermaid, was kept for the page's life.
    def test_the_chart_draws_once_what_it_needs_answers_again(self):
        self.assertEqual(self.drawn(LATE), [["nothing", True], ["/pages/charts.js", True], ["cdn.jsdelivr.net/npm/mermaid", True]])


class Walk(unittest.TestCase):
    # Guards a flow I ruled, from its start to its end: the Steps tab asks who, where and how, an end's button
    # only fills, my own press moves the page, and every step shows as one chart. Edit holds Parts under it.
    # The tab shows on every round, each with its own steps.
    def test_every_round_is_walked_in_the_steps_tab(self):
        with tempfile.TemporaryDirectory(prefix="prototype-who-") as tmp:
            os.makedirs(os.path.join(tmp, "M1-a-team"))
            with open(os.path.join(tmp, "M1-a-team", "1-check-a-team.ts"), "w") as f:
                f.write(CHART)
            with made_up() as (_, app), patch.object(flow_charts, "FLOWS", tmp):
                registry.rewrite(os.path.join(app, "trial", "g3.json"), json.dumps(WHO))
                page, gone = (proto.drawn(f"subject={one}&session=05") for one in ("trial", "gone"))
                self.assertEqual(flow_paths.gaps(WHO), ["Your team, In the directory: Archived, not drawn"])
        seen = said(ASKED, page, GONE=gone, INSIDE=INSIDE)
        team, empty = "Team / Your team", "Nothing filled yet."
        self.assertEqual(seen[0], [
            ["gone", 0],
            ["tabs", "Review", "Edit", "Steps"],
            ["edit", "pk-edit", "", "pk-parts", "61%"],
            ["open", "Reader", "1 of 2 · Welcome", "On this device", empty, "Reader / Welcome", ""],
            # How hides while a step has one way.
            ["one way", False],
            ["who", "Team", "1 of 3 · Welcome", "On this device", empty, "Team / Welcome", ""],
            ["next", "Team", "2 of 3 · Your team", "In the directory", empty, team, ""],
            # Stacked from the top, the tab's own gap between each: no menu stretches to fill the tab.
            ["stacked", 12, 12, 12],
            ["Goes well", "Happy path", "Fails", "The directory lacks it", "No answer", "Not drawn", "Archived (grey)"],
            # A fill stops at the page's button: the page stands where it stood.
            ["fill", "Team", "2 of 3 · Your team", "In the directory",
             "Now press “Continue”.Then: They send an invite.", team, "Not in the directory"],
            ["my press", "Team", "2 of 3 · Your team", "By invite", "Now on Your team · By invite.", team,
             "Not in the directory"],
            ["how", "Team", "2 of 3 · Your team", "In the directory", empty, team, ""],
            ["fill, stays", "Team", "2 of 3 · Your team", "In the directory",
             "Now press “Continue”.Then: They try again.", team, "No answer"],
            ["my press, stays", "Team", "2 of 3 · Your team", "In the directory", "They try again.", team, "No answer"],
            ["chart", True, True],
            ["to test", True, True, True, True],
            ["2/v1", "Team member", "1 of 1 · Dashboard", "As drawn", empty, "Team member / Dashboard", ""],
            ["States", "Empty (on)", "Few", "Full"],
            ["a state", "Team member", "1 of 1 · Dashboard", "As drawn", "Nothing to press.",
             "Team member / Dashboard", "Few"],
            ["States", "Empty", "Few (on)", "Full"],
            ["1/v1", "Anyone", "1 of 1 · The page", "As drawn", empty, "Anyone / null", ""],
            []])


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0], *sys.argv[1:]])
