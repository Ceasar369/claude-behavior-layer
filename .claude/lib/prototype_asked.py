"""prototype_asked.py — what I asked of a prototype started from my own words, and who draws it alone."""
# Apart from lib/prototype_ask.py, which opens panes: an outside AI's lock and a check read this much alone.

import glob
import os

import prototypes
import registry

# My words, word for word, who draws and who builds, beside a subject's generations. A subject holding none was started
# by a Claude session's brief, and answers to the session holding it.
ASK = "ask.json"
# What every drawing session follows, from the project's root.
RECIPE = "knowledge/0010-playbook/0014-prototyping/prototyping-protocols/protocol-the-prototyping-recipe.md"


def way(subject: str) -> str:
    """Where SUBJECT's next round finds how it is drawn: the recipe, or the older files its drawer began by."""
    began = asked(subject)
    return (".claude/skills/prototype-generation/SKILL.md says how, from Step 4" if began and "way" not in began
            else f"{RECIPE} says how, from its step 1")


def asked(subject: str) -> dict:
    """What I asked of a subject started from my own words, or {}."""
    return registry.loaded(os.path.join(prototypes.APP, subject, ASK)) or {} if subject else {}


def draws(nn: str) -> bool:
    """Whether session NN draws a subject alone, from my own words."""
    return bool(nn) and any((registry.loaded(p) or {}).get("session") == nn
                            for p in glob.glob(os.path.join(prototypes.APP, "*", ASK)))
