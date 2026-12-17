#!/usr/bin/env python3
"""Check lib/typed.py tells the prompts I typed from those queued in my place, as both its readers need."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import typed  # noqa: E402
import warm  # noqa: E402


class Typed(unittest.TestCase):
    # Guards: the audit's drift: three hooks held their own lists of prompts nobody typed,
    # one with three prefixes, one with two, one with none.
    def test_only_my_own_words_are_mine_and_a_sessions_message_is_no_notice(self):
        self.assertTrue(typed.mine("Lock it in."))
        for queued in ("<task-notification>\n<task-id>b1</task-id>\n</task-notification>",
                       '<agent-message from="a1">It holds.</agent-message>',
                       "Another Claude session sent a message: the drive ended.", warm.LINE, "", "  "):
            self.assertFalse(typed.mine(queued), queued)
        session = "Another Claude session sent a message: the drive ended."
        self.assertFalse(session.startswith(typed.NOTICES))
        self.assertEqual(len(typed.NOTICES), 2)
        print("mine: my words; never a notice, a session's message or the timer's line")


if __name__ == "__main__":
    unittest.main()
