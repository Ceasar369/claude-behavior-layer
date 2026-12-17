#!/usr/bin/env python3
"""Check hooks/handed.py reads no words handed from a fence, Done or Running, and holds words for my co-founder, on real turns."""

import importlib.util
import json
import os
import subprocess
import sys
import unittest

HOOK = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "hooks", "handed.py")
spec = importlib.util.spec_from_file_location("handed", HOOK)
handed = importlib.util.module_from_spec(spec)
spec.loader.exec_module(handed)

# A real turn, word for word, held once. Its block is my note on another session's wave, which
# the turn does not drive. The sessions it drives sit in its fold table, under Done and under Running.
SEVEN = """# Note to add for session 02

```
Item                          Your words, in brief                    Became
48 · A real table             Agreed                                  agreed; session 08 builds it
49 · Steps come as a chart    Agreed                                  agreed; session 08 builds it
50 · Flow 46's build          Give me words to add to my wave 9 note  answered below
51 · Nothing                  Agreed                                  agreed
```

I read your note on session 02's wave 9.

It holds two build points, and nothing on pictures.

Add the block below under it.

It covers pictures, the build, and the closing page.

▼▼▼ START COPY ▼▼▼

Three more things, from your next wave on. First, pictures. Steps in order come as a chart, never a table.

▲▲▲ END COPY ▲▲▲

**Done**

- Wave 12 closed on session 07's page.
- Session 08 launched, named `helper clarify tables`, on account 1, Opus.

**Running**

- Session 06 sorts the 422 questions. Session 08 builds the tables. A wait wakes me when either reports.

**Your move**

Action: add the block to your wave 9 note, on session 02's page.
"""


class Handed(unittest.TestCase):
    # Guards: a turn held for sessions it only listed.
    def test_sessions_named_only_in_a_fence_done_or_running_hand_nothing(self):
        self.assertEqual(handed.handed(SEVEN) & {"06", "08"}, set())

    # Guards: points for my co-founder gathered in a message and sent by hand;
    # they belong in the almanac's open points.
    def test_words_for_my_co_founder_are_held_once_and_words_for_a_session_pass(self):
        def held(said: str, active: bool = False) -> str:
            got = subprocess.run([sys.executable, HOOK], capture_output=True, text=True, timeout=30, input=json.dumps(
                {"session_id": "none", "last_assistant_message": said, "stop_hook_active": active}))
            return json.loads(got.stdout)["reason"] if got.stdout.strip() else ""
        block = "\n\n▼▼▼ START COPY ▼▼▼\n\nMust we confirm that email first?\n\n▲▲▲ END COPY ▲▲▲\n\n**Your move**\n\n"
        for said in ("# Ready\n\n**Your move**\n\nAction: send the message above to your co-founder.",
                     "# Ready\n\n**Your move**\n\nAction: send your co-founder the message from session 01's pane.",
                     "# Ready\n\nFor your co-founder, by email or text:" + block + "Ruling: keep these words."):
            self.assertIn("open point", held(said), said)
            self.assertEqual(held(said, active=True), "")
        for said in ("# Fix\n\nYour co-founder reads it there.\n\nSend to session 01." + block
                     + "Action: send session 01 the words above.",
                     "# Fix\n\n**Your move**\n\nAction: send session 01 the message to your co-founder.",
                     "# Fix\n\n- ❌ \"Action: send the message above to your co-founder.\"\n\n**Your move**\n\n"
                     "Action: press Launch on 1100.",
                     "# Fold\n\n**Your move**\n\nAction: send your co-founder's answers' verdicts on session 02's page."):
            self.assertEqual(held(said), "", said)


if __name__ == "__main__":
    unittest.main()
