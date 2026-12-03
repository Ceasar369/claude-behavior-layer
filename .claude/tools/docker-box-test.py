#!/usr/bin/env python3
"""Check docker-box.py's down removes only its own boxes, and never quits Docker under another container.

Each test runs the tool against a made-up docker and a made-up opener, two
small scripts in a folder of their own. Docker itself never runs.

  python3 .claude/tools/docker-box-test.py [-v]
"""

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
# it is given.
FAKE = """#!/usr/bin/env python3
import os, sys
d = os.path.dirname(os.path.abspath(__file__))
open(os.path.join(d, "calls"), "a").write(" ".join(sys.argv[1:]) + "\\n")
def lines(n):
    p = os.path.join(d, n)
    return open(p).read().split() if os.path.exists(p) else []
if lines("opened")[-1:] == ["quit"]:
    sys.stderr.write("Cannot connect to the Docker daemon. Is the docker daemon running?\\n"); sys.exit(1)
a = sys.argv[1:]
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


class DockerBox(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(prefix="docker-box-")
        for name, text in (("docker", FAKE), ("opener", OPENER)):
            p = os.path.join(self.d, name)
            with open(p, "w") as f:
                f.write(textwrap.dedent(text))
            os.chmod(p, 0o755)

    def call(self, *argv) -> subprocess.CompletedProcess:
        e = {**os.environ, "DOCKER_BOX_DOCKER": os.path.join(self.d, "docker"),
             "DOCKER_BOX_OPEN": os.path.join(self.d, "opener")}
        return subprocess.run([sys.executable, TOOL, *argv, "--step", "0.05"],
                              capture_output=True, text=True, env=e, timeout=60)

    def read(self, name: str) -> list:
        p = os.path.join(self.d, name)
        return open(p).read().splitlines() if os.path.exists(p) else []

    # Guards: removing a container that is not one of its own boxes.
    def test_down_removes_its_boxes_and_quits_docker(self):
        self.call("box", "trial")
        with open(os.path.join(self.d, "stopped"), "w") as f:
            f.write("theirs\n")
        r = self.call("down")
        self.assertEqual(r.stdout.strip(), "1 box removed. Docker quit.")
        self.assertEqual((self.read("boxes"), self.read("stopped")), ([], ["theirs"]))
        self.assertEqual(self.read("opened"), ["quit"])

    # Guards: quitting Docker under another session's running container.
    def test_down_leaves_docker_while_another_container_runs(self):
        self.call("box", "trial")
        with open(os.path.join(self.d, "others"), "w") as f:
            f.write("theirs\n")
        r = self.call("down")
        self.assertEqual(r.stdout.strip(), "1 box removed. Docker stays: another container runs.")
        self.assertEqual(self.read("opened"), [])


if __name__ == "__main__":
    unittest.main()
