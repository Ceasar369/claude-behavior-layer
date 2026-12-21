#!/usr/bin/env python3
"""rule-table.py — prints every enforced rule beside what enforces it."""

import argparse
import ast
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SEP = " · "
SESSION_SCOPE = ".claude"
USAGE = """\
    rule-table.py                         every row, <enforcer> · <its rule>
    rule-table.py check                   names each enforcer with no rule line
    rule-table.py code/backend  only the rows for the code there

An enforcer is a hook .claude/settings.json runs, a lint rule in biome.json
carrying a message, or a setting in .claude/settings.json. A hook names its
rule in its docstring's first line, one whole sentence; a lint rule, in its
message; a setting, in SETTINGS, keyed by its value.

Left out: a hook whose first line reads "the hook behind" a skill, a lint
rule with no message, and the settings in SETUP, which refuse nothing.

A lint row is for the files its includes reach. A hook's or a setting's row
is for code under .claude/, since it governs a session, not a file."""

# A setting cannot carry a line, so its rule is named here, keyed by its value:
# a changed value names no rule until one is written.
SETTINGS = {
    ("env", "CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS", "4"): "Four agents run at once, at most.",
    ("env", "CLAUDE_CODE_DISABLE_BG_SHELL_PRESSURE_REAP", "1"):
        "A background command runs to its end, never killed for memory.",
    ("env", "BASH_DEFAULT_TIMEOUT_MS", "60000"): "A command past 60 seconds moves to the background, its limit unnamed.",
    ("env", "BASH_MAX_TIMEOUT_MS", "60000"): "No foreground command holds a session past 60 seconds.",
    ("env", "BASH_MAX_OUTPUT_LENGTH", "16000"): "A print past 16,000 characters enters as its file's path and its opening.",
    ("env", "CLAUDE_CODE_MCP_AUTO_BACKGROUND_MS", "60000"): "A browser call past 60 seconds moves to the background.",
    ("disableClaudeAiConnectors", True): "No claude.ai connector loads in a session.",
    ("disableWorkflows", True): "No session runs a Claude Code workflow.",
    ("enableArtifact", False): "No session makes an artifact.",
    ("awaySummaryEnabled", False): "No session writes a summary while I am away.",
    ("autoMemoryEnabled", False): "No session keeps its own memory.",
    ("autoCompactEnabled", False): "A session hands over, never compacts.",
}

SETUP = {
    ("$schema",), ("hooks",), ("permissions",), ("statusLine",),
    ("enabledMcpjsonServers",), ("skillOverrides",), ("env", "CLAUDE_CODE_SHELL"),
}


def _read_json(path):
    with open(path) as f:
        return json.load(f)


def first_line(path):
    """The first line of a Python file's docstring, or None."""
    try:
        with open(path) as f:
            doc = ast.get_docstring(ast.parse(f.read()), clean=False)
    except (OSError, SyntaxError):
        return None
    return doc.splitlines()[0].strip() if doc else None


def hook_rule(path):
    """(rule, left_out). A rule is one whole sentence, after '<name> — '."""
    line = first_line(path)
    if not line:
        return None, False
    name = os.path.basename(path)
    rule = line[len(name):].lstrip(" —-") if line.startswith(name) else line
    if rule.startswith("the hook behind"):
        return None, True
    return (rule if rule.endswith(".") else None), False


def hooks(root):
    settings = _read_json(os.path.join(root, ".claude", "settings.json"))
    seen = []
    for groups in settings.get("hooks", {}).values():
        for group in groups:
            for hook in group.get("hooks", []):
                for name in re.findall(r"\.claude/hooks/([\w.-]+\.py)", hook.get("command", "")):
                    if name not in seen:
                        seen.append(name)
    rows = []
    for name in seen:
        rule, left_out = hook_rule(os.path.join(root, ".claude", "hooks", name))
        if not left_out:
            rows.append({"enforcer": f".claude/hooks/{name}", "rule": rule, "scope": SESSION_SCOPE})
    return rows


def settings(root):
    data = _read_json(os.path.join(root, ".claude", "settings.json"))
    keyed = []
    for key, value in data.items():
        if key == "env":
            keyed += [(("env", k), v) for k, v in value.items()]
        elif key == "enabledPlugins":
            keyed += [(("enabledPlugins", k), v) for k, v in value.items()]
        else:
            keyed.append(((key,), value))
    rows = []
    for key, value in keyed:
        if key in SETUP or (key[0] == "enabledPlugins" and value is True):
            continue
        if key[0] == "enabledPlugins":
            rule = f"The {key[1]} plugin never loads in this project's sessions."
        else:
            rule = SETTINGS.get(key + (value,))
        rows.append({"enforcer": ".claude/settings.json " + " ".join(key), "rule": rule,
                     "scope": SESSION_SCOPE})
    return rows


def _messages(options):
    found = []
    if isinstance(options, dict):
        for key, value in options.items():
            if key == "message" and isinstance(value, str):
                found.append(value)
            elif key in ("deniedGlobals", "paths") and isinstance(value, dict):
                found += [v if isinstance(v, str) else v.get("message") for v in value.values()
                          if isinstance(v, str) or isinstance(v, dict) and v.get("message")]
            else:
                found += _messages(value)
    elif isinstance(options, list):
        for item in options:
            found += _messages(item)
    return found


def lints(root):
    biome = _read_json(os.path.join(root, "biome.json"))
    blocks = [(biome.get("linter", {}), ["**"])]
    blocks += [(o.get("linter", {}), o.get("includes", ["**"])) for o in biome.get("overrides", [])]
    rows = []
    for linter, includes in blocks:
        where = ", ".join(g for g in includes if not g.startswith("!"))
        for group in linter.get("rules", {}).values():
            if not isinstance(group, dict):
                continue
            for name, config in group.items():
                for message in _messages(config.get("options") if isinstance(config, dict) else None):
                    rows.append({"enforcer": f"biome.json {name}, {where}", "rule": message,
                                 "includes": includes})
    return rows, biome.get("files", {}).get("includes", ["**"])


def _glob(pattern):
    out, i = "", 0
    while i < len(pattern):
        if pattern.startswith("**/", i):
            out, i = out + "(?:.*/)?", i + 3
        elif pattern.startswith("**", i):
            out, i = out + ".*", i + 2
        elif pattern[i] == "*":
            out, i = out + "[^/]*", i + 1
        elif pattern[i] == "?":
            out, i = out + "[^/]", i + 1
        else:
            out, i = out + re.escape(pattern[i]), i + 1
    return re.compile(out + r"\Z")


def included(path, includes):
    """Whether a path passes Biome includes: one plain glob matches, no '!' glob does."""
    plain = [g for g in includes if not g.startswith("!")]
    banned = [g[1:] for g in includes if g.startswith("!")]
    return any(_glob(g).match(path) for g in plain) and not any(_glob(g).match(path) for g in banned)


def files_under(root, path):
    """The files git sees under a path, ignored ones left out; a lone path stands for itself."""
    listed = subprocess.run(["git", "ls-files", "-co", "--exclude-standard", "--", path],
                            cwd=root, capture_output=True, text=True).stdout.split()
    return listed or [path]


def _under(path, folder):
    return path in (".", "") or path == folder or path.startswith(folder + "/") \
        or folder.startswith(path.rstrip("/") + "/")


def table(root, path=None):
    lint_rows, top = lints(root)
    rows = hooks(root) + lint_rows + settings(root)
    if path is None:
        return rows
    path = os.path.relpath(os.path.abspath(path), root) if os.path.isabs(path) else os.path.normpath(path)
    files = None
    kept = []
    for row in rows:
        if "scope" in row:
            if _under(path, row["scope"]):
                kept.append(row)
            continue
        files = files if files is not None else files_under(root, path)
        if any(included(f, top) and included(f, row["includes"]) for f in files):
            kept.append(row)
    return kept


def main(argv, root=ROOT):
    if argv[:1] in (["-h"], ["--help"]):
        argparse.ArgumentParser(prog="rule-table.py", description=__doc__, epilog=USAGE,
                                formatter_class=argparse.RawDescriptionHelpFormatter).parse_args(argv)
    word = argv[0] if argv else None
    rows = table(root, None if word in (None, "check") else word)
    if word == "check":
        missing = [r["enforcer"] for r in rows if not r["rule"]]
        if not missing:
            print("every enforcer names its rule")
            return 0
        for enforcer in missing:
            print(f"{enforcer}{SEP}no rule line")
        return 1
    for row in rows:
        print(f"{row['enforcer']}{SEP}{row['rule'] or 'no rule line'}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
