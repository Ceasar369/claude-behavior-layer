#!/usr/bin/env python3
"""Check 1100 passes /almanac/ to band 00's 1500, keeps its own pages, and answers while 1500 is down."""

import importlib.util
import os
import socket
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "lib"))
import project  # noqa: E402
import serve  # noqa: E402


def load(name: str):
    spec = importlib.util.spec_from_file_location(name.replace("-", "_") + "_almanac_test",
                                                  os.path.join(HERE, name + ".py"))
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    return tool


dashboard = load("sessions-dashboard")


class Through(unittest.TestCase):
    # Guards: the almanac sent anywhere but 1500, the prototypes anywhere but 1400, 1100's
    # own pages passed away, or 1500 down left unanswered.
    def test_1100_passes_the_almanac_to_1500_and_keeps_the_rest(self):
        passes = dashboard.passes()
        self.assertEqual(serve.passing(passes, "/almanac/", False), 1500 + project.SHIFT)
        self.assertEqual(serve.passing(passes, "/almanac/flows/x.js", False), 1500 + project.SHIFT)
        port = dashboard.views.prototypes.PORT
        self.assertEqual(serve.passing(dashboard.passes(), "/proto/x/g1/v1", False), port)
        self.assertIsNone(serve.passing(dashboard.passes(), "/library", False))

        with socket.socket() as s:
            s.bind(("localhost", 0))
            free = s.getsockname()[1]
        got = []

        class Asked:
            def send(self, body, kind, status=200):
                got.append((body, status))

        serve.tunnel(Asked(), free)
        self.assertEqual(got, [(f"{free} is not answering.".encode(), 502)])


if __name__ == "__main__":
    unittest.main()
