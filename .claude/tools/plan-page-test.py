#!/usr/bin/env python3
"""Check the Plan page's presses, its queue and its rail.

Type and a paste type into the right pane, a press it cannot take is
refused in a sentence, and Auto-send stays off while written. The rail, in
WebKit and Chromium, at my Mac's size and my phone's, rests on the active
stage.

  plan-page-test.py [Presses|Needs|Numbers|Rail]
"""

import contextlib
import importlib.util
import io
import json
import os
import sys
import unittest
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("plan_page_test", os.path.join(HERE, "plan-page.py"))
plan_page = importlib.util.module_from_spec(spec)
spec.loader.exec_module(plan_page)
import page  # noqa: E402
import panes  # noqa: E402
import plans  # noqa: E402
import registry  # noqa: E402
import serve  # noqa: E402
import trial  # noqa: E402

# The made-up plan's missions, as lib/trial.py's world holds them.
A1 = {"id": "A1", "name": "trial work", "session": "11", "title": "11-trial-work", "queued": "2026-11-01T08:59:00"}
A2 = {"id": "A2", "name": "later work"}
A3 = {"id": "A3", "name": "gone work", "session": "12", "title": "12-gone-work", "queued": "2026-11-01T08:58:00"}
MOVES = ("# Wave 1 answered · read to 2026-11-01T09:00:00\n\n## Your moves\n1. Send the words below.\n\n"
         "Send to session 05.\n> Hello, session 05.\n\n## Item 1 · agree\n> It holds.\n\n## Item 2 · feedback\n> Not yet.\n")
# Each state a test asks for by name: the plan, and A1's answer.
STATES = {
    "a": ([("Stage A", [A1, A2, A3])], "# Holds\n\nIt holds.\n"),
    "b": ([("Stage A", [A1, A2, A3])], MOVES),
}


def put(w, name: str) -> None:
    """State `name`, written into the made-up folder, each file swapped whole."""
    stages, said = STATES[name]
    folder = os.path.join(w.work, "10")
    mission = os.path.join(folder, "missions", "A1-trial-work.md")
    stages = [{"name": s, "missions": [{**m, "file": mission} if m["id"] == "A1" else m for m in ms]}
              for s, ms in stages]
    registry.rewrite(os.path.join(folder, plans.PLAN), json.dumps({"stages": stages}, indent=1) + "\n")
    registry.rewrite(os.path.join(folder, "answers", "A1.md"), said)


def set_up(w) -> None:
    """The made-up folder, ready for the page."""
    w.put("10", "missions/A1-trial-work.md", "# A1 — trial work\n\n" + "".join(f"Line {i} of the mission.\n"
                                                                              for i in range(200)))
    w.put("10", "missions/A1-objectives.md", "# A1 · objectives\n\n- [ ] It holds.\n")
    put(w, "a")


class Presses(unittest.TestCase):
    """Each press on the made-up plan, its pane stood in for."""

    def setUp(self):
        world = trial.world()
        self.w = world.__enter__()
        self.addCleanup(world.__exit__, None, None, None)
        set_up(self.w)
        self.typed = []
        for p in (patch.object(panes, "say", lambda pane, line, **more: self.typed.append((pane, line, more)) or True),
                  patch.object(page, "typable", lambda nn, ok: ("", self.w.held.get(nn, {}), f"pane-{nn}"))):
            p.start()
            self.addCleanup(p.stop)

    def press(self, **form):
        got = plan_page.take("10", {k: [v] for k, v in form.items()})
        return got.outside() if isinstance(got, serve.Typing) else got

    # Guards: typing into the team lead's pane, never sending a line I only asked typed
    def test_type_leaves_the_line_unsent_in_the_team_leads_pane(self):
        self.assertEqual(self.press(act="type", id="A1"), "")
        self.assertEqual(self.typed, [("pane-10", "/team-answer A1 11-trial-work ", {"enter": False})])

    # Guards: pasted words typed into the wrong session's pane
    def test_a_paste_types_into_the_pane_its_move_names(self):
        put(self.w, "b")
        key = plan_page.sign("Hello, session 05.")
        self.assertEqual(self.press(act="paste", id="A1", key=key, send="yes"), "")
        self.assertEqual(self.typed, [("pane-05", "Hello, session 05.", {"enter": True})])

    # Guards: a press from a stale page, naming nothing the plan holds, still typing into a pane
    def test_what_names_nothing_the_plan_holds_types_nothing(self):
        for form in ({"act": "type", "id": "Z9"}, {"act": "drive", "id": "Z9"}, {"act": "stage", "id": "Q"},
                     {"act": "paste", "id": "A1", "key": "no-such-key"}):
            self.assertRegex(self.press(**form), r"^Nothing to type for .*Reload the page\.$", form)
        self.assertEqual(self.typed, [])

    # Guards: the refusal to type into a pane that cannot take it, a dialog among them
    def test_a_pane_that_cannot_take_typing_is_said(self):
        with patch.object(page, "typable", lambda nn, ok: (f"Session {nn} shows a dialog. Nothing was typed.", {}, "")):
            self.assertEqual(self.press(act="type", id="A1"), "Session 10 shows a dialog. Nothing was typed.")
        self.assertEqual(self.typed, [])

    # Guards: a half-written switch read as on, so lines get typed while Auto-send is off
    def test_a_read_during_a_write_never_flips_auto_send_on(self):
        """Auto-send is off. Each moment while a press writes it off again,
        a read finds it off: a file torn half-written reads as unread, which is on."""
        self.press(act="auto", id="off")
        self.assertFalse(plan_page.auto_on("10"))
        reads = []
        dump, replace = json.dump, os.replace

        def read_then(real):
            def go(*a, **k):
                reads.append(plan_page.auto_on("10"))
                return real(*a, **k)
            return go
        with patch.object(json, "dump", read_then(dump)), patch.object(os, "replace", read_then(replace)):
            self.press(act="auto", id="off")
        self.assertTrue(reads, "the write was never watched")
        self.assertEqual(reads, [False] * len(reads), "a read during the write found auto-send on")
        self.assertFalse(plan_page.auto_on("10"))


# A plan by need, on the made-up folder: A1 runs, A2 stopped and checked,
# A3 stopped unchecked. Stage B's missions need them, B4 held by my word
# too, and a pause after stage B holds C1.
A2_DONE = {"id": "A2", "name": "done work", "session": "19", "title": "19-done-work"}
A3_UNCHECKED = {"id": "A3", "name": "unchecked work", "session": "18", "title": "18-unchecked-work"}
HOLD = "Write it once the look is picked."
NEEDS = [("Stage A", [A1, A2_DONE, A3_UNCHECKED], False),
         ("Stage B", [{"id": "B1", "name": "ready work", "needs": [{"on": "A2", "result": "the done work"}]},
                      {"id": "B2", "name": "waiting work", "needs": [{"on": "A1", "file": ".claude/tools/drive.py"}]},
                      {"id": "B3", "name": "unchecked need", "needs": [{"on": "A3", "result": "the unchecked work"}]},
                      {"id": "B4", "name": "held work", "needs": [{"on": "A2", "result": "the done work"},
                                                                  {"on": "A2", "word": HOLD}]}], True),
         ("Stage C", [{"id": "C1", "name": "last work", "needs": [{"on": "B1", "result": "the ready work"}]}], False)]


class Needs(unittest.TestCase):
    """The plan page's queue follows lib/needs.py."""

    def setUp(self):
        world = trial.world()
        self.w = world.__enter__()
        self.addCleanup(world.__exit__, None, None, None)
        plan_page.KEPT.clear()
        self.addCleanup(plan_page.KEPT.clear)
        set_up(self.w)
        folder = os.path.join(self.w.work, "10")
        stages = [{"name": s, **({"pause": True} if pause else {}),
                   "missions": [{**m, "file": os.path.join(folder, "missions", "A1-trial-work.md")}
                                if m["id"] == "A1" else m for m in ms]} for s, ms, pause in NEEDS]
        registry.rewrite(os.path.join(folder, plans.PLAN), json.dumps({"stages": stages}, indent=1) + "\n")
        registry.rewrite(os.path.join(folder, "answers", "A2.md"), "# Holds\n\nIt holds.\n")

    def run_main(self, *words) -> tuple:
        out = io.StringIO()
        with patch.object(sys, "argv", ["plan-page.py", *words]), contextlib.redirect_stdout(out):
            try:
                plan_page.main()
                code = 0
            except SystemExit as e:
                code = e.code
        return out.getvalue(), code

    # Guards: queue refusing to launch a mission whose need is not done
    def test_queue_refuses_a_mission_not_ready_and_queues_one_ready(self):
        said, code = self.run_main("queue", "10", "B2")
        self.assertEqual((said, code), ("B2 is not ready: A1 still runs. Nothing queued.\n", 1))
        self.assertNotIn("queued", plans.mission("10", "B2"))
        said, code = self.run_main("queue", "10", "B1")
        self.assertEqual(code, 0)
        self.assertIn("B1 queued at", said)


class Numbers(Needs):
    """The same plan, drawn once as it is and once holding numbers, 1 upward in its order."""

    def numbered(self) -> None:
        def edit(p):
            for no, m in enumerate((m for s in p["stages"] for m in s["missions"]), 1):
                m["no"] = no
        plans.change("10", edit)

    def parts(self) -> dict:
        return plan_page.drawing("10", plan_page.planned("10")[0])

    # Guards: a plan holding no number drawn with any mark of the numbered look, as team 30's would be
    def test_a_plan_holding_no_number_keeps_its_page(self):
        before = plan_page.drawn("10")
        got = self.parts()
        for mark in ('data-k="now"', "<small>stage</small>", 'class="sqr"', "mission 0", "Unfreezes", "plan-numbers"):
            self.assertNotIn(mark, got["rail"] + got["items"] + before, mark)
        self.assertIn('<div class="tab stg" data-k="A" title="Stage A" onclick="tab(\'A\')">A</div>', got["rail"])

    # Guards: a mission's number read as its session's, and an id shown beside a number
    def test_a_plan_holding_numbers_names_each_mission_by_its_number(self):
        self.numbered()
        got = self.parts()
        rail, items = got["rail"], got["items"]
        self.assertTrue(rail.startswith('<nav class="nums" id="index"><div class="tab stg" data-k="now"'), rail[:120])
        self.assertIn('onclick="tab(\'A\')"><small>stage</small>A</div>', rail)
        # Mission 01 runs on session 11: its number large, its session small beneath.
        self.assertRegex(rail, r'<div class="tab sq" data-k="A1" data-up="" [^>]*title="session 11, mission 01 · trial work"'
                               r'[^>]*>01<span class="mi">11</span></div>')
        self.assertRegex(rail, r'data-k="B2" data-up="A1" [^>]*title="mission 05 · waiting work"[^>]*>05</div>')
        self.assertIn('<span class="sqr" title="session 11, mission 01">01<span class="m">11</span></span>'
                      '<span class="sp">session 11<br>mission 01</span>', items)
        self.assertIn('<span class="st">waits on mission 01</span>', items)
        self.assertIn('>session 11, mission 01</span><span class="w"><b>trial work</b> · .claude/tools/drive.py</span>', items)
        self.assertIn("Behind mission 02: held by your word alone", items)
        self.assertIn("Stage B · after stage A", items)
        for k in ("A1", "B2"):
            self.assertNotIn(f">{k}<", rail + items, k)

    # Guards: the page opening on a finished stage while a mission works
    def test_it_opens_on_what_works_now_with_each_missions_stage(self):
        self.numbered()
        items = self.parts()["items"]
        self.assertIn('data-first="now"', items)
        now = items.split('<section class="item" id="t-now"')[1].split("</section>")[0]
        self.assertIn("Working now</h1><span class=\"dim\">1 mission, each with its stage</span>", now)
        self.assertIn('<span class="at">stage A</span>', now)

    # Guards: what a mission unfreezes found only by reading every card
    def test_a_mission_shows_what_it_waits_on_and_what_it_unfreezes(self):
        self.numbered()
        items = self.parts()["items"]
        a1 = items.split('<section class="item" id="t-A1"')[1].split("</section>")[0]
        self.assertIn('<div class="lab up">Waits on · 0</div><div class="lab down">Unfreezes · 1</div>', a1)
        self.assertIn('>mission 05</span><span class="w"><b>waiting work</b> · ready once mission 01 is checked</span>', a1)
        b4 = items.split('<section class="item" id="t-B4"')[1].split("</section>")[0]
        self.assertIn('<div class="lab up">Waits on · 2</div>', b4)
        self.assertIn('<div class="lab down">Unfreezes · 0</div>', b4)

    # Guards: the numbered look's rules and script reaching a page with no number, or missing where one holds them
    def test_its_rules_and_script_load_only_with_numbers(self):
        self.numbered()
        page_ = plan_page.drawn("10")
        self.assertIn("nav.nums .tab .mi", page_)
        self.assertIn("/pages/plan-numbers.js?v=", page_)
        # A press still types the id the lead's commands take.
        self.assertEqual(plan_page.typed("10", "A1"), "/team-answer A1 11-trial-work ")


# The rail's plans: where A1, the one mission running, sits among stages of
# finished ones, or a plan whose rail shows whole.
RAILS = {"middle": (14, 7), "last": (14, 13), "short": (1, 0)}

# One page in each engine, at each screen, its 1100 stood in for: `first` is
# the rail's first button showing whole, `whole` its stage's letter in sight.
RAIL = r"""
let raw = ''; process.stdin.on('data', d => raw += d).on('end', async () => {
  const {docs, scripts} = JSON.parse(raw);
  const LIVE = `(() => { const on = []; window.live = {ready: fn => document.addEventListener('DOMContentLoaded', fn),
    drawn: fn => on.push(fn), post: async () => ({ok: true}), said() {}}; window.redraw = () => on.forEach(fn => fn([])); })();`;
  const SCREENS = {mac: {viewport: {width: 1300, height: 800}},
                   phone: {viewport: {width: 390, height: 844}, hasTouch: true, isMobile: true},
                   sideways: {viewport: {width: 844, height: 390}, hasTouch: true, isMobile: true}};
  const look = f => f.evaluate(() => {
    const nav = document.querySelector('nav.nums'), n = nav.getBoundingClientRect();
    const at = [...nav.querySelectorAll('.tab')].find(e => e.getBoundingClientRect().top >= n.top - 0.5);
    return {first: at.dataset.k, whole: at.getBoundingClientRect().bottom <= n.bottom, top: Math.round(nav.scrollTop)};
  });
  const frames = f => f.evaluate(() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))));
  for (const engine of engines) {
    const b = await engine.launch();
    const say = (name, screen, held, seen) => console.log(JSON.stringify({name, engine: engine.name(), held, seen: screen + ': ' + JSON.stringify(seen)}));
    for (const [screen, with_] of Object.entries(SCREENS)) {
      const c = await b.newContext(with_), p = await c.newPage();
      await c.route('**/*', r => {
        const u = new URL(r.request().url()), n = u.pathname.split('/').pop();
        if (n === 'live.js') return r.fulfill({contentType: 'text/javascript', body: LIVE});
        if (scripts[n]) return r.fulfill({contentType: 'text/javascript', body: scripts[n]});
        if (n === 'home') return r.fulfill({contentType: 'text/html', body:
          '<!doctype html><body style="margin:0"><iframe src="/middle" style="display:none;width:100vw;height:100vh;border:0"></iframe>'});
        if (docs[n]) return r.fulfill({contentType: 'text/html', body: docs[n]});
        return r.fulfill({status: 404, body: ''});
      });
      const open = async name => { await p.goto('http://trial.test/' + name); await frames(p); return p; };
      const scrolled = async (f, top) => { await f.evaluate(t => { document.querySelector('nav.nums').scrollTop = t; }, top); await frames(f); };

      await open('middle');
      let s = await look(p);
      say('opens', screen, s.first === 'H' && s.whole, s);
      await p.evaluate(() => { document.documentElement.style.zoom = '1.25'; dispatchEvent(new Event('ws-zoom')); });
      await frames(p);
      s = await look(p);
      say('zoomed', screen, s.first === 'H' && s.whole, s);

      await open('last');
      s = await look(p);
      say('last', screen, s.first === 'N' && s.whole, s);

      await open('short');
      s = await look(p);
      const over = await p.evaluate(() => { const n = document.querySelector('nav.nums'); return n.scrollHeight - n.clientHeight; });
      say('short', screen, s.first === 'now' && s.top === 0 && over <= 0, {...s, over});

      await open('middle');
      await scrolled(p, 0);
      await p.evaluate(() => redraw());
      await frames(p);
      s = await look(p);
      say('mine', screen, s.first === 'now' && s.top === 0, s);
      await p.evaluate(() => dispatchEvent(new Event('ws-home')));
      await frames(p);
      s = await look(p);
      say('home', screen, s.first === 'H' && s.whole, s);

      await scrolled(p, 0);
      await p.evaluate(() => { document.querySelector('.tb-stage').dataset.at = 'J'; redraw(); });
      await frames(p);
      s = await look(p);
      say('moves', screen, s.first === 'J' && s.whole, s);
      // A stage before it grows: the rail, unscrolled by me, keeps the active stage first.
      await p.evaluate(() => { const g = document.querySelector('nav.nums .tab.stg[data-k="B"]');
        for (let i = 0; i < 5; i++) g.after(Object.assign(document.createElement('div'), {className: 'tab g done', textContent: '99'}));
        redraw(); });
      await frames(p);
      s = await look(p);
      say('grows', screen, s.first === 'J' && s.whole, s);

      await open('middle');
      await p.setViewportSize({width: with_.viewport.height, height: with_.viewport.width});
      await wait(150);
      s = await look(p);
      say('turned', screen, s.first === 'H' && s.whole, s);

      await open('home');
      const f = p.frames().find(x => x.url().includes('/middle'));
      const show = on => p.evaluate(on => { document.querySelector('iframe').style.display = on ? 'block' : 'none'; }, on);
      await show(true);
      await wait(150);
      s = await look(f);
      say('shown', screen, s.first === 'H' && s.whole, s);
      await scrolled(f, 0);
      await show(false);
      await wait(150);
      await show(true);
      await wait(150);
      s = await look(f);
      say('again', screen, s.first === 'H' && s.whole, s);

      // The team bar: my phone's panel, my Mac's row.
      await open('middle');
      const panel = () => p.evaluate(() => {
        const box = e => e.getBoundingClientRect(), t = document.querySelector('.tb-tab');
        const all = [...document.querySelectorAll('.tb-row button')].filter(e => e.getClientRects().length);
        return {tab: t && t.getClientRects().length ? [box(t).width, box(t).height] : null, buttons: all.length,
          main: Math.round(box(document.querySelector('main')).top), all: document.getElementById('t-all').classList.contains('on'),
          fit: all.every(e => box(e).width >= 44 && box(e).height >= 44 && box(e).left >= 0 && box(e).right <= innerWidth
            && box(e).bottom <= innerHeight && e.scrollWidth <= e.clientWidth + 1)};
      });
      s = await panel();
      if (screen === 'mac') say('bar', screen, !s.tab && s.buttons === 7 && s.main > 0, s);
      else {
        say('bar', screen, !!s.tab && s.tab.every(x => x >= 44) && s.buttons === 0 && s.main === 0, s);
        if (!s.tab) { await c.close(); continue; }
        await p.tap('.tb-tab');
        await p.evaluate(() => redraw());
        s = await panel();
        say('panel', screen, s.buttons === 7 && s.fit && s.main === 0, s);
        await p.tap('text=See the whole plan');
        s = await panel();
        say('closes', screen, s.buttons === 0 && s.all, s);
        await p.tap('.tb-tab');
        await p.evaluate(() => document.querySelector('main').dispatchEvent(new Event('pointerdown', {bubbles: true})));
        s = await panel();
        say('outside', screen, s.buttons === 0, s);
      }
      await c.close();
    }
    await b.close();
  }
});
"""
# Each check, as its line reads.
RAIL_NAMES = {"opens": "the page opens with the active stage first", "zoomed": "zoomed, it stays first",
              "last": "the last stage, active, is first too", "short": "a rail that shows whole stays as it is",
              "mine": "a rail I scrolled stays through a redraw", "home": "the Team tab brings the active stage back",
              "moves": "the next active stage comes first", "grows": "an earlier stage growing keeps it first",
              "turned": "the screen turned, it stays first", "shown": "a hidden page shown has it first",
              "again": "a page left and shown again has it first",
              "bar": "the team bar is my phone's tab, and my Mac's row", "panel": "its tab opens every button, whole, through a redraw",
              "closes": "See the whole plan closes the panel and shows the plan", "outside": "a press outside closes it"}


class Rail(unittest.TestCase):
    """The rail in each engine, at my Mac's size and my phone's: one run, then each check read."""

    @classmethod
    def setUpClass(cls):
        docs = {}
        with trial.world() as w:
            for name, (count, at) in RAILS.items():
                plan_page.KEPT.clear()
                set_up(w)
                # Each other mission ran in session 19, gone: finished.
                ms = [[{**A1, "file": os.path.join(w.work, "10", "missions", "A1-trial-work.md")}] if i == at else
                      [{"id": f"{chr(65 + i)}{n}", "name": "done work", "session": "19", "title": "19-done-work"}
                       for n in range(2, 8)] for i in range(count)]
                stages = [{"name": f"Stage {chr(65 + i)}", "missions": m} for i, m in enumerate(ms)]
                for no, m in enumerate((m for s in stages for m in s["missions"]), 1):
                    m["no"] = no
                registry.rewrite(os.path.join(w.work, "10", plans.PLAN), json.dumps({"stages": stages}) + "\n")
                docs[name] = plan_page.drawn("10")
            plan_page.KEPT.clear()
        scripts = {}
        for name in ("plan.js", "plan-numbers.js"):
            with open(page.where(name)) as f:
                scripts[name] = f.read()
        r = trial.browsers(RAIL, stdin=json.dumps({"docs": docs, "scripts": scripts}))
        cls.seen = [json.loads(line) for line in r.stdout.splitlines() if line.startswith("{")]
        cls.ended = r.stderr.strip()[-1500:] if r.returncode else ""
        cls.missing = [line.split()[0] for line in r.stdout.splitlines() if line.endswith(" missing")]
        for s in cls.seen:
            print(("" if s["held"] else "FAILED: ") + f"{RAIL_NAMES[s['name']]}, in {s['engine']}, {s['seen']}.", flush=True)

    def held(self, *names, screens: int = 3) -> None:
        self.assertEqual(self.missing, [], "an engine's build is not installed")
        for name in names:
            mine = [s for s in self.seen if s["name"] == name]
            self.assertEqual(len(mine), 2 * screens, f"the browsers ended early. {self.ended}")
            for s in mine:
                self.assertTrue(s["held"], f"{RAIL_NAMES[name]}, in {s['engine']}, {s['seen']}")

    # Guards: the active stage below the rail's end, found only by scrolling past every finished one
    def test_the_active_stage_is_first_and_whole(self):
        self.held("opens", "zoomed", "last", "moves", "grows", "turned", "shown", "again", "home")

    # Guards: the rail pulled away from where I scrolled it, at each redraw, or a short rail scrolled for nothing
    def test_it_never_moves_what_i_scrolled_nor_a_short_rail(self):
        self.held("mine", "short")

    # Guards: the team's buttons taking the phone's top, or one of them out of reach in their panel
    def test_the_team_bar_is_a_panel_on_my_phone(self):
        self.held("bar")
        self.held("panel", "closes", "outside", screens=2)


if __name__ == "__main__":
    unittest.main()
