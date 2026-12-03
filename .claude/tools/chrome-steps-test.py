#!/usr/bin/env python3
"""Check hooks/chrome-steps.py holds a turn handing me steps in my Chrome, and passes every other."""

import json
import os
import subprocess
import sys
import unittest

HOOK = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "hooks", "chrome-steps.py")

# Session 30's turn of 27 November, at 20:06, as it read.
CODES = """# Two sign-in codes to enter

Session 32 needs two sign-ins, each by a code.

1. Open **https://login.example.com/device**, as me@example.com.
2. Type Mail's code **ABCD12345**, then press **Next**.
3. Open the same address again, in a fresh tab.

**Your move**

Action: do steps 1 to 5 above, before 20:19."""

# A Send on our own console, its email to an address nobody reads.
SEND = """# Bounce test five is typed

The form on admin.example.com/support/new is ready.

**Your move**

Action: press Send the message in the second tab."""


def held(text: str, active: bool = False) -> str:
    got = subprocess.run([sys.executable, HOOK], input=json.dumps(
        {"last_assistant_message": text, "stop_hook_active": active}), capture_output=True, text=True, timeout=30)
    return json.loads(got.stdout)["reason"] if got.stdout.strip() else ""


class ChromeSteps(unittest.TestCase):

    # Guards: the incident of 27 November: session 30 handed me two sign-in codes to type.
    def test_session_30s_codes_turn_is_held(self):
        said = held(CODES)
        self.assertIn("https://login.example.com/device", said)
        self.assertIn("in a fresh tab", said)
        self.assertIn("`drive-chrome`", said)

    def test_a_turn_held_once_ends_the_second_time(self):
        self.assertEqual(held(CODES, active=True), "")

    # Guards: 28 November: session 19 left me a Send that only I would read.
    def test_a_send_only_i_read_is_held(self):
        self.assertIn("admin.example.com/support/new", held(SEND))

    def test_every_other_turn_passes(self):
        for text in (CODES.replace("Action: do steps", "Ruling: do steps"),
                     CODES + "\n\nSession 33 clicks in your Chrome.",
                     CODES.replace("Type Mail's code", "Type your password, then the code"),
                     SEND.replace("Send the message", "Send to the client, a real person,"),
                     "# Launch ready\n\nOpen http://localhost:1100/p/launch/04.\n\n**Your move**\n\n"
                     "Action: press Launch on 1100."):
            self.assertEqual(held(text), "", text)


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0]], verbosity=1)
