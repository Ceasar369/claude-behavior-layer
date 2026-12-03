#!/usr/bin/env python3
"""Check phone.py runs one phone on this Mac at a time, on a stand-in phone.

The stand-in is a made-up xcrun and a made-up axe, in STAND: its simctl
keeps a made-up device list. No real phone boots, and no test reads or
writes the Mac's real turn: HOME is a folder of the test's own.

  phone-test.py              the check, on the stand-in
  phone-test.py serve NN     the whole of 1100, on lib/trial.py's made-up
                             sessions, at 11NN: what a real phone's proof opens
"""

import importlib.util
import os
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = tempfile.mkdtemp(prefix="phone-test-")
# The stand-in's settings, for this process and every keeper it starts: the phone idles out after 4 s.
os.environ.update(PHONE_HOME=os.path.join(ROOT, "home"), PHONE_XCRUN=os.path.join(ROOT, "xcrun"),
                  PHONE_AXE=os.path.join(ROOT, "axe"), PHONE_IDLE="4", PHONE_SETTLE="0.2",
                  STAND=os.path.join(ROOT, "stand"))

# Shared by both stand-ins: each call is one line of STAND/log.
COMMON = r'''
import json, os, sys
stand = os.environ["STAND"]
os.makedirs(stand, exist_ok=True)
def log(line):
    with open(os.path.join(stand, "log"), "a") as f:
        f.write(line + "\n")
a = sys.argv[1:]
'''

# The made-up xcrun; the device list is STAND/devices.json.
XCRUN = COMMON + r'''
listed = os.path.join(stand, "devices.json")
devices = json.load(open(listed)) if os.path.exists(listed) else []
def keep():
    json.dump(devices, open(listed, "w"))
def booted():
    return sum(d["state"] == "Booted" for d in devices)
if a == ["simctl", "list", "devices"]:
    print("== Devices ==\n" + "".join("    %s (%s) (%s) \n" % (d["name"], d["udid"], d["state"]) for d in devices))
elif a[:3] == ["simctl", "list", "devices"]:
    print(json.dumps({"devices": {"iOS-26-2": [{"name": d["name"], "udid": d["udid"]} for d in devices]}}))
elif a[:2] == ["simctl", "create"]:
    devices.append({"name": a[2], "udid": "UDID-%d" % len(devices), "state": "Shutdown"}); keep()
    log("create " + a[2]); print(devices[-1]["udid"])
elif a[:2] == ["simctl", "bootstatus"]:
    for d in devices:
        if d["udid"] == a[2]: d["state"] = "Booted"
    keep(); log("boot %s · booted %d" % (a[2], booted()))
elif a[:2] == ["simctl", "shutdown"]:
    for d in devices:
        if d["udid"] == a[2]: d["state"] = "Shutdown"
    keep(); log("shutdown " + a[2])
elif a[:2] == ["simctl", "spawn"]:
    log("disable")
else:
    log("unknown " + " ".join(a)); sys.exit(1)
'''

# The made-up axe: it logs each call.
AXE = COMMON + r'''
log("axe " + a[0])
'''


def phone(*argv, wait=True):
    """phone.py, run as a session would, with the stand-in's settings."""
    call = [sys.executable, os.path.join(HERE, "phone.py"), *argv]
    if not wait:
        return subprocess.Popen(call, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    return subprocess.run(call, capture_output=True, text=True, timeout=60)


def logged() -> list:
    try:
        with open(os.path.join(ROOT, "stand", "log")) as f:
            return f.read().splitlines()
    except OSError:
        return []


def free(seconds=20) -> bool:
    """True once nobody's keeper holds the phone."""
    for _ in range(int(seconds * 10)):
        if "turn is free" in phone("status").stdout:
            return True
        time.sleep(0.1)
    return False


class Phone(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.makedirs(os.path.join(ROOT, "stand"), exist_ok=True)
        for name, body in (("xcrun", XCRUN), ("axe", AXE)):
            with open(os.path.join(ROOT, name), "w") as f:
                f.write(f"#!{sys.executable}\n" + body)
            os.chmod(os.path.join(ROOT, name), 0o755)

    def setUp(self):
        self.assertTrue(free(), "a keeper from an earlier test still holds the phone")
        if os.path.exists(os.path.join(ROOT, "stand", "log")):
            os.remove(os.path.join(ROOT, "stand", "log"))

    def tearDown(self):
        for nn in ("05", "06"):
            phone("stop", nn)
        free()

    # Guards: a second session driving another's phone, or two phones booted at once freezing this Mac.
    def test_a_second_session_waits_its_turn_and_two_phones_never_run_at_once(self):
        self.assertEqual(phone("home", "05").returncode, 0)
        second = phone("home", "06", wait=False)
        time.sleep(1)
        self.assertIsNone(second.poll(), "session 06 used the phone while 05 held it")
        self.assertIn("Session 05 holds the phone", phone("status").stdout)
        self.assertEqual(phone("stop", "05").stdout.strip(), "Session 05's phone is shut down. The turn is free.")
        said, _ = second.communicate(timeout=30)
        self.assertEqual(second.returncode, 0, said)
        self.assertIn("waits · behind session 05", said)
        boots = [line for line in logged() if line.startswith("boot")]
        # A new phone boots twice, trimmed between, so the count of boots is not asked: only
        # that each session booted, and never beside another booted phone.
        self.assertGreaterEqual(len(boots), 2)
        self.assertEqual({b.split(" · ")[1] for b in boots}, {"booted 1"})


def serving(nn: str) -> None:
    """1100, whole, on the made-up sessions, at 11NN, until killed."""
    sys.path.insert(0, os.path.join(os.path.dirname(HERE), "lib"))
    import trial
    spec = importlib.util.spec_from_file_location("dashboard", os.path.join(HERE, "sessions-dashboard.py"))
    dashboard = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(dashboard)
    with trial.world(), mock.patch.object(sys, "argv", ["sessions-dashboard.py", "serve", "--port",
                                                         str(1100 + int(nn) + dashboard.ports.SHIFT)]):
        dashboard.main()


if __name__ == "__main__":
    if sys.argv[1:2] == ["serve"]:
        serving(sys.argv[2])
    else:
        unittest.main()
