# 21 — Walks

A walk of your app: one file, followed step by step by a walker you build.

## What it is

A walk is one file of `code/almanac/walks/`. It names each account, window, field and button, in order, as one person would use your app.

A walker is a skill of your own. It follows the file whole, alone, part after part. It takes a picture of each part, and lists everything it finds wrong. You read them after.

My layer brings the rules, and no walker: mine stays in my own project. The rules sit in `knowledge/0010-playbook/0017-walking/walking-protocols/protocol-i-walk-my-app.md`. They name a few things of my own project. Keep what fits yours.

## What it needs

- Your app running on your Mac, at an address the session can open.
- Playwright, each session's own hidden browser, from my `.mcp.json`: 03.
- A login the walker may use, on your own test data.

## Your first walk

**Write it.** In session 02, with your own page and steps in place of mine:

```
Write my first walk, code/almanac/walks/sign-in.md: a new person opens http://localhost:3000, signs up, signs out, then signs in. Read my code for each page, field and button, and name each one in order, with what the screen shows after it.
```

**Build your walker.** 18 shows how a skill is written:

```
/behaviour-skill when I type /walk and a walk's name, the session follows that file of code/almanac/walks/ in its own hidden browser, part after part, saves a picture of each part in its session's folder, and lists everything that differs from the file or looks wrong. It fixes nothing. It takes no leading digit.
```

**Walk.** In a session started after it:

```
/walk sign-in
```

Read its list. Fix what is worth fixing, then walk again, whole, until it is clean.

## Make it yours

Two stand-ins name your walker, so a team's missions use it: `protocol-a-screen-check.md` and `protocol-a-screens-mission.md`. 20 lists both.

## Unproven here

- All of it, in a fresh project. My walks ran through my own walker.

## Check

- `code/almanac/walks/sign-in.md` exists.
- The walker's list names each part of the file, and its pictures sit in its session's folder.
