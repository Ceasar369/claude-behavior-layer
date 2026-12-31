#!/usr/bin/env python3
"""Reason: a ruled flow. Check morning-count.py: one made-up day gives its six numbers."""

import datetime
import json
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import page  # noqa: E402

counter = page.tool("morning-count")
YESTERDAY = datetime.date.today() - datetime.timedelta(days=1)


class Counted(unittest.TestCase):
    """One made-up day: two sessions, their test line, and three saves."""

    def test_a_day_gives_its_six_numbers(self):
        root = os.path.realpath(tempfile.mkdtemp(prefix="morning-count-"))
        project, account = os.path.join(root, "Job"), os.path.join(root, "account")
        talks = os.path.join(account, "projects", project.replace("/", "-"))
        os.makedirs(talks)
        os.makedirs(os.path.join(project, "code", "web"))
        at = lambda clock: datetime.datetime.fromisoformat(f"{YESTERDAY}T{clock}").astimezone().isoformat()

        def talk(name, title, rows):
            with open(os.path.join(talks, f"{name}.jsonl"), "w") as f:
                f.write(json.dumps({"type": "custom-title", "customTitle": title}) + "\n")
                for i, (clock, kind, content) in enumerate(rows):
                    f.write(json.dumps({"type": kind, "uuid": f"{name}{i}", "timestamp": at(clock),
                                        "message": {"content": content}}) + "\n")
        wrote = lambda path: [{"type": "tool_use", "id": path, "name": "Write", "input": {
            "file_path": f"/x/{os.path.basename(counter.registry.ROOT)}/code/web/{path}", "content": 'test("saves once", () => {});\n'}}]
        # 11 saw its test red, then green, its checks green. 12 never ran its own.
        talk("a", "11-saves", [("10:00:00", "user", "Build it"), ("10:01:00", "assistant", wrote("a.test.ts")),
                              ("10:20:00", "assistant", "**Your move.** Wait.")])
        talk("b", "12-reads", [("11:00:00", "user", "Build it"), ("11:01:00", "assistant", wrote("b.test.ts")),
                               ("11:20:00", "assistant", "**Your move.** Action: send this message to session 11.")])
        # A test pane's work counts nowhere.
        talk("c", "13-writer-test", [("12:00:00", "user", "Build it"), ("12:01:00", "assistant", wrote("c.test.ts"))])
        seat = "session 11, in code/web"
        log = os.path.join(root, "log")
        with open(log, "w") as f:
            f.writelines(f"{YESTERDAY} {row}\n" for row in (
                f"10:02:00 · kept · {seat} · exit 1 · node --test a.test.ts",
                f"10:03:00 · waits for the run ahead of it · {seat} · memory free 60%",
                f"10:33:00 · starts · {seat} · memory free 60%",
                f"10:04:00 · kept · {seat} · exit 0 · node --test a.test.ts",
                f"10:05:00 · check · {seat} · typecheck · exit 0 · 1s", f"10:06:00 · check · {seat} · lint · exit 0 · 1s"))
        git = lambda clock, *words: subprocess.run(
            ["git", "-C", project, "-c", "user.name=t", "-c", "user.email=t@t", *words], check=True, capture_output=True,
            env={**os.environ, "GIT_COMMITTER_DATE": at(clock), "GIT_AUTHOR_DATE": at(clock)})
        git("09:00:00", "init")
        for clock, name, said in (("09:00:00", "one.ts", "export const one = 1;\n"),
                                  ("10:00:00", "two.ts", 'import { three } from "./three.ts";\n'),
                                  ("11:00:00", "three.ts", "export const three = 3;\n")):
            with open(os.path.join(project, "code", "web", name), "w") as f:
                f.write(said)
            git(clock, "add", ".")
            git(clock, "commit", "-m", name)
        with mock.patch.object(counter.registry, "ROOT", project), mock.patch.object(counter.registry, "LIVE", (account,)), \
                mock.patch.object(counter.transcripts, "SLUG", project.replace("/", "-")), \
                mock.patch.object(counter.heavy, "LOG", log):
            got = counter.count(YESTERDAY.isoformat())
        self.assertEqual(got, {counter.GAPS: (1, 3), counter.UNSEEN: (1, 2), counter.OWED: (1, 2),
                               counter.UNPROVEN: (1, 2), counter.WAITED: (0.5, None), counter.CARRIED: (1, None)})


if __name__ == "__main__":
    unittest.main()
