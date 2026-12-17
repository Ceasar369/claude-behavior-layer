# 21 — Walks

One part of your app, walked and judged by one session.

## What it does

You name one part: a screen, a docs page, or a flow across screens. The session you ask walks it itself, in its own hidden Playwright browser, on its own login. It judges what it sees, then brings you every finding.

It writes no script, no checklist and no mark. Its pictures sit on its Screenshots tab. Its findings sit in its wave.

My rules for it sit in `knowledge/0010-playbook/0017-walking/`, its protocol `protocol-i-walk-my-app.md`.

## What it needs

- Your app running on your Mac, at an address the session can open.
- Playwright, each session's own browser, from my `.mcp.json`: 03.
- One file per console in `walks/`, outside the vault.

A console's file says where it runs, where its code sits, how a session makes its own login, and where a code, a link or a device comes from.

## Your first walk

In any session, ask it in words:

```
walk the sign-in page
```

The session finds the part in your code: each screen's route, its words, and each server rule its presses reach. It reads your screen rules, and each docs page naming the part.

Then it uses every press, field and state once. It asks each screen seven angles, like empty, a wrong shape, and twice. A docs page takes its own four. It holds each screen against each line of your rules.

It saves a picture of each screen, and of each finding.

It answers through `clarify-items`: one map of what it used, then one item per finding. Add a question to lead with it: `walk the sign-in page: does it refuse a wrong code?`

A step only your hands can do is listed as not walked, with why.

## Make it yours

A whole console is a team's work: one walk per mission. A second view is `thinker-second-opinion`'s, when you ask.

## Unproven here

- All of it, in a fresh project. No walk tested it there.
- A walk asked in words. My walks ran through a skill that stays in my own project.

## Check

- Its wave holds one map item, and one item per finding.
- Its Screenshots tab shows a picture of each screen it walked.
