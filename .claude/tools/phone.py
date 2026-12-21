#!/usr/bin/env python3
"""phone.py — a simulated iPhone on this Mac, which any session boots, taps and pictures, one at a time."""

import argparse
import ctypes
import fcntl
import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "lib"))
import heavy  # noqa: E402
import registry  # noqa: E402

# Everything the phone's turn keeps, outside every project: one turn on this Mac.
HOME = os.environ.get("PHONE_HOME", "/tmp/layer-phone")
XCRUN = os.environ.get("PHONE_XCRUN", "xcrun")
AXE = os.environ.get("PHONE_AXE", "/opt/homebrew/bin/axe")
DEVICES = os.environ.get("PHONE_DEVICES", os.path.expanduser("~/Library/Developer/CoreSimulator/Devices"))
# Seconds the phone stays booted after its holder's last command.
IDLE = float(os.environ.get("PHONE_IDLE", "60"))
# Seconds between two looks at a phone booted outside the turn.
LOOK = float(os.environ.get("PHONE_LOOK", "60"))
# Seconds the phone stays under half a core before it is ready.
SETTLE = float(os.environ.get("PHONE_SETTLE", "10"))
NAME = "layer-phone"
KIND = ("com.apple.CoreSimulator.SimDeviceType.iPhone-13", "com.apple.CoreSimulator.SimRuntime.iOS-26-2")
DRIVER = os.path.join(HERE, "phone")
OFF = os.path.join(DRIVER, "off.txt")
TURN, HOLDER, LAST = (os.path.join(HOME, n) for n in ("turn", "holder.json", "last"))
SHOT = re.compile(r"[\w-]+/[\w-]+/[\w-]+/\d+-[\w-]+")
# Seconds a tap by words looks for its element.
LOOKING = float(os.environ.get("PHONE_LOOKING", "10"))

USAGE = """\
  phone.py open NN <url>            the page, in Safari
  phone.py tap NN <words> | <x y>   the first thing on screen labelled so, or a point, in points
  phone.py type NN <text>           refused: not proven yet
  phone.py scroll NN up|down|left|right
                                    refused: not proven yet
  phone.py turn NN upright|left|right
  phone.py home NN                  the home button
  phone.py tree NN                  each labelled thing on screen, to find what to tap
  phone.py shot NN <area>/<section>/<journey>/<number>-<name>
                                    a picture, in session NN's walk/ folder, as every picture is
  phone.py files                    what Files holds on the phone, each file and its bytes
  phone.py stop NN                  the phone shut down, and the turn given back
  phone.py status                   who holds the phone, and since when

A page proved in a desktop browser at my phone's size can still break on my
iPhone. The iOS Simulator runs the real iOS Safari, home-screen app and
Files; this drives it, with no window and no mouse of mine. The phone is one
device, NAME: an iPhone 13, my phone's glass, on iOS 26.2.

One phone runs on this Mac at a time: two booted at once took its load past
100. The phone is one turn, a lock file every caller takes. Another session's
command finding it taken prints "waits · behind session MM", and goes on once
the turn is free. A phone booted outside the turn holds it too: the keeper
boots only once no other phone reads Booted, looking again each LOOK seconds.
Before it, the phone takes this Mac's one line for heavy work, lib/heavy.py's.

Its keeper holds the turn while the phone runs. It lowers every program
under the phone's launchd_sim to the lowest priority, on the slow cores. It
trims a new phone once: OFF, the services simslim turns off (MIT,
github.com/mobai-app/simslim), all but the web's and the Share sheet's; 466
programs fell to 76. It never erases: an erase undoes the trim and forces
the costliest boot. It waits for the phone to settle, under half a core for
SETTLE seconds, and shuts it down IDLE seconds after the last command, or
at its stop. Measured on three boots of the trimmed phone: over 2 cores for
24 to 30 s, settled by 48 to 52 s, then 0 to 0.1 cores.

Its hands are AXe, github.com/cameroncooke/AXe, from Homebrew: it reads the
accessibility tree and taps, types and swipes through Apple's accessibility
layer, with nothing added inside the phone. Only turning needs an iOS UI
test, phone/Taps: AXe turns no iPhone 13. It is built once per version of
its code, under HOME."""


def alive(pid: int) -> bool:
    """True while program PID runs. No pid is no program: os.kill(0) would ask this whole group."""
    if not isinstance(pid, int) or pid <= 0:
        return False
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def holder() -> dict:
    """Who holds the turn now: {nn, pid, since, ready}, or {} when nobody's keeper runs."""
    try:
        with open(HOLDER) as f:
            held = json.load(f)
    except (OSError, ValueError):
        return {}
    return held if alive(held.get("pid")) else {}


def queued(nn: str) -> str:
    return os.path.join(HOME, f"queue-{nn}")


def lined(nn: str) -> str:
    """What session NN's keeper waits on in this Mac's line for heavy work."""
    return os.path.join(HOME, f"line-{nn}")


def stopping(nn: str) -> str:
    return os.path.join(HOME, f"stop-{nn}")


def write(path: str, text: str) -> None:
    """One file, whole, swapped in at once, so no reader meets half of it."""
    with open(path + ".part", "w") as f:
        f.write(text)
    os.replace(path + ".part", path)


def run(*argv, check=True) -> str:
    done = subprocess.run([XCRUN, *argv], capture_output=True, text=True)
    if check and done.returncode:
        raise RuntimeError(f"{' '.join(argv[:3])} failed: {(done.stderr or done.stdout).strip()[-400:]}")
    return done.stdout


def axe(*argv, check=True) -> str:
    done = subprocess.run([AXE, *argv, "--udid", device()], capture_output=True, text=True)
    if check and done.returncode:
        raise RuntimeError(f"axe {argv[0]} failed: {(done.stderr or done.stdout).strip()[-400:]}")
    return done.stdout


def device() -> str:
    """The phone's id, made the first time it is asked for."""
    for kind in json.loads(run("simctl", "list", "devices", "-j"))["devices"].values():
        for d in kind:
            if d.get("name") == NAME:
                return d["udid"]
    return run("simctl", "create", NAME, *KIND).strip()


def booted(mine: str) -> list:
    """Each other simulated phone this Mac reads Booted, by name: one booted by hand, or by another tool."""
    return [line.strip().split(" (")[0] for line in run("simctl", "list", "devices").splitlines()
            if "(Booted)" in line and mine not in line]


# ---- the phone's own programs --------------------------------------------------------

def seconds(t: str) -> float:
    s = 0.0
    for part in t.replace("-", ":").split(":"):
        s = s * 60 + float(part)
    return s


def programs(udid: str) -> dict:
    """Each program under the phone's launchd_sim, its pid to its processor seconds so far."""
    rows, top = {}, 0
    for line in subprocess.run(["ps", "-axo", "pid=,ppid=,time=,command="], capture_output=True,
                               text=True).stdout.splitlines():
        m = re.match(r"\s*(\d+)\s+(\d+)\s+(\S+)\s+(.*)", line)
        if m:
            rows[int(m[1])] = (int(m[2]), seconds(m[3]))
            if not top and "launchd_sim" in m[4] and udid in m[4]:
                top = int(m[1])
    if not top:
        return {}
    kids = {}
    for pid, (ppid, _) in rows.items():
        kids.setdefault(ppid, []).append(pid)
    mine, todo = {}, [top]
    while todo:
        p = todo.pop()
        mine[p] = rows[p][1]
        todo += kids.get(p, [])
    return mine


def lowering(udid: str, done: threading.Event, lowered: set) -> None:
    """Every program under the phone, set to the lowest priority and the slow cores as it appears."""
    while not done.is_set():
        for pid in programs(udid):
            if pid not in lowered:
                subprocess.run(["renice", "20", "-p", str(pid)], capture_output=True)
                subprocess.run(["taskpolicy", "-b", "-p", str(pid)], capture_output=True)
                lowered.add(pid)
        done.wait(0.3)


def settled(udid: str) -> float:
    """Waits until the phone's programs use under half a core for SETTLE seconds; returns the seconds waited."""
    began, calm, was, at = time.time(), 0.0, programs(udid), time.time()
    while calm < SETTLE and time.time() - began < 300:
        time.sleep(min(2.0, max(SETTLE, 0.1)))
        now, held = time.time(), programs(udid)
        cores = sum(t - was.get(p, 0.0) for p, t in held.items()) / (now - at)
        calm = calm + (now - at) if cores < 0.5 else 0.0
        was, at = held, now
    return time.time() - began


def boot(udid: str) -> None:
    run("simctl", "bootstatus", udid, "-b")


def trim(udid: str) -> None:
    """A new phone's background services turned off, once: they persist in its own launchd until an erase."""
    mark = os.path.join(HOME, f"trimmed-{udid}")
    if os.path.exists(mark):
        return
    with open(OFF) as f:
        for label in f.read().split():
            run("simctl", "spawn", udid, "launchctl", "disable", "system/" + label, check=False)
    run("simctl", "shutdown", udid, check=False)
    boot(udid)
    write(mark, "")


def unplugged(udid: str) -> bool:
    """No Mac keyboard attached, so a field touched raises the phone's own; True once done."""
    # Each boot attaches one. simctl has no word for it: only Apple's own library holds the switch.
    objc, at = ctypes.CDLL("/usr/lib/libobjc.A.dylib"), ctypes.c_void_p
    ctypes.CDLL("/Library/Developer/PrivateFrameworks/CoreSimulator.framework/CoreSimulator")
    objc.objc_getClass.restype = objc.sel_registerName.restype = at

    def send(to, name: str, *args, takes=(), gives=at):
        return ctypes.CFUNCTYPE(gives, at, at, *takes)(("objc_msgSend", objc))(to, objc.sel_registerName(name.encode()), *args)

    def words(said: str):
        return send(objc.objc_getClass(b"NSString"), "stringWithUTF8String:", said.encode(), takes=(ctypes.c_char_p,))
    xcode = subprocess.run(["xcode-select", "-p"], capture_output=True, text=True).stdout.strip()
    service = send(objc.objc_getClass(b"SimServiceContext"), "sharedServiceContextForDeveloperDir:error:", words(xcode), None, takes=(at, at))
    known = send(send(service, "defaultDeviceSetWithError:", None, takes=(at,)), "devicesByUDID")
    mine = send(send(objc.objc_getClass(b"NSUUID"), "alloc"), "initWithUUIDString:", words(udid), takes=(at,))
    found = mine and send(known, "objectForKey:", mine, takes=(at,))
    return bool(found) and send(found, "setHardwareKeyboardEnabled:keyboardType:error:", False, 0, None,
                                takes=(ctypes.c_bool, ctypes.c_ubyte, at), gives=ctypes.c_bool)


# ---- the turn ------------------------------------------------------------------------

def keep(nn: str) -> None:
    """The keeper: waits for this Mac's line, then holds the phone's turn."""
    # The line first: a walk holding it may wait for the phone, never a phone for a walk.
    os.makedirs(HOME, exist_ok=True)
    with open(lined(nn), "w") as told:
        try:
            with heavy.turn("the simulated iPhone", told):
                held_by(nn)
        finally:
            os.remove(lined(nn))


def held_by(nn: str) -> None:
    """The phone's turn: boots it lowered and trimmed, holds it, and shuts it down."""
    turn = open(TURN, "a")
    fcntl.flock(turn, fcntl.LOCK_EX)
    udid, done, lowered = "", threading.Event(), set()
    try:
        if os.path.exists(stopping(nn)):
            return
        held = {"nn": nn, "pid": os.getpid(), "since": time.strftime("%H:%M:%S"), "ready": False}
        write(HOLDER, json.dumps(held))
        udid = device()
        while others := booted(udid):
            write(HOLDER, json.dumps({**held, "behind": others[0]}))
            for _ in range(int(LOOK * 10)):
                if os.path.exists(stopping(nn)):
                    return
                time.sleep(0.1)
        write(HOLDER, json.dumps(held))
        threading.Thread(target=lowering, args=(udid, done, lowered), daemon=True).start()
        began = time.time()
        boot(udid)
        trim(udid)
        waited = settled(udid)
        print(f"{time.strftime('%H:%M:%S')} · session {nn} · booted and settled in {time.time() - began:.0f} s, "
              f"{waited:.0f} s of it settling · {len(lowered)} programs lowered", flush=True)
        write(HOLDER, json.dumps({**held, "ready": True}))
        write(LAST, "")
        while not os.path.exists(stopping(nn)) and time.time() - os.path.getmtime(LAST) <= IDLE:
            time.sleep(0.5)
    finally:
        done.set()
        if udid:
            run("simctl", "shutdown", udid, check=False)
        for path in (HOLDER, stopping(nn), queued(nn)):
            if os.path.exists(path):
                os.remove(path)
        turn.close()


def waited(nn: str) -> str:
    """The newest line the Mac's line told session NN's keeper, or ""."""
    try:
        with open(lined(nn)) as f:
            return (f.read().splitlines() or [""])[-1]
    except OSError:
        return ""


def take(nn: str) -> None:
    """Session NN holds the phone, booted and settled, once this returns; a wait is said once."""
    os.makedirs(HOME, exist_ok=True)
    held = holder()
    if held.get("nn") == nn and held.get("ready"):
        write(LAST, "")
        return
    try:
        with open(queued(nn)) as f:
            waiting = alive(int(f.read()))
    except (OSError, ValueError):
        waiting = False
    if not waiting:
        with open(os.path.join(HOME, "keeper.log"), "a") as log:
            keeper = subprocess.Popen([sys.executable, os.path.abspath(__file__), "keep", nn],
                                      stdout=log, stderr=log, start_new_session=True)
        write(queued(nn), str(keeper.pid))
    started, said = time.time(), ""
    while True:
        held = holder()
        if held.get("nn") == nn and held.get("ready"):
            print(f"phone · session {nn} holds it · ready in {time.time() - started:.0f} s", flush=True)
            return
        if held and held.get("nn") != nn and said != held["nn"]:
            said = held["nn"]
            print(f"waits · behind session {said}, which took the phone at {held['since']}", flush=True)
        elif held.get("nn") == nn and held.get("behind") and said != held["behind"]:
            said = held["behind"]
            print(f"waits · behind {said}, a phone booted outside the turn · looks again each {LOOK:.0f} s",
                  flush=True)
        elif not held and (line := waited(nn)) and said != line:
            said = line
            print(said, flush=True)
        try:
            with open(queued(nn)) as f:
                pid = int(f.read())
        except (OSError, ValueError):
            pid = 0
        if not alive(pid):
            raise RuntimeError("The phone's keeper ended before the phone was ready. See "
                               + os.path.join(HOME, "keeper.log"))
        time.sleep(0.2)


def used(nn: str, act):
    """ACT run on session NN's phone, counted as its use before and after."""
    take(nn)
    try:
        return act()
    finally:
        write(LAST, "")


# ---- what the hands do ---------------------------------------------------------------

def screen(deep: bool = False) -> list:
    """Each thing on screen, flat: (label, identifier, type, enabled, x, y, w, h), from AXe's tree."""
    # The front app's tree leaves out a sheet another program draws over it, as Safari's Share
    # sheet. DEEP adds what AXe reads at each point of a grid on the glass, 32 reads near 0.2 s
    # each. A point's frames are the sheet's own, not the glass's, so a hit stands as a 2-point box
    # round the point read: a tap lands there. Only a hit no bigger than 160 by 160 is kept.
    flat, seen = [], set()

    def add(node: dict, at=None) -> None:
        f = node.get("frame") or {}
        box = (at[0] - 1, at[1] - 1, 2.0, 2.0) if at else \
            (float(f.get("x", 0)), float(f.get("y", 0)), float(f.get("width", 0)), float(f.get("height", 0)))
        t = (str(node.get("AXLabel") or ""), str(node.get("AXUniqueId") or ""), str(node.get("type") or ""),
             node.get("enabled", True) is not False, *box)
        if t not in seen:
            seen.add(t)
            flat.append(t)
        for child in node.get("children") or []:
            add(child, at)

    def read(at=None) -> None:
        # A point read fails where nothing stands, as mid-animation: that point adds nothing.
        said = axe("describe-ui", "--minimal-keys", *(["--point", f"{at[0]},{at[1]}"] if at else []), check=not at)
        try:
            tree = json.loads(said or "[]")
        except ValueError:
            tree = []
        for node in tree if isinstance(tree, list) else [tree]:
            f = node.get("frame") or {}
            if not at or (0 < f.get("width", 0) <= 160 and 0 < f.get("height", 0) <= 160):
                add(node, at)

    read()
    if deep and flat and flat[0][6]:
        w, h = flat[0][6], flat[0][7]
        for y in range(1, 9):
            for x in range(1, 5):
                read((int(w * (2 * x - 1) / 8), int(h * (2 * y - 1) / 16)))
    return flat


def found(things: list, asked: str, loose: bool = True):
    """The first enabled thing on the glass labelled ASKED, a button first, else None; containing it when LOOSE."""
    # "More in actionGroupCell" also asks for that identifier.
    words, _, within = asked.partition(" in ")
    glass = things[0][6:8] if things and things[0][6] else (10000, 10000)
    for exact in (True, False) if loose else (True,):
        hits = [t for t in things if t[3] and t[6] > 0 and t[7] > 0
                and 0 <= t[4] + t[6] / 2 <= glass[0] and 0 <= t[5] + t[7] / 2 <= glass[1]
                and (t[0].casefold() == words.casefold() if exact else words.casefold() in t[0].casefold())
                and (not within or t[1] == within)]
        if hits:
            return sorted(hits, key=lambda t: t[2] != "Button")[0]
    return None


def tap(nn: str, words: str) -> str:
    """A point, or the first thing on screen labelled WORDS, looked for up to LOOKING seconds."""
    # Its exact label alone for the first 3 s, so "Share" never takes "Shared" while Share is still
    # coming. An app icon on a later home-screen page is reached by paging, three pages at most.
    xy = words.split()
    if len(xy) == 2 and all(re.fullmatch(r"\d+(\.\d+)?", v) for v in xy):
        used(nn, lambda: axe("tap", "-x", xy[0], "-y", xy[1]))
        return f"{xy[0]},{xy[1]}"
    take(nn)
    began, paged, deep = time.time(), 0, False
    while True:
        things = screen(deep)
        hit = found(things, words, loose=time.time() - began > 3)
        if not hit and not deep:
            deep = True
            continue
        if hit:
            x, y = round(hit[4] + hit[6] / 2), round(hit[5] + hit[7] / 2)
            used(nn, lambda: axe("tap", "-x", str(x), "-y", str(y)))
            return f"{hit[0]} at {x},{y}"
        hidden = any(words.partition(" in ")[0].casefold() == t[0].casefold() for t in things)
        # The home screen is the screen holding its Dock.
        if hidden and paged < 3 and things and any(t[0] == "Dock" and t[2] == "Group" for t in things):
            w, h = things[0][6], things[0][7]
            axe("swipe", "--start-x", str(int(w * 0.85)), "--start-y", str(int(h / 2)),
                "--end-x", str(int(w * 0.15)), "--end-y", str(int(h / 2)), "--duration", "0.3")
            paged += 1
            time.sleep(0.6)
            continue
        if time.time() - began > LOOKING:
            write(LAST, "")
            shown = [t[0] for t in things if t[0] and t[2] == "Button" and t[6] > 0][:20]
            raise RuntimeError(f"no element labelled {words}. Buttons shown: {' · '.join(shown)}")
        time.sleep(0.5)


def built() -> str:
    """The turning test's run file, built once per version of its code, under HOME/build."""
    files = sorted(os.path.join(d, f) for d, _, fs in os.walk(DRIVER) for f in fs if f != "off.txt")
    version = hashlib.sha256(b"".join(os.path.relpath(p, DRIVER).encode() + open(p, "rb").read()
                                      for p in files)).hexdigest()[:12]
    folder = os.path.join(HOME, "build", version)
    # The test run file names its products beside it, so it is read where it was built.
    products = os.path.join(folder, "dd", "Build", "Products")
    made = lambda: [f for f in os.listdir(products) if f.endswith(".xctestrun")] if os.path.isdir(products) else []
    os.makedirs(HOME, exist_ok=True)
    with open(os.path.join(HOME, "build.lock"), "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if not made():
            shutil.rmtree(folder, ignore_errors=True)
            source = os.path.join(folder, "source")
            shutil.copytree(DRIVER, source)
            subprocess.run(["taskpolicy", "-b", XCRUN, "xcodebuild", "build-for-testing", "-quiet", "-project",
                            os.path.join(source, "Driver.xcodeproj"), "-scheme", "Taps", "-destination",
                            "generic/platform=iOS Simulator", "-derivedDataPath", os.path.join(folder, "dd")],
                           capture_output=True, text=True)
        if not made():
            raise RuntimeError(f"The turning test built, but no test run file came out, under {products}.")
    return os.path.join(products, made()[0])


def turn(nn: str, way: str) -> None:
    """The phone turned, by one run of the turning test, lowered."""
    if way not in ("upright", "left", "right"):
        raise RuntimeError("turn takes upright, left or right.")
    testrun = built()

    def act():
        done = subprocess.run(["taskpolicy", "-b", XCRUN, "xcodebuild", "test-without-building", "-xctestrun", testrun,
                               "-destination", f"id={device()}", "-parallel-testing-enabled", "NO"],
                              capture_output=True, text=True, env={**os.environ, "TEST_RUNNER_PHONE_TURN": way})
        if done.returncode:
            raise RuntimeError("The turn failed: " + (done.stdout + done.stderr).strip()[-400:])
    used(nn, act)


def opened(nn: str, url: str) -> None:
    """The page, in Safari, returning once Safari stands in front on two reads a second apart."""
    # Two reads: a home press still closing could send Safari back once. Safari is launched
    # first: a link it already holds, opened while it sits behind, leaves it there.
    used(nn, lambda: (run("simctl", "launch", device(), "com.apple.mobilesafari"),
                      run("simctl", "openurl", device(), url)))
    front = 0
    for _ in range(int(LOOKING * 2)):
        things = screen()
        front = front + 1 if things and things[0][0] == "Safari" else 0
        if front == 2:
            return
        time.sleep(0.5)
    raise RuntimeError(f"Safari never came to the front for {url}.")


def shot(nn: str, journey: str) -> str:
    if not SHOT.fullmatch(journey):
        raise RuntimeError("A picture is named <area>/<section>/<journey>/<number>-<name>, like "
                           "phone/1100/home-icon/01-home.")
    path = os.path.join(registry.WORK, nn, "walk", journey + ".png")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    used(nn, lambda: run("simctl", "io", device(), "screenshot", path))
    return path


def files() -> list:
    """Each file Files holds On My iPhone, as (its path there, its bytes). Read from disk: no boot."""
    shared = os.path.join(DEVICES, device(), "data", "Containers", "Shared", "AppGroup")
    held = []
    for group in sorted(os.listdir(shared)) if os.path.isdir(shared) else []:
        storage = os.path.join(shared, group, "File Provider Storage")
        for folder, _, names in os.walk(storage):
            for n in sorted(names):
                if not n.startswith("."):
                    p = os.path.join(folder, n)
                    held.append((os.path.relpath(p, storage), os.path.getsize(p)))
    return sorted(held)


def stop(nn: str) -> str:
    """Session NN's phone, shut down, or its wait for the turn given up."""
    os.makedirs(HOME, exist_ok=True)
    held = holder()
    try:
        with open(queued(nn)) as f:
            pid = int(f.read())
    except (OSError, ValueError):
        pid = 0
    if held.get("nn") != nn and not alive(pid):
        return f"No phone of session {nn} runs, nor waits."
    write(stopping(nn), "")
    if held.get("nn") != nn:
        os.kill(pid, signal.SIGTERM)
        os.remove(stopping(nn))
        return f"Session {nn}'s wait for the phone is given up."
    for _ in range(600):
        if not holder():
            return f"Session {nn}'s phone is shut down. The turn is free."
        time.sleep(0.1)
    raise RuntimeError("The phone was not shut down in 60 s. See " + os.path.join(HOME, "keeper.log"))


def status() -> str:
    held = holder()
    if not held:
        return "No phone runs. The turn is free."
    idle = time.time() - os.path.getmtime(LAST) if os.path.exists(LAST) else 0
    return (f"Session {held['nn']} holds the phone, since {held['since']}"
            + (f", unused for {idle:.0f} s of {IDLE:.0f}." if held.get("ready") else ", booting."))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0], epilog=USAGE,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="verb", required=True)
    for verb in ("open", "tap", "type", "scroll", "turn", "home", "tree", "shot", "stop", "keep"):
        p = sub.add_parser(verb)
        p.add_argument("nn")
        if verb not in ("home", "tree", "stop", "keep"):
            p.add_argument("words", nargs="+")
    sub.add_parser("files")
    sub.add_parser("status")
    args = ap.parse_args()
    nn = getattr(args, "nn", "")
    if nn and not re.fullmatch(r"\d{2}", nn):
        sys.exit("NN is a session's two digits, like 05.")
    words = " ".join(getattr(args, "words", []) or [])
    began = time.time()
    took = lambda: f"{time.time() - began:.1f} s"
    try:
        if args.verb == "keep":
            keep(nn)
        elif args.verb == "status":
            print(status())
        elif args.verb == "files":
            print("".join(f"{p} · {b:,} bytes\n" for p, b in files()) or "Files holds nothing On My iPhone.", end="")
        elif args.verb == "stop":
            print(stop(nn))
        elif args.verb == "open":
            opened(nn, words)
            print(f"opened {words} in Safari · {took()}")
        elif args.verb == "shot":
            print(f"saved {shot(nn, words)} · {took()}")
        elif args.verb == "tree":
            things = used(nn, screen)
            print("".join(f"{t[2] or '-'} · {t[0]}" + (f" · {t[1]}" if t[1] else "")
                          + f" · {t[4]:.0f},{t[5]:.0f} {t[6]:.0f}x{t[7]:.0f}\n" for t in things if t[0]), end="")
        elif args.verb == "tap":
            print(f"tapped {tap(nn, words)} · {took()}")
        elif args.verb in ("type", "scroll"):
            # On its proof each answered ok, and the phone's picture showed no change.
            sys.exit(f"phone: {args.verb} is not built yet. On its proof it reported success, "
                     "and the page did not change.")
        elif args.verb == "turn":
            turn(nn, words)
            print(f"turned {words} · {took()}")
        elif args.verb == "home":
            used(nn, lambda: axe("button", "home"))
            print(f"home · {took()}")
    except (RuntimeError, OSError, ValueError) as e:
        sys.exit(f"phone: {e}")


if __name__ == "__main__":
    main()
