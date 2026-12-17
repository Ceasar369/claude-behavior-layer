#!/usr/bin/env python3
"""shells.py — how Claude Code names a background shell, in a transcript and on this Mac."""
# A background shell is a command a session, or its helper, left running: started in the background,
# or moved there past its time limit. Its Bash call's result names its task, its end is a notice naming that task,
# and while it runs its output goes to tasks/<task>.output.

import re
import subprocess

# A Bash call's result naming its task: started in the background, or moved there past its time limit.
TASK_ID = re.compile(r"(?:Command running in background with ID: |moved to the background \(ID: )(\w+)")
# Its exit code reads both ways Claude Code writes it: "completed (exit code 0)", "failed with exit code 1".
NOTICE = re.compile(r"<task-id>(\w+)</task-id>.*?<status>(\w+)</status>(?:.*?exit code (\d+))?")
# A TaskStop's answer, as its transcript line opens it, naming the task it stopped: a helper's own
# stop leaves no notice. Words quoting that answer open no result, and name none.
STOPPED = re.compile(r'"content":\s*"\{\\"message\\":\s*\\"Successfully stopped task: (\w+)')
# The file a running background shell writes to, by its task.
TASK_OUT = re.compile(r"/tasks/([\w-]+)\.output$")
LSOF = "/usr/sbin/lsof"
PS = "/bin/ps"


def running(claude: int) -> dict:
    """Each background shell running under one Claude process, by its task: {task: its pid}."""
    listed = subprocess.run([PS, "-axo", "pid=,ppid="], capture_output=True, text=True, timeout=5).stdout
    kids = [pid for pid, parent in (line.split() for line in listed.splitlines()) if parent == str(claude)]
    if not kids:
        return {}
    said = subprocess.run([LSOF, "-a", "-p", ",".join(kids), "-d", "1", "-Fpn"],
                          capture_output=True, text=True, timeout=5).stdout
    out, pid = {}, 0
    for line in said.splitlines():
        if line[:1] == "p":
            pid = int(line[1:])
        elif line[:1] == "n" and (task := TASK_OUT.search(line[1:])):
            out[task.group(1)] = pid
    return out
