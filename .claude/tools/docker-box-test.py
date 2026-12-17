#!/usr/bin/env python3
"""Check docker-box.py's down removes only its own boxes, and never quits Docker under another container."""

import os
import subprocess
import sys
import tempfile
import textwrap
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(HERE, "docker-box.py")

# The made-up docker: it writes each call into `calls`, and stops answering
# once quit. `others` names a running container not ours, `stopped` a stopped
# one. Its `ps` honours the label filter, and its `rm` removes only the names
# it is given. Its `desktop start` and `desktop stop` open and quit it.
FAKE = """#!/usr/bin/env python3
import os, sys
d = os.path.dirname(os.path.abspath(__file__))
open(os.path.join(d, "calls"), "a").write(" ".join(sys.argv[1:]) + "\\n")
def lines(n):
    p = os.path.join(d, n)
    return open(p).read().split() if os.path.exists(p) else []
a = sys.argv[1:]
if a[:1] == ["desktop"]:
    open(os.path.join(d, "opened"), "a").write(("quit" if a[1] == "stop" else "open") + "\\n")
    sys.exit(0)
if lines("opened")[-1:] == ["quit"]:
    sys.stderr.write("Cannot connect to the Docker daemon. Is the docker daemon running?\\n"); sys.exit(1)
if a[0] == "version": print("29.4.0")
elif a[0] == "ps":
    if "--filter" in a:
        shown = lines("boxes") if a[a.index("--filter") + 1] == "label=docker-box=1" else []
    else:
        shown = lines("boxes") + lines("others") + (lines("stopped") if "-aq" in a else [])
    print("\\n".join(shown))
elif a[0] == "run": open(os.path.join(d, "boxes"), "a").write(a[a.index("--name") + 1] + "\\n"); print("id")
elif a[0] == "rm":
    for n in ("boxes", "others", "stopped"):
        left = [x for x in lines(n) if x not in a[1:]]
        open(os.path.join(d, n), "w").write("".join(x + "\\n" for x in left))
"""
# The made-up opener: `opener` opens Docker, `opener quit` quits it.
OPENER = """#!/usr/bin/env python3
import os, sys
d = os.path.dirname(os.path.abspath(__file__))
word = sys.argv[1] if len(sys.argv) > 1 else "open"
open(os.path.join(d, "opened"), "a").write(word + "\\n")
"""
# The made-up app: one line per process of Docker's app still running, as
# `lingering` lists them.
APP = """#!/usr/bin/env python3
import os
p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "lingering")
print(open(p).read().strip() if os.path.exists(p) else "")
"""


class DockerBox(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(prefix="docker-box-")
        for name, text in (("docker", FAKE), ("opener", OPENER), ("app", APP)):
            p = os.path.join(self.d, name)
            with open(p, "w") as f:
                f.write(textwrap.dedent(text))
            os.chmod(p, 0o755)

    def call(self, *argv) -> subprocess.CompletedProcess:
        e = {**os.environ, "DOCKER_BOX_DOCKER": os.path.join(self.d, "docker"),
             "DOCKER_BOX_OPEN": os.path.join(self.d, "opener"),
             "DOCKER_BOX_APP": os.path.join(self.d, "app")}
        return subprocess.run([sys.executable, TOOL, *argv, "--step", "0.05"],
                              capture_output=True, text=True, env=e, timeout=60)

    def read(self, name: str) -> list:
        p = os.path.join(self.d, name)
        return open(p).read().splitlines() if os.path.exists(p) else []

    # Guards: removing a container that is not one of its own boxes; quitting Docker under
    # another session's running container.
    def test_down_removes_only_its_boxes_and_quits_docker_only_when_alone(self):
        self.call("box", "trial")
        with open(os.path.join(self.d, "stopped"), "w") as f:
            f.write("theirs\n")
        r = self.call("down")
        self.assertEqual(r.stdout.strip(), "1 box removed. Docker quit.")
        self.assertEqual((self.read("boxes"), self.read("stopped")), ([], ["theirs"]))
        self.assertEqual(self.read("opened"), ["quit"])

        self.setUp()
        self.call("box", "trial")
        with open(os.path.join(self.d, "others"), "w") as f:
            f.write("theirs\n")
        r = self.call("down")
        self.assertEqual(r.stdout.strip(), "1 box removed. Docker stays: another container runs.")
        self.assertEqual(self.read("opened"), [])

    # Guards: "Docker quit." said while Docker's window and a helper still ran, so
    # Docker's next start refused on them; a quit through the app leaving its window
    # and helpers running; an engine gone quiet while Docker's window still runs,
    # read as stopped.
    def test_docker_quit_is_said_only_once_its_whole_app_closed(self):
        self.call("box", "trial")
        with open(os.path.join(self.d, "lingering"), "w") as f:
            f.write("47412\n47416\n")
        r = self.call("down", "--wait", "1")
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertNotIn("Docker quit.", r.stdout + r.stderr)
        self.assertEqual(
            r.stderr.strip(),
            "1 box removed. Docker's quit was asked, and its engine stopped, "
            "but 2 of its app's processes still run after 1 s. "
            "Docker opens again only once they close: quit Docker Desktop.",
        )
        self.assertEqual(self.read("opened"), ["quit"])

        self.setUp()
        with open(os.path.join(self.d, "opened"), "w") as f:
            f.write("quit\n")
        with open(os.path.join(self.d, "lingering"), "w") as f:
            f.write("47412\n")
        r = self.call("down")
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertNotIn("Docker is not running", r.stdout)

        self.setUp()
        e ={**os.environ, "DOCKER_BOX_DOCKER": os.path.join(self.d, "docker"),
             "DOCKER_BOX_RUNNING": "false", "DOCKER_BOX_APP": os.path.join(self.d, "app")}
        e.pop("DOCKER_BOX_OPEN", None)
        run = lambda *argv: subprocess.run(  # noqa: E731
            [sys.executable, TOOL, *argv, "--step", "0.05"],
            capture_output=True, text=True, env=e, timeout=60)
        self.assertEqual(run("down").stdout.strip(), "0 boxes removed. Docker quit.")
        self.assertRegex(run("up").stdout.strip(), r"^Docker answers, \d+ s after its start\.$")
        self.assertEqual(
            [line for line in self.read("calls") if line.startswith("desktop")],
            ["desktop stop --timeout 180", "desktop start --detach"],
        )


if __name__ == "__main__":
    unittest.main()
