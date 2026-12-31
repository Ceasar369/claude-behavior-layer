#!/usr/bin/env python3
"""Check the Explanation tab never writes over unreadable document numbers, and each Copy holds its source."""

import html
import importlib.util
import os
import re
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("explanation_page_test", os.path.join(HERE, "explanation-page.py"))
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)
import trial  # noqa: E402

# A second document, beside the trial one the made-up folder holds.
SECOND = "# A second document\nIts line.\n\n## Its section\nWords.\n"


class Drawn(unittest.TestCase):
    def setUp(self):
        world = trial.world()
        self.w = world.__enter__()
        self.addCleanup(world.__exit__, None, None, None)

    # Guards: kept document numbers and written times silently written over once they cannot be read.
    def test_numbers_cut_short_are_never_written_over_and_lose_no_row(self):
        self.w.put("05", "explanations/second.md", SECOND)
        tool.numbered("05")
        book = os.path.join(tool.folder("05"), tool.NUMBERS)
        with open(book) as f:
            text = f.read()
        for cut in range(len(text)):
            with open(book, "w") as f:
                f.write(text[:cut])
            got = tool.pictured("05")
            self.assertNotIn("failed to draw", got, f"cut at {cut}")
            self.assertIn("A trial document", got, f"cut at {cut}: a row was lost")
            self.assertIn("A second document", got, f"cut at {cut}: a row was lost")
            if cut:
                with open(book) as f:
                    self.assertEqual(f.read(), text[:cut], f"cut at {cut}: the numbers were written over")

    # Guards: a section's Copy missing, or copying another section's words or a mangled source;
    # a section's Copy read alone saying Figure 1 under the page's Figure 2, or its numbered
    # titles no longer read as titles when pasted back.
    def test_each_section_carries_a_copy_of_its_own_source(self):
        src = ("# Title\nLine.\n\n## Summary\nThree <words>.\n\n## One\n```mermaid\nflowchart TD\n"
               '  a["## not a heading"] --> b["B"]\n```\nFigure: A chart.\n\n## Two\nLast.\n')
        drawn = tool.draw(tool.read(src), "t", src=src)
        got = [html.unescape(t) for t in re.findall(
            r'<button type="button" class="cp ed-cp"[^>]*>.*?</button><div class="txt" hidden>(.*?)</div>', drawn, re.S)]
        self.assertEqual(got, ["## Summary\nThree <words>.",
                               '## One\n```mermaid\nflowchart TD\n  a["## not a heading"] --> b["B"]\n```\nFigure 1: A chart.',
                               "## Two\nLast."])

        src ="# T\nLine.\n\n## One\n" + CHART + TABLE + "## Two\n" + CHART + TABLE
        doc = tool.read(src)
        drawn = tool.draw(doc, "t", src=src)
        got = [html.unescape(t) for t in re.findall(r'class="cp ed-cp"[^>]*>.*?</button><div class="txt" hidden>(.*?)</div>',
                                                    drawn, re.S)]
        self.assertIn("Figure 2: A chart.", got[1])
        self.assertIn("Table 2: A table.", got[1])
        self.assertIn('<span class="ed-fn">Figure 2</span>', drawn)
        again = tool.read("# T\nLine.\n\n" + got[1])
        self.assertEqual(again["charts"][0]["caption"], "A chart.")
        self.assertEqual(again["sections"][0]["blocks"][-1][0], "fig")


class Pressed(unittest.TestCase):
    # Guards: a copy block's Copy, in a walk document, doing nothing when pressed.
    def test_a_copy_blocks_copy_puts_its_words_on_the_clipboard(self):
        src = "# T\nLine.\n\n## One\nPaste this.\n\n▼▼▼ START COPY ▼▼▼\n\necho hi\n\n▲▲▲ END COPY ▲▲▲\n"
        drawn = (tool.draw(tool.read(src), "t", src=src)
                 + "<script>\n" + tool.page.shared("explanation.js") + "</script>\n")
        got = tool.headless(PRESS, drawn, capture=True)
        self.assertEqual(got.stdout.strip(), "Copied", got.stderr[-600:])


# The page, on stdin, pressed on its first copy block's Copy: the button's word after.
PRESS = r"""
const path = require('path');
const bin = process.env.PATH.split(':').find(p => p.includes('_npx') && p.endsWith(path.join('node_modules', '.bin')));
const {chromium} = require(path.join(bin, '..', 'playwright'));
const html = require('fs').readFileSync(0, 'utf8');
(async () => {
  const browser = await chromium.launch({headless: true});
  const p = await browser.newPage();
  await p.route('http://explanation.test/', r => r.fulfill({contentType: 'text/html', body: html}));
  await p.goto('http://explanation.test/');
  await p.click('.copy .cp');
  await p.waitForTimeout(200);
  console.log(await p.textContent('.copy .cp span'));
  await browser.close();
})().catch(e => { console.error(e); process.exit(1); });
"""

TABLE = "| A | B |\n|---|---|\n| 1 | 2 |\nFigure: A table.\n\n"
CHART = "```mermaid\nflowchart TD\n  a[\"A\"] --> b[\"B\"]\n```\nFigure: A chart.\n\n"


class TablesOverCharts(unittest.TestCase):
    # Guards: a path explained in tables, with few charts, passing the check.
    def test_a_section_with_more_tables_than_charts_fails_and_a_lone_table_passes(self):
        doc = tool.read("# T\nLine.\n\n## Path\n" + TABLE + TABLE + CHART
                        + "## Even\n" + TABLE + TABLE + CHART + CHART
                        + "## Lone\n" + TABLE)
        got = tool.tables_over_charts(doc)
        self.assertEqual(len(got), 1)
        self.assertIn('"Path" holds 2 tables and 1 charts', got[0])
        # Guards: an item's comparison beside its table of dates failing its wave's document.
        compared = "| Point | Today | Proposed |\n|---|---|---|\n| A | b | c {New} |\nFigure: One point.\n\n"
        self.assertEqual(tool.tables_over_charts(tool.read("# T\nLine.\n\n## Item\n" + TABLE + compared)), [])


class LongSentences(unittest.TestCase):
    # Guards: a document's sentence past nine words passing the check.
    def test_a_ten_word_sentence_is_printed_and_a_nine_word_one_is_not(self):
        nine = "One two three four five six seven eight nine."
        ten = "One two three four five six seven eight nine ten."
        self.assertEqual(tool.long_sentences("# T\n\n" + nine + "\n"), [])
        got = tool.long_sentences("# T\n\n" + ten + "\n")
        self.assertEqual(len(got), 1)
        self.assertIn("This sentence has 10 words", got[0])


if __name__ == "__main__":
    unittest.main()
