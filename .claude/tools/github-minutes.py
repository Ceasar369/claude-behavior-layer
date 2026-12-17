#!/usr/bin/env python3
"""github-minutes.py — the GitHub Actions minutes spent this month, what is left, and what a push would cost."""

import argparse
import concurrent.futures
import datetime
import json
import math
import os
import subprocess
import sys

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import project  # noqa: E402
import registry  # noqa: E402

ROOT = project.ROOT
KEPT = os.path.join(ROOT, ".claude", "state", "github-minutes", "runs.json")
# Days before the count starts that a run may have been created, and run again since.
BEFORE = 7


class Unread(Exception):
    """GitHub, or the lanes' picker, gave no answer: its reason."""


def ask(path: str) -> dict:
    r = subprocess.run(["gh", "api", path], cwd=ROOT, capture_output=True, text=True)
    try:
        if r.returncode == 0:
            return json.loads(r.stdout)
    except ValueError:
        pass
    raise Unread(((r.stderr or r.stdout).strip().splitlines() or ["no reason given"])[-1])


def when(stamp: str) -> datetime.datetime:
    return datetime.datetime.fromisoformat(stamp.replace("Z", "+00:00"))


def starts(now: datetime.datetime) -> datetime.datetime:
    """When this month's count starts."""
    month = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    since = project.MINUTES["since"]
    return max(month, when(since)) if since else month


def pages(path: str, key: str) -> list:
    out, page = [], 1
    while True:
        got = ask(f"{path}&per_page=100&page={page}")
        out += got[key]
        if not got[key] or len(out) >= got["total_count"]:
            return out
        page += 1


def timed(job: dict, now: datetime.datetime) -> int:
    """The minutes one job is billed: 0 for one that never ran a step."""
    if not job.get("steps") or not job.get("started_at"):
        return 0
    end = when(job["completed_at"]) if job.get("completed_at") else now
    return max(1, math.ceil((end - when(job["started_at"])).total_seconds() / 60))


def jobs(run: dict, now: datetime.datetime) -> list:
    return [{"name": j["name"], "ended": j.get("conclusion") or "", "began": j.get("started_at") or "",
             "attempt": j.get("run_attempt", 1), "minutes": timed(j, now)}
            for j in pages(f"repos/{{owner}}/{{repo}}/actions/runs/{run['id']}/jobs?filter=all", "jobs")]


def runs(now: datetime.datetime) -> list:
    """Each run since the count started, newest first."""
    day = (starts(now) - datetime.timedelta(days=BEFORE)).strftime("%Y-%m-%d")
    listed = pages(f"repos/{{owner}}/{{repo}}/actions/runs?created=%3E%3D{day}", "workflow_runs")
    try:
        with open(KEPT) as f:
            held = json.load(f)
    except (OSError, ValueError):
        held = {}
    keys = {f"{r['id']}:{r['run_attempt']}": r for r in listed}
    due = [k for k in keys if k not in held]
    with concurrent.futures.ThreadPoolExecutor(8) as pool:
        read = dict(zip(due, pool.map(lambda k: jobs(keys[k], now), due)))
    kept = {k: held[k] if k in held else read[k] for k, r in keys.items() if r["status"] == "completed"}
    if kept != held:
        os.makedirs(os.path.dirname(KEPT), exist_ok=True)
        registry.write_whole(KEPT, json.dumps(kept))
    return [{"sha": r["head_sha"], "branch": r["head_branch"], "going": r["status"] != "completed",
             "jobs": kept.get(k) or read.get(k) or []}
            for k, r in sorted(keys.items(), key=lambda x: x[1]["created_at"], reverse=True)]


def spent(found: list, now: datetime.datetime) -> int:
    first = starts(now)
    return sum(j["minutes"] for r in found for j in r["jobs"] if j["began"] and when(j["began"]) >= first)


def pick(*words: str, paths: str = "") -> list:
    """The lanes the project's own picker names."""
    r = subprocess.run([*project.MINUTES["pick"], *words], cwd=ROOT, input=paths, capture_output=True, text=True)
    try:
        if r.returncode == 0:
            return json.loads(r.stdout)
    except ValueError:
        pass
    raise Unread(f"the lanes were not picked: {((r.stderr or r.stdout).strip().splitlines() or ['no reason'])[-1]}")


def lane(job: str) -> str:
    """The lane a job belongs to: a slice carries its lane's name first."""
    return job.split(", slice ")[0]


def cost(found: list, picked: list, every: list) -> tuple:
    """The minutes a push picking these lanes would spend, and each lane uncounted."""
    # A push's cost is each job every push runs, then each lane its change picks, at what the
    # newest run passing that lane whole spent on it. A lane no kept run passed is uncounted.
    total, unknown = 0, []
    for name in ["", *picked]:
        for r in found:
            last = max((j["attempt"] for j in r["jobs"]), default=1)
            held = [j for j in r["jobs"] if j["attempt"] == last
                    and (lane(j["name"]) == name if name else lane(j["name"]) not in every)]
            if held and all(j["ended"] == "success" for j in held) and any(j["minutes"] for j in held):
                total += sum(j["minutes"] for j in held)
                break
        else:
            unknown.append(name or "what every push runs")
    return total, unknown


def read(base: str = "") -> dict:
    """Spent, left and each commit still checked; with `base`, the cost of pushing after it."""
    # GitHub's billing page needs a right our login lacks, so this counts the jobs themselves,
    # every attempt of every run, from the month's first day UTC, or from "since" when later.
    # A finished run changes only by a new attempt, so KEPT holds each one's jobs.
    now = datetime.datetime.now(datetime.timezone.utc)
    found = runs(now)
    used = spent(found, now)
    out = {"spent": used, "left": project.MINUTES["allowance"] - used,
           "going": [r["sha"] for r in found if r["going"] and r["branch"] == project.BRANCH]}
    if base:
        paths = subprocess.run(["git", "-C", ROOT, "diff", "--name-only", "--no-renames", base, "HEAD"],
                               capture_output=True, text=True).stdout
        out["cost"], out["unknown"] = cost(found, pick(paths=paths), pick("--all"))
    return out


def said(got: dict) -> str:
    line = f"GitHub minutes: {got['left']:,} left of {project.MINUTES['allowance']:,} this month."
    if "cost" in got:
        line = f"This push costs about {got['cost']} GitHub minutes. " + line
        if got["unknown"]:
            line += f" Uncounted, never passed yet: {', '.join(got['unknown'])}."
    return line


def main(argv: list) -> int:
    argparse.ArgumentParser(
        description="The GitHub Actions minutes this project spent this month, what is left, and what a push would cost.",
        epilog="  github-minutes.py            spent, left, and each run still going\n"
               "  github-minutes.py cost       the same, and the cost of what a push would carry now\n\n"
               "project.json's \"minutes\" names the allowance, the floor, since when the account counts,\n"
               "and the command picking a change's lanes. No allowance counts nothing.",
        formatter_class=argparse.RawDescriptionHelpFormatter).parse_known_args(argv)
    if argv not in ([], ["cost"]):
        print("Say github-minutes.py, or github-minutes.py cost.", file=sys.stderr)
        return 2
    if not project.MINUTES["allowance"]:
        print("This project names no GitHub minutes.")
        return 0
    try:
        got = read("@{u}" if argv else "")
    except Unread as e:
        print(f"GitHub's minutes were not read: {e}", file=sys.stderr)
        return 1
    print(said(got))
    for sha in got["going"]:
        print(f"Still checked: {sha[:8]}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
