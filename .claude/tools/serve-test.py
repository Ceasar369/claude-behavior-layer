#!/usr/bin/env python3
"""serve-test.py — checks lib/serve.py's server.

A server, on 12NN, holds watches. A held watch survives a socket
numbered past 1024, which select() refuses. A page drawn off the queue,
as the launch page is, holds its watch once it wears its new key, though
no file was written.

  serve-test.py [NN]     NN, else the session running it, else 06
"""

import http.client
import os
import resource
import shutil
import sys
import threading
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, ".claude", "lib"))
import registry  # noqa: E402
import serve  # noqa: E402

NN = sys.argv[1] if len(sys.argv) > 1 else registry.number_of(os.environ.get("CLAUDE_CODE_SESSION_ID", "")) or "06"
PORT = 1100 + int(NN) + serve.ports.SHIFT

HEARD_PORT = PORT + 100
HEARD_SKILL = f"serve-test-heard-{NN}"
serve.HOLD = 2
# A page drawn off the queue, as the launch page is, whose key moves with
# no file written, as a pane opening moves it.
MOVES = ["a"]


def typed(path):
    if path != "/typed":
        return None
    worn = MOVES[0]
    return serve.Typing(lambda: f'<div id="watch" data-key="{worn}"></div>')


def serving(skill: str, port: int, render, **more) -> None:
    """A server on its own thread, up once its pid file is written."""
    threading.Thread(target=serve.run, args=(skill, port, render), kwargs=more, daemon=True).start()
    for _ in range(50):
        if os.path.exists(serve.pidfile(skill)):
            break
        time.sleep(0.1)


def asked_of_heard(path: str, headers: dict | None = None) -> http.client.HTTPConnection:
    """A GET sent to the watches' server, its answer not yet read."""
    c = http.client.HTTPConnection("127.0.0.1", HEARD_PORT, timeout=10)
    c.request("GET", path, headers=headers or {})
    return c


def get(path: str) -> str:
    return asked_of_heard(path).getresponse().read().decode()


class HeardTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        serving(HEARD_SKILL, HEARD_PORT, lambda: '<div id="watch" data-key="k"></div>',
                recheck=1.5, route=typed, keyof=lambda p: MOVES[0] if p == "/typed" else None)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(os.path.dirname(serve.pidfile(HEARD_SKILL)), ignore_errors=True)

    # Guards: the 10 November reload storm: a page drawn off the queue reloads nonstop.
    def test_a_page_drawn_off_the_queue_holds_its_watch_once_it_wears_its_new_key(self):
        was = get("/typed").split('data-key="')[1].split('"')[0]
        threading.Thread(target=get, args=(f"/heard?path=/typed&key={was}",), daemon=True).start()
        time.sleep(0.2)
        MOVES[0] = "b"
        wears = get("/typed").split('data-key="')[1].split('"')[0]
        asked = time.time()
        told = get(f"/heard?path=/typed&key={wears}")
        # Told at once, it would reload nonstop.
        self.assertEqual((wears, told), ("b", "b"))
        self.assertGreaterEqual(time.time() - asked, 1)

    # Guards: the 6 November incident: every held watch broke past socket 1024.
    def test_a_watch_held_on_a_socket_past_1024_answers_once_its_hold_is_up(self):
        # A new socket takes the lowest free number: fill every one below 1100,
        # so both ends of the watch land past 1024.
        soft, hard = resource.getrlimit(resource.RLIMIT_NOFILE)
        resource.setrlimit(resource.RLIMIT_NOFILE, (max(soft, min(hard, 4096)), hard))
        filler = []
        try:
            while True:
                fd = os.open(os.devnull, os.O_RDONLY)
                if fd >= 1100:
                    os.close(fd)
                    break
                filler.append(fd)
            r = asked_of_heard("/heard?path=/&key=k").getresponse()
            self.assertEqual((r.status, r.read()), (200, b"k"))
        finally:
            for fd in filler:
                os.close(fd)


if __name__ == "__main__":
    unittest.main(argv=sys.argv[:1])
