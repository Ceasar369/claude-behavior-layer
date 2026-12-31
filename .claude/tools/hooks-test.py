#!/usr/bin/env python3
"""Reason: a ruled flow. Check each guarding hook here still refuses a real-shaped event, and a sent wave never folded is still named."""

import datetime
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

CLAUDE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(CLAUDE, "lib"))
import ports  # noqa: E402
import registry  # noqa: E402

BROKEN = {
    "empty": "",
    "invalid json": "{not json",
    "no fields": "{}",
    "null": "null",
    "list": "[]",
    "string": '"x"',
    "number": "42",
    "every field null": json.dumps({
        "tool_input": None, "prompt": None, "session_id": None, "transcript_path": None,
        "last_assistant_message": None, "tool_response": None, "tool_name": None,
        "hook_event_name": None, "trigger": None, "source": None, "agent_id": None}),
}

TREE = tempfile.mkdtemp(prefix="hooks-test-")
SESSION = "sid-77"


def setUpModule():
    """The hooks, their lib and pages, copied into a made-up project, so no hook reads or writes real state."""
    os.makedirs(os.path.join(TREE, ".claude"))
    for part in ("hooks", "lib", "pages"):
        shutil.copytree(os.path.join(CLAUDE, part), os.path.join(TREE, ".claude", part),
                        ignore=shutil.ignore_patterns("__pycache__", "node_modules"))
    shutil.copy(os.path.join(CLAUDE, "project.json"), os.path.join(TREE, ".claude", "project.json"))
    os.makedirs(os.path.join(TREE, "home"))
    folder = os.path.join(TREE, ".claude", "state", "sessions", "77")
    os.makedirs(os.path.join(folder, "waves"))
    with open(os.path.join(folder, "record.json"), "w") as f:
        json.dump({"number": "77", "session_id": SESSION}, f)
    with open(os.path.join(folder, "waves", "wave-1.md"), "w") as f:
        f.write("# Wave 1\nsent: yes\n\n## 1 · An item\nquestion: Which?\n")


def tearDownModule():
    shutil.rmtree(TREE, ignore_errors=True)


def run(hook: str, raw: str, me: str = "") -> subprocess.CompletedProcess:
    base = {k: v for k, v in os.environ.items() if not k.startswith("CLAUDE")}
    base.update(HOME=os.path.join(TREE, "home"), CLAUDE_PROJECT_DIR=TREE, CLAUDE_PID=me)
    return subprocess.run([sys.executable, os.path.join(TREE, ".claude", "hooks", hook)], input=raw,
                          capture_output=True, text=True, env=base, cwd=TREE, timeout=60)


def refuses(r: subprocess.CompletedProcess) -> bool:
    if not r.stdout.strip():
        return False
    out = json.loads(r.stdout)
    return out.get("decision") == "block" or \
        (out.get("hookSpecificOutput") or {}).get("permissionDecision") == "deny"


def transcript(name: str, turns: list, tokens: int = 0) -> str:
    path = os.path.join(TREE, name)
    with open(path, "w") as f:
        for role, text in turns:
            d = {"type": role, "message": {"content": text if role == "user" else [{"type": "text", "text": text}]}}
            if role == "assistant" and tokens:
                d["message"]["usage"] = {"input_tokens": tokens}
            f.write(json.dumps(d) + "\n")
    return path


class Guard(unittest.TestCase):
    def ask(self, command: str) -> subprocess.CompletedProcess:
        event = {"hook_event_name": "PreToolUse", "tool_name": "Bash", "session_id": "made-up-id",
                 "cwd": TREE, "tool_input": {"command": command}}
        return run("guard.py", json.dumps(event))

    # Guards: a session ending band 00's pnpm from a script the guard never read;
    # then my "Yes: end pid 15043" was refused again, and my own hands typed the kill.
    def test_a_script_kill_is_read_and_my_latest_words_lift_a_pid(self):
        me, band = (subprocess.Popen(["/bin/sleep", "60"]) for _ in range(2))
        servers = os.path.join(TREE, ".claude", "state", "servers", "band-00")
        os.makedirs(servers, exist_ok=True)
        with open(os.path.join(servers, "server.pid"), "w") as f:
            f.write(str(band.pid))
        scripts = tempfile.mkdtemp(prefix="guard-scripts-")
        typed = os.path.join(TREE, ".claude", "state", "typed", "77.jsonl")

        def cleanup():
            for p in (me, band):
                p.kill()
                p.wait()
            shutil.rmtree(servers, True)
            shutil.rmtree(scripts, True)
            if os.path.exists(typed):
                os.remove(typed)
        self.addCleanup(cleanup)

        def ask(command: str, said: list = ()) -> subprocess.CompletedProcess:
            path = os.path.join(scripts, "transcript.jsonl")
            now = datetime.datetime.now(datetime.timezone.utc)
            with open(path, "w") as f:
                for k, (role, text) in enumerate(said):
                    at = (now - datetime.timedelta(seconds=len(said) - k)).isoformat().replace("+00:00", "Z")
                    content = text if role == "user" else [{"type": "text", "text": text}]
                    f.write(json.dumps({"type": role, "timestamp": at, "message": {"role": role, "content": content}}) + "\n")
            event = {"hook_event_name": "PreToolUse", "tool_name": "Bash", "session_id": SESSION, "cwd": TREE,
                     "transcript_path": path, "tool_input": {"command": command}}
            env = {k: v for k, v in os.environ.items() if not k.startswith("CLAUDE")}
            env.update(HOME=os.path.join(TREE, "home"), CLAUDE_PROJECT_DIR=TREE, CLAUDE_PID=str(me.pid))
            return subprocess.run([sys.executable, os.path.join(TREE, ".claude", "hooks", "guard.py")],
                                  input=json.dumps(event), capture_output=True, text=True, env=env, cwd=TREE, timeout=60)

        # A made-up command: a script written and run in one call, its pid worked out.
        written = os.path.join(scripts, "bandre10.py")
        computed = (f"cat > {written} <<'EOF'\nimport os,signal\n"
                    f"p=int(open('{servers}/server.pid').read())\nos.kill(p,signal.SIGTERM)\nEOF\n"
                    f"python3 {written}")
        saved = os.path.join(scripts, "saved.py")
        with open(saved, "w") as f:
            f.write(f"import os\nos.kill({band.pid}, 15)\n")
        shell = os.path.join(scripts, "stop.sh")
        with open(shell, "w") as f:
            f.write(f"#!/bin/sh\nkill -TERM {band.pid}\n")
        held = f"Refused: pid {band.pid} belongs to"
        for command, says in ((computed, "works out"), (f"python3 {saved}", held),
                              (f"python3 -c 'import os; os.kill({band.pid}, 9)'", held),
                              (f"bash {shell}", held),
                              (f"node -e 'require(\"child_process\").execSync(\"kill {band.pid}\")'", held),
                              ("python3 - <<'EOF'\nimport subprocess\nsubprocess.run(['pkill', 'node'])\nEOF", "by name")):
            with self.subTest(command=command):
                r = ask(command)
                self.assertTrue(refuses(r), r.stdout + r.stderr[-300:])
                self.assertIn(says, r.stdout)
        # Its own child, a script it cannot read, and a look at a pid stop nothing of another's.
        own = os.path.join(scripts, "own.py")
        with open(own, "w") as f:
            f.write("import os, subprocess\np = subprocess.Popen(['sleep', '9'])\nos.kill(p.pid, 15)\np.kill()\n")
        for command in (f"python3 {own}", f"python3 {scripts}/gone.py",
                        f"python3 -c 'import os; os.kill({band.pid}, 0)'"):
            with self.subTest(command=command):
                r = ask(command)
                self.assertFalse(refuses(r), r.stdout + r.stderr[-300:])
        # My latest message naming the pid lifts it, typed or in a script. An older one, or a tool's line, lifts nothing.
        r = ask(f"kill {band.pid}")
        self.assertTrue(refuses(r), r.stdout + r.stderr[-300:])
        self.assertIn(f"my latest message naming pid {band.pid}", r.stdout)
        yes = f"Yes: end pid {band.pid}, the old docs server."
        for command in (f"kill {band.pid}", f"python3 {saved}"):
            with self.subTest(lifted=command):
                r = ask(command, [("user", yes)])
                self.assertFalse(refuses(r), r.stdout + r.stderr[-300:])
        r = ask(f"kill {band.pid}", [("user", yes), ("assistant", "Ending it."), ("user", "Go on.")])
        self.assertTrue(refuses(r), r.stdout + r.stderr[-300:])
        # My reply opening with the Ruling's own verb is my yes to it; another Ruling's, or a no, is my words alone.
        stop = f"Your move\nRuling: stop session 03 and processes {band.pid}, 21628."
        deploy = f"Your move\nRuling: I deploy b50e1eaa, then end pid {band.pid}."
        for ruled, reply, lifts in ((stop, "stop them", True), (stop.replace("stop s", "I stop s"), "Stop them.", True),
                                    (deploy, "stop them", False), (stop, "stop? not yet", False),
                                    (stop, "Don't stop them", False), (stop, "No, stop nothing", False),
                                    (stop, "Yes, but not now", False)):
            with self.subTest(ruled=ruled, reply=reply):
                r = ask(f"kill {band.pid}", [("assistant", ruled), ("user", reply)])
                self.assertEqual(refuses(r), not lifts, r.stdout + r.stderr[-300:])
        os.makedirs(os.path.dirname(typed), exist_ok=True)
        with open(typed, "w") as f:
            f.write(json.dumps({"at": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(time.time() - 60)),
                                "by": "03", "line": hashlib.sha256(" ".join(yes.split()).encode()).hexdigest()}) + "\n")
        r = ask(f"kill {band.pid}", [("user", yes)])
        self.assertTrue(refuses(r), r.stdout + r.stderr[-300:])
        self.assertIn("Session 03 typed the line naming it, not me", r.stdout)

    # Guards: a helper's leftover program on a port outside its session's band, which nobody could stop.
    def test_a_program_a_session_started_is_its_own_on_any_port(self):
        def serve(sid: str) -> tuple:
            # Its shell ends at once, so the program is nobody's child, as a helper leaves it.
            code = ("import socket, time; s = socket.create_server(('127.0.0.1', 0)); "
                    "print('port', s.getsockname()[1], flush=True); time.sleep(60)")
            shell = subprocess.Popen(["/bin/sh", "-c", f'"{sys.executable}" -c "{code}" & echo pid $!'], text=True,
                                     stdout=subprocess.PIPE, env={**os.environ, "CLAUDE_CODE_SESSION_ID": sid})
            said = dict(shell.stdout.readline().split() for _ in range(2))
            shell.wait()
            shell.stdout.close()
            return int(said["pid"]), int(said["port"])
        (mine, at), (theirs, other) = serve(SESSION), serve("another-session")
        self.addCleanup(lambda: ports.halt([p for p in (mine, theirs) if ports.alive(p)]))
        for pid, refused in ((mine, False), (theirs, True)):
            r = run("guard.py", json.dumps({"hook_event_name": "PreToolUse", "tool_name": "Bash", "session_id": SESSION,
                                            "cwd": TREE, "tool_input": {"command": f"kill {pid}"}}), str(os.getpid()))
            self.assertEqual(refuses(r), refused, r.stdout + r.stderr[-300:])
        with patch.object(registry, "WORK", os.path.join(TREE, ".claude", "state", "sessions")):
            table, every = ports.processes(), ports.listeners()
            self.assertEqual({at, other} & ports.mine("77", table, every), {at})
            # Band 00 wears the id of the session that started it, and so does all it starts: never that session's.
            with patch.object(ports, "band", lambda: mine):
                self.assertNotIn(at, ports.mine("77", table, every))
            self.assertIn(str(at), ports.sweep("77"))
        self.assertEqual([ports.alive(mine), ports.alive(theirs)], [False, True])

    # Guards: a helper's two test servers started through env -i, which nobody but me could stop.
    def test_a_program_started_with_a_wiped_environment_keeps_its_sessions_mark(self):
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder)
        script = os.path.join(folder, "run.sh")
        with open(script, "w") as f:
            f.write('env -i PATH="$PATH" HOME="$HOME" PORT=3903 node src/server.ts &\n')
        for command in ('env -i PATH="$PATH" PORT=3903 node src/server.ts &',
                        "cd /tmp && exec env --ignore-environment node x.js", "nohup env - node x.js &",
                        f"bash {script}"):
            with self.subTest(command=command):
                r = self.ask(command)
                self.assertTrue(refuses(r), r.stdout + r.stderr[-300:])
                self.assertIn("env -i CLAUDE_CODE_SESSION_ID=", r.stdout)
        for command in ('env -i CLAUDE_CODE_SESSION_ID="$CLAUDE_CODE_SESSION_ID" PORT=3903 node src/server.ts &',
                        "env PORT=3903 node src/server.ts", "printenv PATH", "grep -n 'env -i' run.sh"):
            with self.subTest(command=command):
                self.assertFalse(refuses(self.ask(command)))

    # Guards: a test file started outside its turn, running beside others and freezing the Mac;
    # checks run around the limit's door, which 1100's Tests tab never showed;
    # checks restarted whole, 84 GitHub minutes spent to prove a setting.
    def test_a_run_started_directly_joins_the_line(self):
        # A made-up project whose doors only say what they were asked to run.
        tree = os.path.realpath(tempfile.mkdtemp(prefix="line-test-"))
        self.addCleanup(shutil.rmtree, tree, True)
        opener = os.path.join(tree, ".claude", "tools", "page-opener")
        shutil.copytree(os.path.join(CLAUDE, "tools", "page-opener"), opener)
        says = 'import os, sys\nprint("{}", *(os.path.basename(a) for a in sys.argv[1:]))\n'
        loose = '#!/usr/bin/env node\nconsole.log("loose");\n'
        for rel, text in {
                "code/checks/test-limit.ts": 'console.log("door", ...process.argv.slice(2).map((a) => a.split("/").pop()));\n',
                "code/checks/static-check.ts": loose, "code/pkg/run.js": loose, "bin/tsc": loose, "bin/biome": loose,
                ".claude/tools/tool-tests.py": says.format("turn"), ".claude/tools/capped.py": says.format("capped"),
                ".claude/tools/a-test.py": '#!/usr/bin/env python3\nprint("loose")\n',
                ".claude/state/walk.py": "from playwright.sync_api import sync_playwright\n"}.items():
            os.makedirs(os.path.dirname(os.path.join(tree, rel)), exist_ok=True)
            with open(os.path.join(tree, rel), "w") as f:
                f.write(text)
            os.chmod(os.path.join(tree, rel), 0o755)
        env = {k: v for k, v in os.environ.items() if not k.startswith(("TEST_LIMIT", "LINE_"))}
        env["PATH"] = f"{opener}:{env['PATH']}"
        for command, ran in {
                "python3 .claude/tools/a-test.py -v": "turn run a-test.py",
                "cd .claude/tools && taskpolicy -c utility python3 -u a-test.py Browser": "turn run a-test.py",
                ".claude/tools/a-test.py": "turn run a-test.py",
                "node --test a.test.ts": "door kept node --test a.test.ts",
                "cd code/pkg && node --env-file-if-exists=.env --test a.test.ts": "door kept node --env-file-if-exists=.env --test a.test.ts",
                "bin/tsc --noEmit": "door check typecheck node tsc --noEmit",
                "cd code && ../bin/biome check src": "door check lint node biome check src",
                "node code/checks/static-check.ts": "door check static node static-check.ts",
                "python3 .claude/state/walk.py phone": "capped python3 walk.py phone",
                "node - <<'E'\nconst { chromium } = require('playwright');\nE": "capped node -",
                # What is light, writes, or holds its turn already starts as typed.
                "bin/tsc -p x.json": "loose", "bin/biome check --write .": "loose", "node code/pkg/run.js --test": "loose",
                "TEST_LIMIT_HELD=/x bin/tsc --noEmit": "loose",
                "echo 'console.log(\"piped\")' | node": "piped",
                "echo fed | python3 -c 'import sys; print(sys.stdin.read().strip())'": "fed",
                "python3 - a <<'E'\nimport sys\nprint(sys.argv[1], 'chromium')\nE": "a chromium",
                "cd /tmp && node --test no-such.test.ts | grep -c door": "0"}.items():
            with self.subTest(command=command):
                r = subprocess.run(["/bin/bash", "-c", command], cwd=tree, env=env, capture_output=True, text=True,
                                   timeout=60, stdin=subprocess.DEVNULL)
                self.assertEqual(r.stdout.strip(), ran, r.stderr[-500:])
                self.assertFalse(refuses(self.ask(command)), command)
        # One naming its interpreter by path or version never reaches the line.
        for command in ("/opt/homebrew/bin/python3 .claude/tools/a-test.py", "python3.15 .claude/tools/a-test.py",
                        "/usr/local/bin/node --test a.test.ts"):
            with self.subTest(command=command):
                r = self.ask(command)
                self.assertTrue(refuses(r), r.stdout + r.stderr[-300:])
                self.assertIn("takes its turn by itself", r.stdout)
        for command in ("gh run rerun 47692033671",
                        "git remote -v && gh run rerun 1 --failed && sleep 25",
                        "gh -R a/b run rerun 1 --job 2",
                        "gh workflow run audit.yml",
                        "gh api -X POST repos/a/b/actions/runs/1/rerun",
                        "gh api --method POST repos/a/b/actions/runs/1/rerun-failed-jobs"):
            with self.subTest(command=command):
                r = self.ask(command)
                self.assertTrue(refuses(r), r.stdout + r.stderr[-300:])
                self.assertIn("Only I restart one", r.stdout)
        for command in ("gh run cancel 1", "gh run view 1", "gh run watch 1", "gh workflow list",
                        "gh run rerun --help", "gh api repos/a/b/actions/runs/1/jobs", "echo gh run rerun 1",
                        "grep -rn 'gh run rerun' .claude"):
            with self.subTest(command=command):
                r = self.ask(command)
                self.assertFalse(refuses(r), r.stdout)

    # Guards: a team lead running a backend's whole tests between stages, 11 minutes
    # each, beside five builders, until the Mac's ten cores filled and tests timed out.
    def test_a_whole_test_run_is_a_wide_checks_alone(self):
        folder = os.path.join(TREE, ".claude", "state", "sessions", "78")
        os.makedirs(folder, exist_ok=True)
        self.addCleanup(shutil.rmtree, folder, True)
        with open(os.path.join(folder, "record.json"), "w") as f:
            json.dump({"number": "78", "title": "78-ea-wide-check", "session_id": "wide-id"}, f)
        os.makedirs(os.path.join(TREE, "code", "pkg", "src", "routes"), exist_ok=True)
        whole = ("cd code/pkg && pnpm test > /tmp/lead-full.out 2>&1; pnpm test:search",
                 "cd code/pkg && pnpm run test",
                 "pnpm --filter pkg run test",
                 "pnpm -r test",
                 "cd code/pkg && pnpm test -- 'src/routes/!(pass)/**/*.test.ts'",
                 "cd code/pkg && node ../../checks/test-limit.ts node src/run/test.ts 'src/**/*.test.ts'",
                 "cd code/pkg && node src/run/test.ts src/routes",
                 "pnpm -s proof --measure",
                 "pnpm -s whole-test-run --one-lane",
                 "node code/checks/whole-test-run.ts --part pkg")
        for command in whole:
            with self.subTest(command=command):
                r = self.ask(command)
                self.assertTrue(refuses(r), r.stdout + r.stderr[-300:])
                self.assertIn("wide check", r.stdout)
        # A wide check's session runs one, and anyone runs named files, a wait on a run, or a proof a push starts.
        for command in whole[:2]:
            with self.subTest(wide=command):
                event = {"hook_event_name": "PreToolUse", "tool_name": "Bash", "session_id": "wide-id",
                         "cwd": TREE, "tool_input": {"command": command}}
                r = run("guard.py", json.dumps(event))
                self.assertFalse(refuses(r), r.stdout)
        for command in ("cd code/pkg && pnpm test src/a.test.ts src/b.test.ts",
                        "cd code/pkg && pnpm test:search src/routes/results.test.ts",
                        "cd code/pkg && node ../../checks/test-limit.ts node src/run/test.ts src/a.test.ts",
                        "node ../../checks/test-limit.ts kept node --test --test-force-exit x.test.ts",
                        "node code/checks/whole-test-run.ts --wait /tmp/run-1",
                        "pnpm -s proof --after-push",
                        "echo pnpm test",
                        "grep -n '\"test\"' code/pkg/package.json",
                        "cd /tmp/made-up && pnpm test"):
            with self.subTest(command=command):
                self.assertFalse(refuses(self.ask(command)), command)
        # A test run slowed on purpose crawled past the two-minute cut: refused, a wide check's too.
        for session, command in (("made-up-id", "cd code/pkg && taskpolicy -c utility pnpm test src/a.test.ts"),
                                 ("made-up-id", "cd code/pkg && taskpolicy -b node ../../checks/test-limit.ts node src/run/test.ts a.test.ts"),
                                 ("made-up-id", "taskpolicy -c maintenance pnpm test:search src/a.test.ts"),
                                 ("wide-id", "cd code/pkg && taskpolicy -c background pnpm test")):
            with self.subTest(slowed=command):
                event = {"hook_event_name": "PreToolUse", "tool_name": "Bash", "session_id": session,
                         "cwd": TREE, "tool_input": {"command": command}}
                r = run("guard.py", json.dumps(event))
                self.assertTrue(refuses(r), r.stdout + r.stderr[-300:])
                self.assertIn("normal priority", r.stdout)
        # A walk ran 20 minutes: capped.py cuts it. Inside a turn already, this one waits on no other session's.
        env = {**os.environ, "WALK_CAP": "1", "TEST_LIMIT_HELD": "this test"}
        since = time.time()
        r = subprocess.run([sys.executable, os.path.join(CLAUDE, "tools", "capped.py"), "sleep", "30"],
                           capture_output=True, text=True, env=env, timeout=20)
        self.assertEqual(r.returncode, 124, r.stderr)
        self.assertLess(time.time() - since, 5)
        self.assertIn("cut at 1 seconds", r.stderr)
        for command in ("cd code/pkg && taskpolicy -c utility pnpm typecheck",
                        "taskpolicy -c user-interactive pnpm test src/a.test.ts",
                        "nice -n 10 python3 -c 'print(1)'"):
            with self.subTest(normal=command):
                self.assertFalse(refuses(self.ask(command)), command)

    # Guards: a command that loses work or ends another session's programs no longer being refused;
    # a plain push passing every hold /8-ship push keeps; a hand push to the almanac branch,
    # publishing unsaved work or losing my co-founder's answers; the guard letting every
    # refused command through, silently, once its reader fails.
    def test_what_loses_work_is_refused_even_when_the_reader_fails(self):
        for command in ("git reset --hard", "pkill python", "git checkout main", "killall node"):
            with self.subTest(command=command):
                self.assertTrue(refuses(self.ask(command)))
        for command in ("git push", "git push origin work", "git push origin HEAD:work", "git push -u origin HEAD",
                        "git commit -m x && git push", "git push origin +abc:refs/heads/work"):
            with self.subTest(command=command):
                r = self.ask(command)
                self.assertTrue(refuses(r), r.stdout + r.stderr[-300:])
                self.assertIn("/8-ship push", r.stdout)
        for command in ("git push --dry-run", "git push origin other", "cd /tmp/made-up && git push",
                        "git log --grep push", "echo git push"):
            with self.subTest(command=command):
                r = self.ask(command)
                self.assertFalse(refuses(r), r.stdout)
        checkout = tempfile.mkdtemp(prefix="almanac-checkout-")
        self.addCleanup(shutil.rmtree, checkout, True)
        subprocess.run(["git", "init", "-q", "-b", "almanac", checkout], check=True)
        for command in ("git push origin almanac", "git push origin HEAD:almanac",
                        "git push -f origin +x:refs/heads/almanac", f"cd {checkout} && git push origin almanac",
                        f"cd {checkout} && git push", f"git -C {checkout} push"):
            with self.subTest(command=command):
                r = self.ask(command)
                self.assertTrue(refuses(r), r.stdout + r.stderr[-300:])
                self.assertIn("run publish", r.stdout)
        for command in ("git push --dry-run origin almanac", "pnpm --filter almanac run publish",
                        "git fetch origin almanac", "cd /tmp/made-up && git push origin other"):
            with self.subTest(command=command):
                r = self.ask(command)
                self.assertFalse(refuses(r), r.stdout)
        # Guards: a session committing with plain git, past the ship's refusal. One naming its own
        # files passes: deploy's fix, a merge's settled file, a new file at the root.
        with open(os.path.join(TREE, "settled.md"), "w") as f:
            f.write("x\n")
        for command in ("git commit -m x", "git commit -am x", "git add -A", "git add .", "git add .claude",
                        "git add '*.md'", "git -C .claude add -u", "git commit -m x -- .claude"):
            with self.subTest(command=command):
                r = self.ask(command)
                self.assertTrue(refuses(r), r.stdout + r.stderr[-300:])
                self.assertIn("Your stop saves your files", r.stdout)
        for command in ("git add settled.md", "git add -- settled.md && git commit -m 'Fix' -- settled.md",
                        "git commit -m x -- settled.md", "cd /tmp/made-up && git commit -am x",
                        "git log --grep commit", "git restore --staged settled.md"):
            with self.subTest(command=command):
                r = self.ask(command)
                self.assertFalse(refuses(r), r.stdout)
        # The reader raising inside judge must not let a refused command through.
        code = (
            "import importlib.util, io, json, sys\n"
            f"sys.path.insert(0, {os.path.join(TREE, '.claude', 'lib')!r})\n"
            f"spec = importlib.util.spec_from_file_location('guard', {os.path.join(TREE, '.claude', 'hooks', 'guard.py')!r})\n"
            "g = importlib.util.module_from_spec(spec); spec.loader.exec_module(g)\n"
            "def boom(*a, **k): raise RuntimeError('reader broke')\n"
            "g.judge = boom\n"
            "sys.stdin = io.StringIO(json.dumps({'session_id': 's', 'cwd': '/tmp', "
            "'tool_input': {'command': sys.argv[1]}}))\n"
            "g.main()\n")
        for command in ("pkill python", "git reset --hard", "kill 12345", "fuser -k 6200/tcp", "git commit -m x"):
            with self.subTest(command=command):
                r = subprocess.run([sys.executable, "-c", code, command], capture_output=True, text=True,
                                   env={"HOME": os.path.join(TREE, "home"), "PATH": os.environ["PATH"]}, timeout=60)
                self.assertTrue(refuses(r), r.stdout + r.stderr[-300:])


class Realistic(unittest.TestCase):
    """Real-shaped events, and the decision each hook must give."""

    # Guards: one session reaching another by SendMessage, which I never see; a file
    # sent out through SendUserFile, which every session is refused, and no other tool.
    def test_sendmessage_and_senduserfile_are_refused_alone(self):
        r = run("mailbox.py", json.dumps({"hook_event_name": "PreToolUse", "tool_name": "SendMessage",
                                          "tool_input": {"to": "x", "message": "y"}}))
        self.assertTrue(refuses(r))
        r = run("send-file.py", json.dumps({"hook_event_name": "PreToolUse", "tool_name": "SendUserFile",
                                            "tool_input": {"path": "x.png"}}))
        self.assertTrue(refuses(r))
        self.assertIn("SendUserFile is never used", r.stdout)
        for raw in [json.dumps({"hook_event_name": "PreToolUse", "tool_name": "Read",
                                "tool_input": {"file_path": "x"}}), *BROKEN.values()]:
            with self.subTest(event=raw):
                r = run("send-file.py", raw)
                self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "", ""))

    # Guards: a helper reporting with a `cat` of its own still
    # waiting on typed input, which ran unseen for hours.
    def test_a_helper_never_reports_past_a_shell_it_left_running_unnamed(self):
        folder = os.path.join(TREE, "sid-h")
        for part in ("subagents", "tasks"):
            os.makedirs(os.path.join(folder, part))
        with open(os.path.join(folder, "subagents", "agent-a1.jsonl"), "w") as f:
            f.write(json.dumps({"type": "user", "message": {"content": [{
                "type": "tool_result", "tool_use_id": "t1", "content": "Command did not complete within its 60s "
                "timeout and was moved to the background (ID: bh1)."}]}}) + "\n")

        def report(message: str) -> subprocess.CompletedProcess:
            event = {"hook_event_name": "PreToolUse", "tool_name": "SubagentHandback", "session_id": "sid-h",
                     "transcript_path": folder + ".jsonl", "agent_id": "a1", "agent_type": "Explore",
                     "tool_input": {"message": message}}
            env = {k: v for k, v in os.environ.items() if not k.startswith("CLAUDE")}
            env.update(CLAUDE_PROJECT_DIR=TREE, CLAUDE_PID=str(os.getpid()))
            return subprocess.run([sys.executable, os.path.join(TREE, ".claude", "hooks", "helper-shells.py")],
                                  input=json.dumps(event), capture_output=True, text=True, env=env, cwd=TREE,
                                  timeout=60)

        # Its shell runs under this Claude, writing to its task's file.
        with open(os.path.join(folder, "tasks", "bh1.output"), "w") as out:
            shell = subprocess.Popen(["/bin/sleep", "30"], stdout=out)
        try:
            r = report("My findings.")
            self.assertTrue(refuses(r), r.stdout + r.stderr)
            self.assertIn("bh1", r.stdout)
            # A shell its session still needs stays: its report names it.
            r = report("Its test run, bh1, still runs.")
            self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "", ""))
        finally:
            shell.kill()
            shell.wait()
        # Stopped, its report leaves.
        r = report("My findings.")
        self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "", ""))
        for raw in BROKEN.values():
            with self.subTest(event=raw):
                r = run("helper-shells.py", raw)
                self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "", ""))

    def edit(self, path: str, tool: str = "Edit", session: str = SESSION, cwd: str = "") -> subprocess.CompletedProcess:
        key = "notebook_path" if tool == "NotebookEdit" else "file_path"
        return run("live-layer.py", json.dumps({"hook_event_name": "PreToolUse", "tool_name": tool, "cwd": cwd or TREE,
                                                "session_id": session, "tool_input": {key: path}}))

    # Guards: an edit of a live layer file, met by every running session at once.
    def test_live_layer_refuses_an_edit_of_a_live_layer_file(self):
        copy = TREE + "-fix-77"
        for tool, path in (("Edit", os.path.join(TREE, ".claude", "tools", "say.py")),
                           ("Write", os.path.join(TREE, ".claude", "skills", "new", "SKILL.md")),
                           ("NotebookEdit", os.path.join(TREE, ".claude", "lib", "book.ipynb")),
                           ("Edit", os.path.join(TREE, "CLAUDE.md")),
                           ("Edit", os.path.join(TREE, "knowledge", "0010-playbook", "thinking", "axioms.md")),
                           ("Edit", ".claude/hooks/guard.py")):
            with self.subTest(tool=tool, path=path):
                r = self.edit(path, tool)
                self.assertTrue(refuses(r), r.stdout)
                rel = os.path.relpath(os.path.join(TREE, path), TREE)
                said = json.loads(r.stdout)["hookSpecificOutput"]["permissionDecisionReason"]
                self.assertEqual(said, f"Refused: {rel} is a live layer file. Every running session would meet this "
                                       f"edit at its next call. Edit it in your copy: {os.path.join(copy, rel)}. No copy "
                                       "yet: python3 .claude/tools/fix.py copy 77. Then fix.py check 77. Nothing refuses it → "
                                       "fix.py land 77. One changing what I see, or my standards, waits for my "
                                       "ruling first.")
        # A layer update left open on a clash: that file alone is settled where it stands.
        aside = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, aside)
        with patch.dict(os.environ, {"GIT_DIR": os.path.join(aside, "g"), "GIT_WORK_TREE": TREE}):
            git = lambda *args, given="": subprocess.run(["git", *args], input=given, check=True, capture_output=True,
                                                         text=True, cwd=TREE).stdout.strip()
            git("init", "-q")
            blob = git("hash-object", "-w", "--stdin", given="x")
            git("update-index", "--index-info", given="".join(f"100644 {blob} {n}\tCLAUDE.md\n" for n in (2, 3)))
            self.assertFalse(refuses(self.edit(os.path.join(TREE, "CLAUDE.md"))))
            self.assertTrue(refuses(self.edit(".claude/hooks/guard.py")))
        # A session holding no number is named none.
        r = self.edit(os.path.join(TREE, "CLAUDE.md"), session="sid-unknown")
        self.assertTrue(refuses(r))
        self.assertIn("python3 .claude/tools/fix.py copy NN.", r.stdout)

    # Guards: a skill grown past its ceiling, by an Edit or a Write no hook read.
    def test_lean_refuses_an_edit_or_a_write_past_a_ceiling(self):
        with open(os.path.join(CLAUDE, "settings.json")) as f:
            entries = json.load(f)["hooks"]["PreToolUse"]
        self.assertIn("Edit|Write", [e.get("matcher") for e in entries
                                     if any("lean.py" in h["command"] for h in e["hooks"])])
        skill = os.path.join(TREE, ".claude", "skills", "lean-x", "SKILL.md")
        os.makedirs(os.path.dirname(skill))
        self.addCleanup(shutil.rmtree, os.path.dirname(skill))
        with open(skill, "w") as f:
            f.write("word " * 1999 + "end")

        def call(tool: str, given: dict) -> subprocess.CompletedProcess:
            return run("lean.py", json.dumps({"hook_event_name": "PreToolUse", "tool_name": tool, "cwd": TREE,
                                              "session_id": SESSION, "tool_input": {"file_path": skill, **given}}))

        for tool, given in (("Edit", {"old_string": "end", "new_string": "end two more"}),
                            ("Write", {"content": "word " * 2001})):
            with self.subTest(tool=tool):
                r = call(tool, given)
                self.assertTrue(refuses(r), r.stdout + r.stderr)
                self.assertIn("past its ceiling of 2000", r.stdout)
        r = call("Edit", {"old_string": "end", "new_string": "last"})
        self.assertEqual((r.returncode, r.stdout), (0, ""), r.stderr)

    # Guards: one skill's 4,500 tokens loaded ten times into one conversation.
    def test_a_skill_loads_once_then_again_only_when_it_changed(self):
        work = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, work)
        path = os.path.join(work, "t.jsonl")
        skill = os.path.join(TREE, ".claude", "skills", "agenda")
        os.makedirs(skill)
        self.addCleanup(shutil.rmtree, skill)
        with open(os.path.join(skill, "SKILL.md"), "w") as f:
            f.write("# It\n")

        def call(at: str, name: str = "agenda") -> str:
            body = {"type": "user", "isMeta": True, "timestamp": at, "message": {"content": [
                {"type": "text", "text": f"Base directory for this skill: /x/.claude/skills/{name}\n\n# It"}]}}
            with open(path, "w") as f:
                f.write(json.dumps(body, separators=(",", ":")) + "\n")
            return run("skill-once.py", json.dumps({"hook_event_name": "PreToolUse", "tool_name": "Skill", "cwd": TREE,
                                                    "session_id": SESSION, "transcript_path": path,
                                                    "tool_input": {"skill": "agenda", "args": "add it"}})).stdout

        self.assertIn("agenda is already above in this conversation, unchanged. Follow it again from its first step, "
                      "with these words: add it", call("2999-01-01T00:00:00.000Z"))
        self.assertEqual(call("2001-01-01T00:00:00.000Z"), "")
        self.assertEqual(call("2999-01-01T00:00:00.000Z", "agenda-two"), "")

    # Guards: a session proposing to fix another session's file, with no door meeting the edit.
    def test_a_file_a_running_neighbour_wrote_is_refused_until_my_words_name_it(self):
        theirs, shared = os.path.join(TREE, "code", "neighbour.ts"), os.path.join(TREE, ".claude", "state", "x.md")
        written = os.path.join(TREE, "sid-78.jsonl")
        with open(written, "w") as f:
            for i, path in enumerate((theirs, shared)):
                f.write(json.dumps({"type": "assistant", "message": {"content": [{
                    "type": "tool_use", "id": f"t{i}", "name": "Write",
                    "input": {"file_path": path, "content": "x"}}]}}) + "\n")
        folder = os.path.join(TREE, ".claude", "state", "sessions", "78")
        os.makedirs(folder)
        self.addCleanup(shutil.rmtree, folder)

        def seat(pid: int) -> None:
            with open(os.path.join(folder, "record.json"), "w") as f:
                json.dump({"number": "78", "session_id": "sid-78", "pid": pid, "transcript": written}, f)

        def edit(path: str, mine: str) -> subprocess.CompletedProcess:
            said = transcript(f"mine-{len(mine)}-{os.path.basename(path)}.jsonl", [("user", mine)])
            return run("live-layer.py", json.dumps({
                "hook_event_name": "PreToolUse", "tool_name": "Edit", "cwd": TREE, "session_id": SESSION,
                "transcript_path": said, "tool_input": {"file_path": path}}))

        seat(os.getpid())
        r = edit(theirs, "Go on.")
        self.assertTrue(refuses(r), r.stdout + r.stderr)
        self.assertIn("code/neighbour.ts is session 78's work, and session 78 works now. Session 78 fixes "
                      "its own file: say so in one line, and go on.", r.stdout)
        # Guards: a helper sent to rebuild another session's page in its own copy.
        r = edit(os.path.join(TREE + "-fix-77", "code", "neighbour.ts"), "Go on.")
        self.assertTrue(refuses(r), r.stdout + r.stderr)
        self.assertIn("code/neighbour.ts is session 78's work", r.stdout)
        for path, mine in ((theirs, "Fix neighbour.ts yourself."), (shared, "Go on."),
                           (os.path.join(TREE, "code", "own.ts"), "Go on.")):
            with self.subTest(path=path, mine=mine):
                r = edit(path, mine)
                self.assertEqual((r.returncode, r.stdout), (0, ""), r.stderr)
        # Guards: a file two missions share by their plan's seam, refused to the second while the first works.
        lead = os.path.join(TREE, ".claude", "state", "sessions", "70")
        os.makedirs(lead)
        self.addCleanup(shutil.rmtree, lead)
        with open(os.path.join(lead, "record.json"), "w") as f:
            json.dump({"number": "70", "session_id": "sid-70", "title": "70-team"}, f)
        titles = {}
        for n in ("77", "78"):
            record = os.path.join(TREE, ".claude", "state", "sessions", n, "record.json")
            with open(record) as f:
                kept = json.load(f)
            titles[n] = kept["title"] = kept.get("title") or f"{n}-work"
            with open(record, "w") as f:
                json.dump(kept, f)
        two = {"id": "AB", "name": "two", "session": "78", "title": titles["78"]}
        for seam, outside, more, held in ((["AA", "AB"], [], [two], False), (["AA", "AC"], [], [two], True),
                                          (["AA"], ["78"], [], False), (["AA"], ["79"], [], True)):
            with self.subTest(seam=seam, outside=outside):
                with open(os.path.join(lead, "stages.json"), "w") as f:
                    json.dump({"seams": [{"file": "code/neighbour.ts", "missions": seam, "sessions": outside,
                                          "split": "Each its lines."}],
                               "stages": [{"missions": [
                                   {"id": "AA", "name": "one", "session": "77", "title": titles["77"]}, *more]}]}, f)
                r = edit(theirs, "Go on.")
                self.assertEqual(refuses(r), held, r.stdout + r.stderr)
        seat(os.getpid())
        # Guards: a session held on an idle neighbour's file until that neighbour committed.
        # Claude Code's own record says whether it works; 1100's tools read whether work of its own still runs.
        tools, live = os.path.join(TREE, ".claude", "tools"), os.path.join(TREE, "home", ".claude", "sessions")
        shutil.copytree(os.path.join(CLAUDE, "tools"), tools,
                        ignore=shutil.ignore_patterns("__pycache__", "node_modules", "*-test.py"))
        os.makedirs(live)
        self.addCleanup(shutil.rmtree, tools)
        self.addCleanup(shutil.rmtree, live)
        for status, held in (("busy", True), ("waiting", True), ("idle", False), ("shell", False)):
            with self.subTest(status=status):
                with open(os.path.join(live, "78.json"), "w") as f:
                    json.dump({"pid": os.getpid(), "sessionId": "sid-78", "status": status, "startedAt": 0,
                               "updatedAt": 1}, f)
                r = edit(theirs, "Go on.")
                self.assertEqual((refuses(r), r.returncode), (held, 0), r.stdout + r.stderr)
        # Its turn over, a command of its own still running: its file stays its own.
        with open(written, "a") as f:
            f.write(json.dumps({"type": "assistant", "timestamp": "2026-12-04T20:00:00Z", "message": {"content": [{
                "type": "tool_use", "id": "bg", "name": "Bash",
                "input": {"command": "sleep 60", "run_in_background": True}}]}}) + "\n")
            f.write(json.dumps({"type": "user", "timestamp": "2026-12-04T20:00:01Z",
                                "toolUseResult": {"backgroundTaskId": "b1"}, "message": {"content": [{
                                    "type": "tool_result", "tool_use_id": "bg", "content": "Running."}]}}) + "\n")
        r = edit(theirs, "Go on.")
        self.assertTrue(refuses(r), r.stdout + r.stderr)
        os.remove(os.path.join(live, "78.json"))
        # Once the neighbour ends, its file is free.
        ended = subprocess.Popen(["/usr/bin/true"])
        ended.wait()
        seat(ended.pid)
        r = edit(theirs, "Go on, again.")
        self.assertEqual((r.returncode, r.stdout), (0, ""), r.stderr)

    # Guards: an early automatic compaction cutting a session's conversation, unasked.
    def test_early_compaction(self):
        early = transcript("early.jsonl", [("user", "hi"), ("assistant", "hello")], tokens=1000)
        late = transcript("late.jsonl", [("user", "hi"), ("assistant", "hello")], tokens=190000)
        event = {"hook_event_name": "PreCompact", "trigger": "auto"}
        self.assertTrue(refuses(run("early-compaction.py", json.dumps({**event, "transcript_path": early}))))
        self.assertFalse(refuses(run("early-compaction.py", json.dumps({**event, "transcript_path": late}))))
        self.assertFalse(refuses(run("early-compaction.py", json.dumps({**event, "transcript_path": "/nowhere"}))))
        self.assertFalse(refuses(run("early-compaction.py", json.dumps({**event, "trigger": "manual",
                                                                       "transcript_path": early}))))

    # Guards: a wave I sent and no session folded, my answers lost unseen.
    def test_a_wave_is_never_lost(self):
        r = run("wave-open.py", json.dumps({"hook_event_name": "UserPromptSubmit", "prompt": "ok",
                                            "session_id": SESSION}))
        self.assertEqual(r.returncode, 0)
        self.assertIn("Wave 1 was sent", json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"])
        self.assertEqual(run("wave-open.py", json.dumps({"prompt": "ok", "session_id": "other"})).stdout.strip(), "")

    # Guards: the audit's finding: prototype-route.py skipped no notice, and routed a task's
    # notice to /4-prototype as if I had typed it.
    def test_a_notice_is_never_routed_to_a_prototype(self):
        with open(os.path.join(TREE, ".claude", "state", "sessions", "77", "prototype"), "w") as f:
            f.write("profile-header\n")
        try:
            said = lambda prompt: run("prototype-route.py", json.dumps(
                {"hook_event_name": "UserPromptSubmit", "prompt": prompt, "session_id": SESSION})).stdout.strip()
            self.assertIn("4-prototype", said("I prefer v2, darker"))
            for notice in ("<task-notification>\n<task-id>b1</task-id>\n</task-notification>",
                           '<agent-message from="a1">It holds.</agent-message>'):
                self.assertEqual(said(notice), "", notice)
        finally:
            os.remove(os.path.join(TREE, ".claude", "state", "sessions", "77", "prototype"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
