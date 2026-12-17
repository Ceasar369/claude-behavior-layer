#!/usr/bin/env python3
"""Check hooks/chrome-steps.py holds a turn handing me steps in my Chrome, and passes every other."""

import json
import os
import subprocess
import sys
import unittest

HOOK = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "hooks", "chrome-steps.py")

# A real turn, as it read.
CODES = """# Two login codes to enter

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

    # Guards: a session handing me two login codes to type, or a Send only I would read.
    # A turn held once ends the second time, and every other turn passes.
    def test_a_turn_handing_me_chrome_steps_is_held_once_and_every_other_passes(self):
        said = held(CODES)
        self.assertIn("https://login.example.com/device", said)
        self.assertIn("in a fresh tab", said)
        self.assertIn("`session-chrome`", said)
        self.assertEqual(held(CODES, active=True), "")
        self.assertIn("admin.example.com/support/new", held(SEND))
        for text in (CODES.replace("Action: do steps", "Ruling: do steps"),
                     CODES + "\n\nSession 33 clicks in your Chrome.",
                     CODES.replace("Type Mail's code", "Approve on your phone, then type the code"),
                     SEND.replace("Send the message", "Send to the client, a real person,"),
                     "# Launch ready\n\nOpen http://localhost:1100/p/launch/04.\n\n**Your move**\n\n"
                     "Action: press Launch on 1100."):
            self.assertEqual(held(text), "", text)

    # Guards: a link inside a copy block of text for me to paste, read as a step in my Chrome.
    def test_a_link_inside_a_copy_block_is_text_to_paste_never_a_step(self):
        copy = ("# The guide's text\n\nPaste this into the guide.\n\n▼▼▼ START COPY ▼▼▼\n\n"
                "Read https://docs.example.com/start first.\n\n▲▲▲ END COPY ▲▲▲\n\n"
                "**Your move**\n\nAction: paste the text into the guide.")
        self.assertEqual(held(copy), "")
        self.assertIn("docs.example.com/start", held(copy.replace("▼▼▼ START COPY ▼▼▼", "")
                                                       .replace("▲▲▲ END COPY ▲▲▲", "")))

    # Guards: a session handing me a dashboard's navigation up to a removal press, or asking me to
    # read a dashboard myself. A delete exempts only its last press; an Answer naming a dashboard
    # is held. A line my own buttons type passes.
    def test_a_delete_exempts_only_its_last_press_and_an_answer_naming_a_dashboard_is_held(self):
        delete = ("# Old record goes\n\nOpen https://www.ovh.com/manager/dns, then the zone.\n\n"
                  "**Your move**\n\nAction: press Delete on the old record.")
        said = held(delete)
        self.assertIn("www.ovh.com/manager/dns", said)
        self.assertIn("Only its last press, the delete, stays mine", said)
        self.assertEqual(held(delete.replace("Open https", "A session runs `session-chrome` up to Delete, on https")), "")
        answer = "# Origin check\n\nIt guards the server.\n\n**Your move**\n\nAnswer: what does Cloudflare's {}?"
        self.assertIn("dashboard", held(answer.format("dashboard show for origin")))
        self.assertIn("dash.cloudflare.com", held(answer.format("page at dash.cloudflare.com say")))
        for text in (answer.format("origin check guard, in your words"),
                     answer.format("Dashboard look need, its rows or its cards"),
                     "# Sign-up ready\n\nIt holds.\n\n**Your move**\n\nAction: type your passkey as me@example.com.",
                     answer.format("dashboard show") + "\n\nA session runs `session-chrome` there.",
                     "# Resume ready\n\nIt holds.\n\n**Your move**\n\nRuling: resume the drive. Say \"Resume the drive.\"",
                     "# Verdicts ready\n\nIt holds.\n\n**Your move**\n\nAction: send my verdicts on session 02's page.",
                     "# Stop ready\n\nIt holds.\n\n**Your move**\n\nAction: stop this session. Type `/9-stop`."):
            self.assertEqual(held(text), "", text)


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0]], verbosity=1)
