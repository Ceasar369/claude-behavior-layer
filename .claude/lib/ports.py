#!/usr/bin/env python3
"""ports.py — the port scheme running-locally.md rules, for whatever starts, checks or stops a server."""

import ctypes
import json
import os
import re
import signal
import socket
import struct
import subprocess
import time

import hear
import project
import reader

# What runs a dev server, and so may sit above the one listening.
LAUNCHERS = {"node", "pnpm", "npm", "npx", "yarn", "tsx", "bun", "deno", "vite"}
# The shift in force, and the one a flip moves to. 20000 keeps every port
# under 30000, clear of ollama's 11434 and of the four-digit ports.
SHIFT = project.SHIFT
SHIFTED = 20000
# The port inside a local address: http://localhost:1400/x holds 1400.
ADDRESS = re.compile(r"://(?:localhost|127\.0\.0\.1):(\d{4,5})(?!\d)")


def plain(port) -> int:
    """A port as the scheme reads it, the shift taken off; 0 when it then holds no four digits."""
    # Shifted, a four-digit port belongs to the other project the shift stands clear of.
    p = int(port) - SHIFT
    return p if 1000 <= p <= 9999 else 0


def of(address: str) -> int:
    """The port a local address names, or 0 when it names none."""
    m = ADDRESS.search(address or "")
    return int(m.group(1)) if m else 0


def flip() -> int:
    """Move every port by SHIFTED, or back to none; returns the shift now in force."""
    # Only processes started after it read it: a running server keeps the port it bound.
    if project.FIXED is not None:
        return SHIFT
    import registry  # registry imports this module, so it comes in here
    to = 0 if SHIFT else SHIFTED
    path = os.path.join(project.ROOT, project.SHIFT_FILE)
    registry.write_whole(path, json.dumps({"shift": to}) + "\n")
    return to


def everything() -> dict:
    """Every process now, by pid: its parent, its UTC start as started() says it, its terminal and its command."""
    r = subprocess.run(["/bin/ps", "-axww", "-o", "pid=,ppid=,lstart=,tty=,command="],
                       capture_output=True, text=True, env={**os.environ, "TZ": "UTC", "LC_ALL": "C"})
    out = {}
    for line in r.stdout.splitlines():
        a = line.split(None, 8)
        if len(a) >= 8 and a[0].isdigit() and a[1].isdigit():
            out[int(a[0])] = (int(a[1]), " ".join(a[2:7]), a[7], a[8] if len(a) > 8 else "")
    return out


# Every process, read in the background once 1100 starts it, so no draw
# starts ps: lib/reader.py. A draw takes its last answer, three seconds old
# at most. Whatever acts on a session still asks ps itself.
PROCESSES = reader.Reader(everything)


# proc_pidinfo's PROC_PIDTBSDINFO answer, and the state it gives a zombie: macOS's sys/proc_info.h.
BSD_INFO, BSD_SHAPE, ZOMBIE = 3, struct.Struct("<12I16s32s5IiQQ"), 5


def unlisted(pid: int) -> tuple:
    """One process's state and start, as started() says it, or () for another user's or an exited one."""
    # Asked first, everywhere: ps reads the whole Mac for one pid, a thousand times the work.
    held = ctypes.create_string_buffer(BSD_SHAPE.size)
    if ctypes.CDLL("/usr/lib/libproc.dylib").proc_pidinfo(pid, BSD_INFO, ctypes.c_uint64(0), held, BSD_SHAPE.size) != BSD_SHAPE.size:
        return ()
    info = BSD_SHAPE.unpack(held.raw)
    return info[1], " ".join(time.asctime(time.gmtime(info[-2])).split())


def there(pid: int) -> bool:
    """Whether a pid is held, by a live process or one that exited unread."""
    try:
        os.kill(pid, 0)
    except OSError as e:
        return isinstance(e, PermissionError)  # another user's process refuses the signal, yet runs
    return True


def started(pids, fresh: bool = False) -> dict:
    """When each running pid started, in UTC, spacing aside; `fresh` asks macOS itself."""
    # A pid is handed on once its process ends: the start time tells a pid from its reuse.
    wanted = {int(p) for p in pids if str(p).isdigit() and int(p) > 0}
    if not fresh and PROCESSES.running():  # inside 1100, a draw starts no program
        seen = PROCESSES.last()
        return {p: seen[p][1] for p in wanted if p in seen}
    out = {p: asked[1] for p in wanted if (asked := unlisted(p))}
    left = [str(p) for p in wanted - set(out) if there(p)]
    if not left:
        return out
    try:
        r = subprocess.run(["/bin/ps", "-o", "pid=,lstart=", "-p", ",".join(left)], capture_output=True, text=True,
                           env={**os.environ, "TZ": "UTC", "LC_ALL": "C"})
    except PermissionError:  # an outside AI's lock refuses ps
        return out
    return out | {int(said[0]): " ".join(said[1:]) for line in r.stdout.splitlines() if (said := line.split())}


def alive(pid: int) -> bool:
    """Whether a pid names a live process."""
    try:
        pid = int(pid)
    except (TypeError, ValueError):
        return False
    # To kill(2), pid 0 is the caller's own group: it would signal the caller's shell.
    if pid <= 0 or not there(pid):
        return False
    # A zombie has exited: a watch taking it for live would miss its one exit event.
    if state := unlisted(pid)[:1]:
        return state != (ZOMBIE,)
    try:
        state = subprocess.run(["/bin/ps", "-o", "stat=", "-p", str(pid)],
                               capture_output=True, text=True).stdout.strip()
    except PermissionError:
        return True
    return bool(state) and not state.startswith("Z")


def answering(port: int, timeout: float = 0.25) -> bool:
    """Whether anything is listening on a port."""
    # "localhost", never 127.0.0.1: a Vite frontend binds [::1] alone, and every family is tried.
    try:
        socket.create_connection(("localhost", port), timeout).close()
        return True
    except OSError:
        return False


# The project's one database: its port, and the pg_isready that asks it.
# A project naming none has neither.
POSTGRES = project.DATABASE.get("port")
PG_ISREADY = project.DATABASE.get("pg_isready", "")


def database() -> bool:
    """Whether the project's database accepts connections, not merely listens."""
    # A Postgres still starting listens, yet refuses every query: pg_isready asks the database itself.
    if not POSTGRES:
        return False
    if not PG_ISREADY:
        return answering(POSTGRES)
    try:
        return subprocess.run([PG_ISREADY, "-q", "-h", "localhost", "-p", str(POSTGRES)],
                              timeout=5).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def in_scheme(port: int) -> bool:
    """Whether a port, read as <layer><role><session>, could have been derived by this project."""
    s = str(plain(port))
    if len(s) != 4:
        return False
    layer, role = int(s[0]), int(s[1])
    if layer == 1:  # the behaviour layer: band 00, and each seat's copy of a band-00 server
        # Role 0 is never assigned: it keeps blocked low ports and the shared stack out.
        return role >= 1
    return layer in project.FOLDERS and role in project.SITES.get(layer, project.ROLES)


def own(port: int, number: str | None) -> bool:
    """Whether a port is session NUMBER's own: in the scheme, its last two digits the number."""
    # Band 00 is never a seat's; a port outside the scheme is the shared stack, nobody's.
    s = str(plain(port))
    if not number or number == "00" or len(s) != 4 or s[2:] != number:
        return False
    return s[1] != "0" if s[0] == "1" else in_scheme(port)  # a layer-1 port ending in NN is NN's band-00 copy


# The session whose shell started a program, which macOS keeps in the program's environment, its agents' alike.
SEAT = re.compile(r"(?:^|\s)CLAUDE_CODE_SESSION_ID=(\S+)")


def band() -> int:
    """Band 00's pid, or 0."""
    import serve  # serve imports this module
    try:
        with open(serve.pidfile("band-00")) as f:
            return int(f.read().strip() or 0)
    except (OSError, ValueError):
        return 0


def mine(number: str | None, table: dict, at: dict) -> set:
    """Each port AT lists that is session NUMBER's: in its band, or held by a program it started."""
    if not number:
        return set()
    import registry  # both import this module
    import transcripts
    # A seat handed over keeps what its earlier sessions started.
    ids = {(registry.loaded(os.path.join(registry.folder(number), registry.RECORD)) or {}).get("session_id")}
    ids |= {os.path.basename(p).removesuffix(".jsonl") for p in transcripts.copied_from(number)}
    # A session starting 1100 or band 00 leaves its id on them, and on all they start: never its own.
    stack = {band()} | {pid for port, pid in at.items() if in_scheme(port) and plain(port) % 100 == 0}

    def started(pid: int) -> bool:
        m = SEAT.search(table[pid][2]) if pid in table else None
        if not m or m[1] not in ids:
            return False
        while pid in table and pid not in stack:
            pid = table[pid][0]
        return not pid or pid not in stack
    return {port for port, pid in at.items() if own(port, number) or port != POSTGRES and started(pid)}


def listeners() -> dict:
    """Every listening TCP port on this machine, mapped to its pid."""
    # One lsof call: scanning thousands of ports by hand would take minutes and prove less.
    r = subprocess.run(
        ["/usr/sbin/lsof", "-nP", "-iTCP", "-sTCP:LISTEN", "-F", "pn"],
        capture_output=True, text=True)
    found, pid = {}, 0
    for line in r.stdout.splitlines():
        if line.startswith("p"):
            pid = int(line[1:] or 0)
        elif line.startswith("n") and ":" in line:
            tail = line.rsplit(":", 1)[-1]
            if tail.isdigit():
                found.setdefault(int(tail), pid)
    return found


def held(band: str | None = None) -> dict:
    """In-scheme ports listening now, mapped to their pids; BAND narrows them to one seat's own."""
    out = {p: pid for p, pid in listeners().items() if in_scheme(p)}
    if band is not None:
        out = {p: pid for p, pid in out.items() if str(plain(p))[2:] == band}
    return out


def end(pid: int) -> None:
    """Send SIGTERM to one live pid. A pid already gone is left alone."""
    if alive(pid):
        try:
            os.kill(int(pid), signal.SIGTERM)
        except OSError:
            pass


def gone(pids, seconds: float) -> bool:
    """Whether every pid exited within `seconds`, each exit heard."""
    return hear.until(lambda: not any(alive(p) for p in pids), pids=pids, seconds=seconds)


def stop(ports: dict) -> list:
    """Send SIGTERM to each live pid. Returns the ports stopped, sorted."""
    done = []
    for port in sorted(ports):
        if alive(ports[port]):
            os.kill(ports[port], signal.SIGTERM)
            done.append(str(port))
    return done


def table(environment: bool = False) -> dict:
    """Every process now, by pid: its parent and its command, its environment after it with `environment`."""
    r = subprocess.run(["/bin/ps", *(["-E"] if environment else []), "-axww",
                        "-o", "pid=,ppid=,command="], capture_output=True, text=True)
    out = {}
    for line in r.stdout.splitlines():
        a = line.split(None, 2)
        if len(a) == 3 and a[0].isdigit() and a[1].isdigit():
            out[int(a[0])] = (int(a[1]), a[2])
    return out


def processes() -> dict:
    """Every process: its parent, its command, and its environment."""
    # The command alone is read too, and cut off: one that only mentions PORT=4105 was not started for it.
    plain, full = table(), table(environment=True)
    return {pid: (pp, cmd, full.get(pid, (0, cmd))[1][len(cmd):])
            for pid, (pp, cmd) in plain.items()}


def name(command: str) -> str:
    return os.path.basename(command.split(" ", 1)[0])


def carried(table: dict) -> set:
    """Every port some process carries as PORT in its environment."""
    return {int(m.group(1)) for _, _, env in table.values()
            if (m := re.search(r"(?:^|\s)PORT=(\d{4,5})(?:\s|$)", env))}


def serving(port: int, table: dict) -> set:
    """Every pid serving one port: its listener, the launchers above it, and each carrying it as PORT."""
    # A watcher waiting with no server still carries PORT.
    found = {pid for pid, (_, _, env) in table.items()
             if re.search(rf"(^|\s)PORT={port}(\s|$)", env)}
    up = listeners().get(port, 0)
    while up > 1 and up in table:
        found.add(up)
        up = table[up][0]
        if up not in table or name(table[up][1]) not in LAUNCHERS:
            break
    return found


def spared(table: dict) -> set:
    """Every Claude Code running, and the caller with every process above it."""
    keep = {pid for pid, (_, cmd, _) in table.items() if name(cmd) == "claude"}
    up = os.getpid()
    while up > 1:
        keep.add(up)
        up = table[up][0] if up in table else 1
    return keep


def halt(pids) -> list:
    """SIGTERM each pid, SIGKILL whatever runs five seconds on; returns those still alive."""
    pids = sorted(pids)
    for pid in pids:
        end(pid)
    if not gone(pids, 5):
        for pid in pids:
            if alive(pid):
                try:
                    os.kill(pid, signal.SIGKILL)
                except OSError:
                    pass
        gone(pids, 2)
    return [p for p in pids if alive(p)]


def sweep(number: str) -> list:
    """Stop everything serving or waiting on session NUMBER's ports, as mine() reads them; returns them, sorted."""
    table = processes()
    keep = spared(table)
    found = {}
    for port in mine(number, table, listeners()) | {p for p in carried(table) if own(p, number)}:
        if pids := serving(port, table) - keep:
            found[port] = pids
    halt(set().union(*found.values()))
    return [str(p) for p in sorted(found)]
