# 08 — Coder

A session writes code, then checks it against the vault and your docs.

## What it does

`/5-coder` sizes the work first, by the files it writes, tests included. Past 40, `/coder-checklist` builds it, one line at a time. Otherwise `/5-coder` points the session to what it must know for the code in hand, then codes by the protocol that matches. Once done, it runs `/verify-docs` itself, through `/6-verify`. Each line of the vault or of your docs that the change contradicts comes to you.

## Your first try

In session 02:

```
/5-coder a tiny script, code/guide-lines.py: it prints each guide document's name and its line count, then the total.
```

In my walk it took under a minute. It wrote the script, ran it, and checked it against `wc -l guide/*.md`. Then it checked the vault itself: nothing contradicted.

Typed by hand right after, `/verify-docs` finds nothing new: "Nothing changed".

## Your stack

A coder finds no word on your languages, versions or folders until you write it. For one small script, it needed none. Document 20 names where your own stack documents go.

## Another coding hand

Say "with Codex", and a Codex session writes the code, in a copy of its own. A fresh Claude session then reviews it, and brings it in. It needs a Codex account: 04.

Codex sessions read `AGENTS.md`. It sends them to `CLAUDE.md` and `.claude/rules/`, then gives their own rules.

## Unproven here

- `/verify-docs`, through `/6-verify`. My walk ran the older check.
- Code written with Codex. No walk ran it.
- A docs folder. `docs` in `.claude/project.json` names none, so the check searched the vault alone.

## Check

```
python3 code/guide-lines.py
wc -l guide/*.md
```

Both print the same count for each document, and the same total.
