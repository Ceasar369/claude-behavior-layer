# 10 — Blurbs

A file of words for an AI outside your sessions: ChatGPT, a coding agent on your Mac, or Muse.

## What they do

A blurb is one file, written for one reader. You paste it there yourself. Your words pick the reader:

- **Any AI.** The default, ChatGPT included. It carries `CLAUDE.md`, my rules and each file the work needs, in full. It ends on a code word. A reply opening on that word read the whole file.
- **A coding agent on your Mac.** Say "on this Mac", or name one, like Codex. It names each file by its path, and copies none.
- **Muse**, Meta's AI agent. Name it. It points Muse at this project's GitHub repository, and carries each document your talk needs. It is refused until your project holds `library/library-MOC.md`, which my layer leaves out.
- Words for another session need no blurb. One you want to read first comes as a hand-off in chat: "Send to session NN.", above a copy block.

## Your first try

In session 02, one after the other:

```
/blurb it reads guide/00-read-me.md and hands back every word a newcomer may not know, each with a plain replacement
```

```
/blurb a coding agent on this Mac reads guide/10-blurbs.md and names each command in it
```

Each writes one file in the session's folder, in under 35 seconds in my walk: `.claude/state/sessions/02/blurb-any-<date>-<time>.md`, then `blurb-mac-<date>-<time>.md`. Each turn's move names where to paste it.

The first file carries your own `~/.claude/CLAUDE.md` too. What you write there in 20 reaches ChatGPT.

It also carries the line of `CLAUDE.md` naming `work` as the branch your sessions share. Name yours there: 20.

A session's stop deletes its folder, its blurbs with it. Paste them first.

## Unproven here

- Pasting any of them. My walk pasted nothing anywhere.
- The one skill `/blurb`, and its Muse reader. My walk ran the two skills it replaced. Only its tool ran, in a scratch folder.

## Check

`.claude/state/sessions/02/` holds two files: one opening `blurb-any-`, one `blurb-mac-`.
