#!/usr/bin/env python3
"""Check the advisor's panel: its list, its presses, what it draws, and its page in WebKit and Chromium."""

import importlib.util
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "lib"))
import panes  # noqa: E402
import registry  # noqa: E402
import ties  # noqa: E402
import trial  # noqa: E402

spec = importlib.util.spec_from_file_location("advisor_page_test", os.path.join(HERE, "advisor-page.py"))
advisor = importlib.util.module_from_spec(spec)
spec.loader.exec_module(advisor)
# The transcript page's own test: its made-up server, its states, its browser run.
found = importlib.util.spec_from_file_location("transcript_page_test", os.path.join(HERE, "transcript-page-test.py"))
tt = importlib.util.module_from_spec(found)
found.loader.exec_module(tt)


class Seats(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.held = {n: {"number": n, "title": f"{n}-test", "session_id": f"sid-{n}"}
                     for n in ("01", "02", "04", "05", "06")}
        for p in (patch.object(registry, "WORK", work.name),
                  patch.object(registry, "entries", side_effect=lambda: self.held),
                  patch.object(registry, "claude_records", return_value={}),
                  patch.object(panes, "ids", return_value=set()),
                  patch.object(advisor.page, "shown", side_effect=lambda n, *_: (f"{n}-test", "", "green", "", ""))):
            p.start()
            self.addCleanup(p.stop)


class Lists(Seats):
    def numbers(self, nn):
        return [r[0] for r in advisor.seen(nn)]

    def test_an_advisor_with_no_list_sees_no_session(self):
        self.assertEqual(self.numbers("06"), [])
        with patch.object(advisor, "marks", return_value=(set(), set())):
            self.assertIn("No session on this advisor's list runs.", advisor.rows("06"))

    def test_list_with_no_number_leaves_an_empty_list(self):
        advisor.keep_list("06", ["02"])
        out = io.StringIO()
        with patch.object(sys, "argv", ["advisor-page.py", "list", "06"]), patch.object(sys, "stdout", out):
            advisor.main()
        self.assertEqual(out.getvalue(), "Advisor 06 has no list. It sees no session.\n")
        self.assertEqual(advisor.listing("06"), {})
        self.assertEqual(self.numbers("06"), [])

    # Guards: my advisor launching a session for me, and leaving it off its list.
    def test_a_session_my_advisor_launches_joins_its_list(self):
        import advising
        self.held["06"] = {**self.held["06"], "title": "06-advisor"}
        advisor.keep_list("06", ["02"])
        self.assertTrue(advising.adopt("06", "04"))
        self.assertEqual(sorted(advisor.listing("06")), ["02", "04"])
        # A listed session's launch joins the list too, over the entry an older holder of its number left.
        advisor.keep_list("06", ["02", "04", "05"])
        self.held["05"] = {**self.held["05"], "session_id": "sid-new-05"}
        self.assertTrue(advising.adopt("02", "05"))
        self.assertEqual(self.numbers("06"), ["02", "04", "05"])
        # A session on no list, and no advisor, adopts nothing.
        self.assertFalse(advising.adopt("01", "11"))

    # Guards: sessions my press launched from my advisor's page joining no list, and their say-backs
    # waiting minutes, as nothing woke the advisor.
    def test_a_pressed_launch_joins_my_advisors_list_and_hands_it_the_say_back(self):
        import advising
        import launch
        import stall_alarm
        import successor
        self.held["06"] = {**self.held["06"], "title": "06-advisor"}
        row = {"uid": 1, "n": "04", "name": "test", "message": "Before planning, say back what you understood. Plan once I confirm."}
        # Guards: my advisor woken by a session that says back, then starts by itself.
        with patch.object(launch, "arrive", return_value=True), patch.object(launch, "mark"), \
                patch.object(stall_alarm, "tell") as tell:
            launch.follow("06", {**row, "message": "Say back what you understood in a few lines, then start."}, "pane", "06", {})
            self.assertEqual((successor.taken("06"), tell.call_count), ({}, 0))
        for runs, lines in ((False, 1), (True, 0)):
            with self.subTest(wait_runs=runs), \
                    patch.object(launch, "arrive", side_effect=lambda r, pane, by: advising.adopt(by, r["n"])), \
                    patch.object(launch, "mark"), patch.object(successor, "waits", return_value=runs), \
                    patch.object(stall_alarm, "tell") as tell:
                successor.release("06", ["04"])
                launch.follow("06", row, "pane", "06", {})
                self.assertEqual(sorted(advisor.listing("06")), ["04"])
                self.assertEqual(successor.taken("06")["04"]["topic"], successor.SAY_BACK)
                self.assertEqual(tell.call_count, lines)
        # Clear work taken again, naming no topic, is driven in full. Any other topic stays.
        successor.take("06", ["04"])
        successor.take("06", ["05"], "the typos")
        successor.take("06", ["05"])
        self.assertEqual([successor.taken("06")[n]["topic"] for n in ("04", "05")], ["", "the typos"])

    def test_a_list_shows_only_its_sessions(self):
        advisor.keep_list("06", ["02", "04", "05"])
        self.assertEqual(self.numbers("06"), ["02", "04", "05"])

    # Guards: two advisors both listing team 10, giving it two voices.
    def test_a_session_on_another_advisors_list_is_refused(self):
        with patch.object(advisor.advising, "lists", return_value=[("05", {"04": {"session": "sid-04"}})]), \
                patch.object(sys, "argv", ["advisor-page.py", "list", "01", "05", "04"]), \
                patch("sys.stderr", new_callable=io.StringIO), self.assertRaises(SystemExit) as said:
            advisor.main()
        self.assertIn("04, on advisor 05's list", str(said.exception.code))
        self.assertFalse(advisor.listing("01"))
        # Guards: a number handed out again stayed refused, held by the ended session's old entry.
        with patch.object(advisor.advising, "lists", return_value=[("05", {"04": {"session": "sid-ended"}})]), \
                patch.object(sys, "argv", ["advisor-page.py", "list", "01", "04"]), \
                patch("sys.stdout", new_callable=io.StringIO):
            advisor.main()
        self.assertEqual(list(advisor.listing("01")), ["04"])

    def test_one_advisors_list_leaves_another_advisors_alone(self):
        advisor.keep_list("06", ["02"])
        advisor.keep_list("01", ["04"])
        self.assertEqual(self.numbers("01"), ["04"])

    def test_a_reused_number_drops_out_and_the_list_stays_a_list(self):
        advisor.keep_list("06", ["02"])
        self.held["02"] = {**self.held["02"], "session_id": "sid-new"}
        self.assertEqual(self.numbers("06"), [])
        self.assertTrue(advisor.listing("06"))

    # Guards: join() reading a launch tie's old field, joining nobody.
    def test_a_drives_sessions_join_the_advisor_that_launched_its_driver(self):
        self.held["05"].update(ties.tie("06", self.held))
        with patch.object(advisor, "advisors", return_value=["06"]):
            self.assertEqual(advisor.join(["02", "04"], "05"), ["06"])
            self.assertEqual(self.numbers("06"), ["02", "04"])
            # Another session on 06 never takes the old one's drive.
            self.held["06"] = {**self.held["06"], "session_id": "sid-new"}
            self.assertEqual(advisor.join(["01"], "05"), [])

    def test_an_empty_replacement_leaves_no_session(self):
        advisor.keep_list("06", ["02"])
        advisor.keep_list("06", [])
        self.assertEqual(self.numbers("06"), [])


class Groups(Seats):
    def setUp(self):
        super().setUp()
        self.station = advisor.page.tool("workstation")
        self.plan = {"10": {"stages": [{}]}}
        p = patch.object(self.station.plans, "plan", side_effect=lambda h: self.plan.get(h, {}))
        p.start()
        self.addCleanup(p.stop)
        self.held["10"] = {"number": "10", "title": "10-lead", "session_id": "sid-10"}
        self.held["11"] = {"number": "11", "title": "11-member", "session_id": "sid-11"}
        self.real = self.station.views.advisor
        self.teams = [("01", []), ("02", []), ("04", []), ("05", []), ("06", []), ("10", ["11"])]
        self.seats = {"01": {"role": "advisor"}, "06": {"role": "advisor"}}

    def grouped(self):
        with patch.object(self.real, "listed", side_effect=lambda nn, held: {"06": ["02", "04", "10", "11"]}.get(nn, [])):
            return self.station.advisor_groups(self.teams, self.held, {**{n: {} for n in self.held}, **self.seats})

    def test_the_advisor_heads_its_group_whatever_its_number(self):
        self.assertIn(("06", ["02", "04"]), self.grouped())

    def test_a_grouped_session_leaves_the_rail_as_its_own_hub(self):
        heads = [h for h, _ in self.grouped()]
        self.assertNotIn("02", heads)
        self.assertIn("05", heads)

    def test_a_team_keeps_its_sessions(self):
        self.assertIn(("10", ["11"]), self.grouped())

    def test_an_advisor_with_no_list_stands_alone(self):
        self.assertIn(("01", []), self.grouped())

    # Guards: a launched session standing alone on the rail, away from its launcher.
    def test_a_launched_session_joins_its_launchers_group(self):
        self.held["05"] = {**self.held["05"], **ties.tie("10", self.held)}
        self.assertIn(("10", ["05", "11"]), self.grouped())
        # Its launcher sits on an advisor's list: the list alone fills that group.
        self.held["05"].update(ties.tie("04", self.held))
        self.assertIn(("06", ["02", "04"]), self.grouped())
        self.assertIn(("05", []), self.grouped())
        # An advisor's group is its list alone.
        self.held["05"].update(ties.tie("01", self.held))
        self.assertIn(("05", []), self.grouped())
        # Any session heads the sessions I listed under it.
        with patch.object(self.real, "listed", side_effect=lambda nn, held: {"05": ["02"]}.get(nn, [])):
            got = self.station.advisor_groups(self.teams, self.held, {**{n: {} for n in self.held}, **self.seats})
        self.assertIn(("05", ["02"]), got)

    # Guards: a new holder of a reused number heading the launches of the old holder on the rail.
    def test_a_reused_number_never_heads_the_old_holders_launches(self):
        self.held["05"] = {**self.held["05"], **ties.tie("10", self.held)}
        self.held["10"] = {**self.held["10"], "session_id": "sid-new-10"}
        self.assertIn(("05", []), self.grouped())
        self.assertIn(("10", ["11"]), self.grouped())


class Presses(Seats):
    def test_advising_on_itself_is_refused_and_types_nothing(self):
        with patch.object(advisor.page, "typable") as typable:
            said = advisor.take("06", {"act": ["advise"], "how": ["send"], "nn": ["06"]})
        self.assertEqual(said, "Session 06 cannot advise on itself. Nothing was typed.")
        self.assertFalse(typable.called)

    def test_an_unknown_button_is_refused_and_types_nothing(self):
        with patch.object(advisor.page, "typable") as typable:
            said = advisor.take("06", {"act": ["advise"], "how": ["shout"], "nn": ["02"]})
        self.assertEqual(said, "This page has no shout button. Nothing was typed.")
        self.assertFalse(typable.called)

    def test_a_malformed_number_is_refused_and_types_nothing(self):
        with patch.object(advisor.page, "typable") as typable:
            said = advisor.take("06", {"act": ["advise"], "how": ["send"], "nn": ["2x"]})
        self.assertEqual(said, "2x is not a session number. Nothing was typed.")
        self.assertFalse(typable.called)


class Drawn(unittest.TestCase):
    """What 1100 draws on the contract, from the made-up folder."""

    def setUp(self):
        world = trial.world()
        self.w = world.__enter__()
        self.addCleanup(world.__exit__, None, None, None)
        self.w.session("01", "advisor")
        advisor.keep_list("01", ["05", "10", "11"])

    def test_its_rows_draw_with_no_script(self):
        got = advisor.drawn("01")
        self.assertEqual(re.findall(r'class="row" data-nn="(\d\d)"', got), ["05", "10", "11"])
        self.assertNotIn("<script", got)

    def test_a_follow_reads_on_its_row(self):
        tt.stand(self.w, "f")
        got = advisor.drawn("01")
        self.assertIn('data-act="unfollow" title="Stop following session 05">Following</button>', got)

    def test_no_row_draws_a_drive_button_even_on_a_session_its_seat_drives(self):
        tt.stand(self.w, "g")
        got = advisor.drawn("01")
        self.assertEqual(re.findall(r'class="row" data-nn="(\d\d)"', got), ["05", "10", "11"])
        self.assertEqual(sorted(set(re.findall(r'data-act="(\w+)"', got))), ["follow", "send", "type"])
        for word in ("Drive", "Driving", "drive"):
            self.assertNotIn(word, got)

    def test_a_drive_press_is_refused_and_types_nothing(self):
        for how in ("drive", "undrive"):
            with patch.object(advisor.page, "typable") as typable:
                said = advisor.take("01", {"act": ["advise"], "how": [how], "nn": ["05"]})
            self.assertEqual(said, f"This page has no {how} button. Nothing was typed.")
            self.assertFalse(typable.called)

    def test_its_files_name_its_list_follows_and_every_record(self):
        named = advisor.files("01")
        for n in ("01", "05", "10", "11", "12"):
            self.assertIn(os.path.join(self.w.work, n, registry.RECORD), named)
        for f in (os.path.join(self.w.work, "01", advisor.LIST), advisor.follow.path("01")):
            self.assertIn(f, named)

    def test_it_has_no_page_of_its_own(self):
        self.assertEqual(advisor.LIVE, [])


# Home's own group(), run in node on one made-up session, 30 close-fixes,
# driven by 03, holding a tab of each standard kind, as the strip draws it.
GROUP = r"""
const M = {sessions: {'30': {tag: '30', name: 'close-fixes', colour: 'blue', by: '03', co: 'claude'}}, pages: {}};
const folded = new Set(), kinds = JSON.parse(require('fs').readFileSync(0, 'utf8'));
for (const kind of kinds) M.pages[kind] = {kind, nn: '30', label: 'close-fixes', waits: false};
console.log(group('30', '30', kinds, k => k === kinds[0]));
"""


class Tabs(unittest.TestCase):
    KINDS = [*advisor.page.TAB_KINDS, "plan"]

    @classmethod
    def setUpClass(cls):
        home = advisor.page.tool("workstation").around("{}", "", "")
        part = lambda pattern: re.search(pattern, home, re.S).group(0)
        script = "\n".join(part(p) for p in (
            r"const ICONS = .*?;\n", r"const AIS = .*?;\n", r"const esc = .*?;\n", r"const WORD = .*?;\n",
            r"let copies = .*?;\n", r"const mk = .*?};\n", r"function chip\(.*?\n}\n", r"const onTopic = .*?;\n", r"const drivenBy = .*?;\n",
            r"const RED = .*?;\n", r"const GOING = .*?};\n", r"function tab\(.*?\n}\n", r"function group\(.*?\n}\n")) + GROUP
        ran = subprocess.run(["node", "-e", script], input=json.dumps(cls.KINDS), capture_output=True, text=True)
        cls.drawn, cls.failed = ran.stdout, ran.stderr
        cls.tabs = {k: b for b, k in re.findall(r'(<button class="b0 wtab[^>]*data-k="([^"]+)".*?</button>)',
                                                ran.stdout, re.S)}

    def test_a_standard_tab_shows_its_icon_alone(self):
        self.assertEqual(sorted(self.tabs), sorted(self.KINDS), self.failed or self.drawn)
        for kind, drawn in self.tabs.items():
            seen = re.sub(r"<svg.*?</svg>|<[^>]+>", "", drawn, flags=re.S).strip()
            self.assertEqual((seen, drawn.count("<svg")), ("", 1), f"{kind}'s tab reads: {drawn}")
        head = re.search(r'<button class="b0 ghead".*?</button>', self.drawn, re.S).group(0)
        self.assertEqual(re.sub(r"<svg.*?</svg>|<[^>]+>", "", head, flags=re.S), "30 close-fixes")

    def test_a_tabs_hover_line_still_says_its_word(self):
        self.assertEqual(sorted(self.tabs), sorted(self.KINDS), self.failed)
        words = {**{k: w for k, (w, _) in advisor.page.TAB_KINDS.items()}, "plan": "Team"}
        for kind, drawn in self.tabs.items():
            line = f"{words[kind]} · 30 · close-fixes · driven by 03"
            self.assertIn(f'data-hint="{line}"', drawn, kind)
            self.assertIn(f'aria-label="{line}"', drawn, kind)


BROWSERS = trial.SERVER + trial.CAUGHT + tt.SNAP + r"""
const url = base + '/p/transcript/01';
const opened = () => !!document.querySelector('#adv.open');
const key = p => p.evaluate(() => { const w = document.getElementById('watch'); return w && !('busy' in w.dataset) ? w.dataset.key : ''; });
// The page sits at its newest turn, where it lands, and its First button
// has caught up: grey only while the page sits at its top.
const steady = () => {
  const s = document.getElementById('scroll'), f = document.getElementById('first');
  return !!document.querySelector('#adv.open') && s.scrollTop >= s.scrollHeight - s.clientHeight - 2
    && f.disabled === s.scrollTop <= 2;
};
// Page p stands on the picture fresh page c was drawn from: 1100's same
// key, both steady.
const caught = async (p, c) => {
  await stands(c, steady);
  for (let i = 0; i < 160 && await key(p) !== await key(c); i++) await wait(50);
  await stands(p, steady);
};

(async () => {
  for (const engine of engines) {
    ENGINE = engine.name();
    const browser = await engine.launch({headless: true});
    const context = await browser.newContext({viewport: {width: 1000, height: 760}});
    const open = opener(context);

    // A changed panel, put in place, equals the page drawn fresh, state by state.
    await state('0');
    const b = await open(), c = await open();
    await b.goto(url);
    await stands(b, opened);
    let same = [];
    for (const name of ['l', 'f', 'g', '0']) {
      await state(name);
      await c.goto(url);
      await caught(b, c);
      same.push(await snap(b) === await snap(c) ? name : name + ' differs');
    }
    said('fresh', same.every(s => !s.includes('differs')) && b.loads === 1, `put in place, then drawn fresh: ${same.join(', ')}; ${b.loads} load`);
    await b.close();
    await c.close();

    // Closed, it stays closed while its rows change; a Type pressed types;
    // my typing holds, in one load. Its list names 05 alone.
    await state('0');
    await state('l');
    const t = await open();
    await t.goto(url);
    await stands(t, opened);
    await t.click('#atab');
    await t.click('#words');
    await t.keyboard.type('Which one');
    await state('f');
    await t.waitForSelector('#adv .btn.fo.on', {state: 'attached', timeout: 8000});
    await stands(t);
    const shut = await t.evaluate(() => !document.getElementById('adv').classList.contains('open'));
    await t.click('#atab');
    await t.click('#adv .row[data-nn="05"] button[data-act="type"]');
    await t.waitForFunction(() => document.querySelector('#adv .row[data-nn="05"] button[data-act="type"]').textContent === 'Typed',
                            null, {timeout: 6000}).catch(() => {});
    const line = await typedLine();
    const held = await t.evaluate(() => document.getElementById('words').value);
    said('panel', shut && line === 'Advise me on session 05. ' && held === 'Which one' && t.loads === 1,
         `closed through a change: ${shut}; Type typed "${line}"; the box read "${held}"; ${t.loads} load`);
    await t.close();
    await browser.close();
  }
})().catch(e => { console.error(e); process.exit(1); });
"""


class Browser(tt.Engines):
    SCRIPT = BROWSERS

    def test_a_changed_panel_put_in_place_equals_the_page_drawn_fresh(self):
        self.held("fresh")

    def test_the_panel_keeps_its_place_and_its_presses_while_it_changes(self):
        self.held("panel")


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0]] + [a for a in sys.argv[1:] if not re.fullmatch(r"\d{2}", a)])
