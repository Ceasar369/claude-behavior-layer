#!/usr/bin/env python3
"""Check what lib/live.py promises of a press, a resting page and a rank.

A server on this session's port, 11NN, holds made-up pages on the
contract. Each check sends presses or asks, and reads what came of them.

  A press sent twice acts once, and typing into one pane goes one at a time.
  A page that rests is drawn no sooner than its rest ends, and then.

  live-test.py [NN]

NN is the session whose port it takes: the one named, else the session
running it, else 02.
"""

import http.client
import os
import shutil
import sys
import tempfile
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, ".claude", "lib"))
import live  # noqa: E402
import page  # noqa: E402
import registry  # noqa: E402
import serve  # noqa: E402

NN = sys.argv[1] if len(sys.argv) > 1 else registry.number_of(os.environ.get("CLAUDE_CODE_SESSION_ID", "")) or "02"
PORT = 1100 + int(NN) + serve.ports.SHIFT
SKILL = f"live-test-{NN}"
# Each press that acted, and the most typing at once in one pane.
ACTED: list = []
TYPING = {"now": 0, "most": 0}


def trial(nn: str) -> str:
    return page.render(f"{nn}-trial", [("", live.watch(f"session-{nn}"))], refresh=0)


def typed() -> str:
    TYPING["now"] += 1
    TYPING["most"] = max(TYPING["most"], TYPING["now"])
    time.sleep(0.5)
    TYPING["now"] -= 1
    ACTED.append("type")
    return ""


def take(nn: str, form: dict):
    act = (form.get("act") or [""])[0]
    if act == "mark":
        ACTED.append("mark")
        return ""
    if act == "refuse":
        ACTED.append("refuse")
        return "This press is refused. Nothing was done."
    if act == "type":
        return serve.Typing(typed)
    return "This page takes no such press. Nothing was done."


# A page that rests, as home's model does: what its one file holds, and how
# often it was drawn.
MOVED_BY = os.path.join(tempfile.mkdtemp(prefix="live-test-"), "file")
DRAWS: list = []


def rests() -> tuple:
    DRAWS.append(time.time())
    with open(MOVED_BY, "rb") as f:
        return f.read(), "text/plain"


TABLE = live.Table([live.Page(serve.address("trial", r"(\d{2})"), trial, take=take),
                    live.Page("/rests", rests, files=lambda: [MOVED_BY], rest=0.5),
                    live.Page("/acts", rests, files=lambda: [MOVED_BY], acts=True)])


def write(words: str) -> None:
    with open(MOVED_BY, "w") as f:
        f.write(words)


def ask(method: str, path: str, body: str = "", timeout: float = 15) -> tuple:
    """One request's status and body, or (0, why) when the server dropped it."""
    c = http.client.HTTPConnection("127.0.0.1", PORT, timeout=timeout)
    try:
        c.request(method, path, body or None)
        r = c.getresponse()
        return r.status, r.read().decode("utf-8", "replace")
    except (http.client.HTTPException, OSError) as e:
        return 0, type(e).__name__
    finally:
        c.close()


GOOD: list = []


def check(held: bool, line: str) -> None:
    GOOD.append(held)
    print(("" if held else "FAILED: ") + line)


threading.Thread(target=serve.run, args=(SKILL, PORT, lambda: "home"),
                 kwargs=TABLE.riding(hears=lambda: []), daemon=True).start()
for _ in range(50):
    if os.path.exists(serve.pidfile(SKILL)):
        break
    time.sleep(0.1)
try:
    path = serve.address("trial", "05")
    # Guards: a press sent again acting twice, as a line typed twice into a session.
    first, again = ask("POST", path, "act=mark&press=p1"), ask("POST", path, "act=mark&press=p1")
    refused, refused_again = ask("POST", path, "act=refuse&press=p2"), ask("POST", path, "act=refuse&press=p2")
    other = ask("POST", path, "act=mark&press=p3")
    once = (first[0] == again[0] == other[0] == 303 and ACTED.count("mark") == 2 and refused == refused_again
            and refused[0] == 409 and ACTED.count("refuse") == 1)
    # Sent again while the first still types, it waits, and answers the same.
    both: list = []
    senders = [threading.Thread(target=lambda: both.append(ask("POST", path, "act=type&press=p4"))) for _ in range(2)]
    for t in senders:
        t.start()
    for t in senders:
        t.join()
    flight = [s for s, _ in both] == [303, 303] and ACTED.count("type") == 1
    check(once and flight,
          f"A press sent twice acted once: done answered {first[0]} then {again[0]}, refused {refused[0]} then "
          f"{refused_again[0]}, and one sent again while it typed acted {ACTED.count('type')} time.")

    # Guards: two presses typing into one pane at once, their lines mixed.
    TYPING["most"] = 0
    senders = [threading.Thread(target=ask, args=("POST", path, f"act=type&press=t{i}")) for i in range(3)]
    for t in senders:
        t.start()
    for t in senders:
        t.join()
    check(TYPING["most"] == 1 and ACTED.count("type") == 4,
          f"Three presses typing into one pane typed {TYPING['most']} at a time.")

    # Guards: home drawn again at every write of every session, 25 times in ten seconds on 2 December.
    write("0")
    ask("GET", "/rests")
    for n in range(1, 21):
        write(str(n))
        ask("GET", "/rests")
        time.sleep(0.1)
    gaps = [b - a for a, b in zip(DRAWS, DRAWS[1:])]
    check(len(DRAWS) <= 6 and min(gaps, default=0) >= 0.5,
          f"Asked 21 times in two seconds, its file written each time, a page that rests drew {len(DRAWS)} times.")

    # Guards: a lone write waiting for the recheck, three seconds, because its page was resting.
    ask("GET", "/heard?path=/rests&key=")
    time.sleep(1)
    write("a")
    ask("GET", "/rests")
    write("last")
    began, key = time.time(), ""
    while ask("GET", "/rests")[1] != "last" and time.time() - began < 5:
        key = ask("GET", f"/heard?path=/rests&key={key}")[1]
    took = time.time() - began
    check(took <= 1, f"A page that rested through a write showed it {took:.1f} seconds on, as its rest ended.")

    # Guards: a page I only read going before one I act on.
    ranks = [TABLE.rank(p) for p in (path, "/acts", "/rests", "/no-such-page")]
    check(ranks == [serve.ACT, serve.ACT, serve.READ, serve.ACT],
          f"A page with a press, one said to act, one I read and an address the table lacks rank {ranks}.")
finally:
    shutil.rmtree(os.path.dirname(serve.pidfile(SKILL)), ignore_errors=True)
    shutil.rmtree(os.path.dirname(MOVED_BY), ignore_errors=True)
sys.exit(0 if GOOD and all(GOOD) else 1)
