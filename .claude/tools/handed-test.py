#!/usr/bin/env python3
"""Check hooks/handed.py reads no words handed from a fence, Done or Running, on a real turn."""

import importlib.util
import os
import unittest

HOOK = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "hooks", "handed.py")
spec = importlib.util.spec_from_file_location("handed", HOOK)
handed = importlib.util.module_from_spec(spec)
spec.loader.exec_module(handed)

# Session 07's turn at 11:49 on 23 November, word for word, held once. Its
# block is my note on session 02's wave, which 07 does not drive. Sessions
# 06 and 08, which it drives, sit in its fold table, under Done and under Running.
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
    # Guards: the 23 November incident, session 07's turn held for sessions it only listed.
    def test_sessions_named_only_in_a_fence_done_or_running_hand_nothing(self):
        self.assertEqual(handed.handed(SEVEN) & {"06", "08"}, set())


if __name__ == "__main__":
    unittest.main()
