#!/usr/bin/env python3
"""hook.py — the contract every skill's hook honours."""
# A skill is a UserPromptSubmit hook: it does all the work and blocks the prompt before Claude Code loads
# the skill body, so the skill costs no model turn and no tokens.
# A session calling a skill through its Skill tool is no prompt: a PreToolUse hook, matcher Skill, hears it
# through the same words(), and done() refuses the call with the same sentence; the zero-turn mod hands the
# sentence back as the call's result, so it never reads as a hook error.
# The floor every file here sits on is
# knowledge/0010-playbook/0013-thinking/thinking-protocols/behaviour-protocols/the-behaviour-axioms.md.

import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# The event words() is answering. done() replies in that event's shape.
answering = "UserPromptSubmit"
# A prompt a hook acts beside, never instead of: done() lets it through,
# its line riding along as the turn's context.
ASIDE = "aside"


def words(trigger: str) -> list:
    """The words typed after the trigger, or nothing at all."""
    # A prompt not starting with the trigger belongs to another hook or the model: exit 0, say nothing.
    # Every prompt in every session runs this, so it is first and cheap.
    # A Skill call naming the trigger's skill counts as typing it; its args are the words.
    # The event is kept on the returned list, as `.event`, so a caller never reads stdin twice.
    global answering
    try:
        event = json.load(sys.stdin)
    except Exception:
        sys.exit(0)
    if not isinstance(event, dict):
        sys.exit(0)
    if event.get("hook_event_name") == "PreToolUse":
        call = event.get("tool_input") or {}
        if event.get("tool_name") != "Skill" \
                or call.get("skill") != trigger.lstrip("/"):
            sys.exit(0)
        answering = "PreToolUse"
        said = call.get("args") or ""
    else:
        prompt = (event.get("prompt") or "").strip()
        # The trigger is a whole word: /0-session never answers /0-session-start.
        if not prompt.startswith(trigger) or prompt[len(trigger):][:1] not in ("", " ", "\n", "\t"):
            sys.exit(0)
        said = prompt[len(trigger):]
    rest = Words(said.split())
    rest.event = event
    return rest


def written(pattern: str) -> tuple:
    """The file a Write or Edit just wrote, matched, or nothing at all; returns the match, then the event."""
    # A write not to a matching path belongs to nobody here: exit 0, say nothing.
    try:
        event = json.load(sys.stdin)
    except Exception:
        sys.exit(0)
    if not isinstance(event, dict):
        sys.exit(0)
    if event.get("tool_name") not in ("Write", "Edit"):
        sys.exit(0)
    found = re.search(pattern, (event.get("tool_input") or {}).get("file_path") or "")
    if not found:
        sys.exit(0)
    return found, event


class Words(list):
    """A word list carrying the event it came from."""
    event: dict = {}

    def first(self) -> str:
        return self[0].lower() if self else ""


def again(event: dict) -> bool:
    """Whether a Stop event ends a turn a hook already held: its second end passes, so no hold ever loops."""
    # Claude Code sets stop_hook_active on a turn its own wait woke too, which no hook ever held.
    if not event.get("stop_hook_active"):
        return False
    import registry  # every prompt runs this file, and only a turn's end needs them
    import transcripts
    path = event.get("transcript_path") or ""
    for d in reversed(registry.tail(path) if os.path.isfile(path) else []):
        if transcripts.held(d):
            return True
        if transcripts.opener(d):
            return False
    return True


def done(line: str, end: bool = False) -> None:
    """Report one sentence and stop the prompt; a second line may follow, a newline apart."""
    # A blocked prompt always renders as a hook warning: blocking keeps a skill at zero tokens, so the colour is the price.
    # Success always says "successfully". Nothing else in this layer does.
    # A Skill call is refused instead, so its body never loads; with end, the session's turn ends there.
    if answering == "PreToolUse":
        out = {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "deny",
                "permissionDecisionReason": line,
            },
        }
        if end:
            out.update({"continue": False, "stopReason": line})
        print(json.dumps(out))
        sys.exit(0)
    if answering == ASIDE:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": line}}))
        sys.exit(0)
    print(json.dumps({
        "decision": "block",
        "reason": line,
        "hookSpecificOutput": {
            "hookEventName": "UserPromptSubmit",
            "suppressOriginalPrompt": True,
        },
    }))
    sys.exit(0)


def tool(trigger: str, path: str, verb: str, silent: str, passes: int = 0) -> None:
    """A skill whose whole work is one verb of one tool: run it, then done() with its last line, or `silent`."""
    # The first `passes` words are handed on. The tool's own line says whether it succeeded.
    said = words(trigger)
    r = subprocess.run([sys.executable, path, verb, *said[:passes]], capture_output=True, text=True)
    lines = (r.stdout + r.stderr).strip().splitlines()
    done(lines[-1] if lines else silent)

