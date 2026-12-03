#!/usr/bin/env python3
"""Check that my advisor's launch is refused without --for me.

Session 01, 01-advisor, launches a session with no --for me: refused."""

import importlib.util
import os
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("launch_tool_test", os.path.join(HERE, "launch.py"))
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)


class AdvisorLaunch(unittest.TestCase):
    # Guards: the refusal of a launch by my advisor's seat without --for me
    def test_advisor_session_without_for_me_is_refused(self):
        self.assertTrue(tool.refusal("01-advisor", "session", False))


if __name__ == "__main__":
    unittest.main()
