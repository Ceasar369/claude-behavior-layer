#!/usr/bin/env python3
"""pressed_by.py — whether a press on a page of mine comes from inside an outside AI's lock."""
# The lock is tools/outside-ai.py's. It shuts each file to an outside AI, but 1100 writes for whoever presses,
# so lib/serve.py asks here first.
# macOS says what any process may write. Inside the lock, one may write the prototypes, never git's folder:
# no browser's own lock reads so. A press comes from inside when one of those processes holds its connection.
# My phone's address comes through Tailscale, which holds the connection itself and names the machine asking.
# This Mac asking there, while an outside AI runs, is refused whoever asked: it cannot be told apart.
# A press whose asker left before the answer is told by nobody, so it passes.

import ctypes
import os
import socket
import subprocess
import traceback

import registry

WHY = ("Refused: an outside AI presses nothing on my pages. Nothing was done. "
       "Say it to me in chat, and I press it.")
MINE = ("Refused: an outside AI runs, and this press came from this Mac by my phone's address. Nothing was done. "
        "On this Mac, open the page at localhost.")
# The one thing the lock lets an AI write, then the one it never does.
MAY, NEVER = (os.path.join(registry.ROOT, *p) for p in (("code", "prototypes", "package.json"), (".git", "config")))
# sandbox_check's filter for a path, and its flag keeping each question out of the system's log.
PATH, QUIET = 1, 0x40000000


def locked() -> list:
    """Every process inside an outside AI's lock now, a program it left behind too."""
    check = ctypes.CDLL("/usr/lib/system/libsystem_sandbox.dylib").sandbox_check
    check.argtypes, check.restype = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int], ctypes.c_int
    refused = lambda pid, path: check(pid, b"file-write-data", PATH | QUIET, ctypes.c_char_p(path.encode()))
    held = (ctypes.c_int * 16384)()
    n = ctypes.CDLL("/usr/lib/libproc.dylib").proc_listallpids(held, ctypes.sizeof(held))
    return [pid for pid in held[:n] if pid > 0 and refused(pid, NEVER) == 1 and refused(pid, MAY) == 0]


def this_mac(address: str) -> bool:
    """Whether an address is one of this Mac's own."""
    try:
        with socket.socket(socket.AF_INET6 if ":" in address else socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.bind((address, 0))
        return True
    except OSError:
        return False


def refusal(port: int, forwarded: str) -> str:
    """Why a press from local port PORT is refused, or ""; FORWARDED is who Tailscale says asked."""
    # A fault here is logged and lets the press through: it never stands between me and my pages.
    try:
        return judged(port, forwarded)
    except Exception:
        traceback.print_exc()
        return ""


def judged(port: int, forwarded: str) -> str:
    pids = locked()
    if not pids:
        return ""
    if forwarded:
        return MINE if this_mac(forwarded.split(",")[-1].strip()) else ""
    r = subprocess.run(["/usr/sbin/lsof", "-nP", "-a", "-p", ",".join(map(str, pids)), f"-iTCP:{port}", "-Fp"],
                       capture_output=True, text=True)
    return WHY if r.stdout.strip() else ""
