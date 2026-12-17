#!/usr/bin/env python3
"""own-hooks.py — runs the hooks a project names for itself."""

# .claude/settings.json is the layer's, the same in every project, so an update never clashes there:
# a project's own hooks sit in its .claude/project.json, under "hooks", by event.

import json
import os
import re
import subprocess
import sys
import time

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import project  # noqa: E402


def main() -> None:
    if not project.HOOKS:
        return
    raw = sys.stdin.read()
    try:
        event = json.loads(raw)
    except ValueError:
        return
    if event.get("hook_event_name") == "AfterShip":
        after_ship(raw, project.HOOKS.get("AfterShip", []))
        return
    asked = event.get("tool_name") or event.get("source") or ""
    for own in project.HOOKS.get(event.get("hook_event_name"), []):
        matcher = own.get("matcher")
        if isinstance(matcher, str) and matcher and not re.fullmatch(matcher, asked):
            continue
        limit = own["timeout"] if type(own.get("timeout")) is int else 60
        try:
            r = subprocess.run([sys.executable, os.path.join(project.ROOT, own["file"])],
                               input=raw, capture_output=True, text=True, timeout=limit)
        except subprocess.TimeoutExpired:
            print(f"{own['file']} ran past {limit} seconds, and was stopped.", file=sys.stderr)
            sys.exit(1)
        except OSError as e:
            print(f"{own['file']} did not run: {e}", file=sys.stderr)
            sys.exit(1)
        if r.stdout.strip() or r.returncode:
            sys.stdout.write(r.stdout)
            sys.stderr.write(r.stderr)
            sys.exit(r.returncode)


def after_ship(raw: str, owns: list) -> None:
    """Every AfterShip hook, started at once, each one's lines printed in `owns`' order."""
    # Side by side: one road's red, or its slowness, never holds another's.
    started, began = [], time.monotonic()
    for own in owns:
        limit = own["timeout"] if type(own.get("timeout")) is int else 60
        try:
            p = subprocess.Popen([sys.executable, os.path.join(project.ROOT, own["file"])],
                                 stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        except OSError as e:
            started.append((own, None, limit, f"{own['file']} did not run: {e}"))
            continue
        p.stdin.write(raw)
        p.stdin.close()
        started.append((own, p, limit, ""))
    for own, p, limit, failed in started:
        if p is not None:
            try:
                out, err = p.communicate(timeout=max(0.1, began + limit - time.monotonic()))
                failed = "" if p.returncode == 0 else (err.strip().splitlines() or ["it failed, saying nothing"])[-1]
            except subprocess.TimeoutExpired:
                p.kill()
                out, failed = "", f"{own['file']} ran past {limit} seconds, and was stopped."
            sys.stdout.write(out)
        if failed:
            print(failed if failed.startswith(own["file"]) else f"{own['file']} failed: {failed}")


if __name__ == "__main__":
    main()
