# 17 — Your first night

A plan of missions, driven while you sleep, with nothing waiting on your press or your ruling. Easy tasks, simple research and a browser.

## How a night's drive runs

You plan the drive whole with your team lead, through `/1-team`. Then `/1-team drive plan` hands it to `team-drive`. It runs to its end, answering as you. Only what your hands alone may do waits for you.

Your team lead is one session. It plans the work as stages, A then B. Each stage holds missions, run side by side. Each mission is one session's whole work. One session alone is a plan of one mission. Work across several teams makes your session their thinker. Teams that run together get a `driver` session, each team led by its own team lead. Teams in a row get none: your advisor's seat, 01, holds the row and owns its speed, and each lead's green push launches the next team.

**Preparing, with you.** Your team lead:

- writes every plan, and every mission whole;
- makes each objective a `Run:` line: a command, and what it prints once the work is done;
- keeps out any mission that needs you: thinking, a prototype, discovery, or a walk with you;
- sets each launch's model and effort, never its account: each row shows System's account, for you to change;
- keeps each pause point you name: after a stage, after a mission, or before a team;
- sends its wave of items, so each ruling it can see coming reaches you before the start.

**Running, without you.** Your team lead:

- launches each stage's sessions, with no press;
- waits in the background, and wakes at each one's finish, and once as a mission passes 55 percent of its context;
- answers each session from your rulings;
- takes a ruling of yours the work needs as its own recommendation, carries it, and records it in its `drive-rulings.md`, for your review at the end;
- checks each finish on disk, keeps its work, and stops its session;
- launches each mission once every mission it needs has stopped, checked.

## A night needs every ruling up front

A ruling your words leave open, your team lead takes for you. It waits in `drive-rulings.md` till the drive ends, already carried, then reaches you as a wave. So your `/1-team` line carries everything: the goal, who it is for, when, why, and what each session does when something goes wrong.

Given a bare subject, a team lead plans more than you asked. Mine, in 14, planned discovery, a prototype and two more stages. One line with every ruling cut it to one mission.

In my walks, a session stopped for my answer on a wave of items, a say-back, a thinker's round, a helper's agree, and the doctor's findings. In a drive, your team lead answers these from your rulings, or takes its own recommendation.

**Research and a browser.** Each session has its own hidden browser, Playwright, and Claude Code's own web search and fetch. Both run with nobody watching. Playwright holds no login: a page behind one shows signed out. Your own Chrome, through `/session-chrome`, holds your logins: 15. Sign each site in before you sleep.

## Before you leave

**Keep your Mac awake** (your hands). While your team lead waits in the background, its wait holds your Mac awake, on power alone. The hold lets go once the wait ends. A working session holds it too, then lets go within two minutes of its turn's end. In my walk, each wait took its hold, through macOS's own `caffeinate`.

So keep it on power, lid open. On battery, the wait's hold does nothing.

**Auto mode on.** From Claude Code 2.1.283 it is on by itself: 02. A permission prompt would hold a session until your hand answers it. My walks met none.

**1100 stays up.** If your team lead reaches your limit, 1100 types "Resume the drive." into it at the reset.

**Size a stage to your Mac.** Each open browser holds about half a gigabyte.

## Your first night

**Start your team lead.** A fresh session, at your project's root: `claude`, then:

```
/0-session 10
```

10 is a team lead's seat. Its missions take 11 to 19.

**Give it the goal, with every ruling.** My first night's line:

```
/1-team Plan one stage, A, of two missions, side by side, for a first night's drive. A1, python version: with its Playwright browser, it opens https://www.python.org/downloads/ and reads the newest Python 3 release named there, then runs one web search to confirm it, then writes findings/python.md at this project's root, three lines: the version, the page's address, the search's source. A2, iterm version: the same for iTerm2, from https://iterm2.com/downloads.html, the newest stable release, into findings/iterm2.md. Who: one session each, for me to read in the morning. When: now, tonight. Why: to prove a team runs all night on browser and research alone. My rulings, up front: neither mission needs any answer of mine. A page that will not load: the web search alone is enough, and the file says so. Two sources that disagree: write both, name the newer, and go on. The look is settled: plain Markdown, three lines. No discovery mission, no prototype, no later stage. Each mission writes only its one file: no commit, no push, no server, no band 00. Each is done when `wc -l < findings/python.md`, or `findings/iterm2.md`, prints 3. Once both are checked and stopped, the plan ends.
```

**Read its plan**, in chat and at `http://localhost:1100/p/plan/10`. Answer its wave, if it sends one.

**Start the drive.** Type `/1-team drive plan`. Then leave it.

Your own goals go the same way: one `/1-team` line with every ruling, then `/1-team drive plan`.

One task alone needs no team: `/team-drive itself`, 13.

## What still needs you

Only these wait for you during a drive:

- anything shipped, committed, pushed or deployed;
- anything deleted;
- any money spent;
- any step only your hands can take;
- a guard's refusal;
- a fix that contradicts a ruling of yours;
- each pause point you named, with what finished and where to look. "Resume the drive." goes on.

A session in trouble reaches you too:

- a permission prompt or a dialog, blocking a session;
- a session gone, its process ended with no stop;
- an API error, three times in a row;
- a session failing to launch, three times;
- a failed handover;
- a failed pane arrangement, shown in the launch row's status.

Each reaches you in the team lead's turn. A move asking you something turns the team lead red on 1100.

1100's bell hears a drive standing still: an ask no seat answered, a mission's test run past five minutes, or a drive gone idle. It tells the seat above first, then the drive's owner, and buzzes your phone ten minutes later. It is off while you hold the drive.

Only the session it concerns waits. The rest drive on.

New work outside your goal never stops the drive. Your team lead writes its mission from your rulings, and launches it on System's account, model and effort.

## Your limits

Each mission takes System's account order as it launches. An account past its limit, or signed out, gives way to the order's next. With one account, every session runs on it.

Once an account's 5-hour limit is reached, its sessions wait for the reset. A session capped under an hour waits. A mission capped over an hour goes out again, on the next account.

A handover never moves to another account for a limit.

One login on two Macs shares its limits. Each Mac's 1100 sees the other's use.

## In the morning

- The plan, at `http://localhost:1100/p/plan/10`.
- Your team lead's last turn, under four labels: what waits on you, what it ruled for you, in its wave, what finished, and what stopped. Its move is the first thing waiting on you.
- Each ruling it took for you, in its wave, to agree or change.
- Each mission's report, kept by your team lead: `.claude/state/sessions/10/reports/A1/`, `A2/`, and on.
- The stage's summary: `.claude/state/sessions/10/summaries/A.md`.
- What each mission left, kept at each close: `.claude/state/sessions/10/points/A.md`, when any was left.
- What each mission wrote, where it wrote it: `findings/python.md`, in my walk.

## The night lead

A night with no plan takes `/night-lead`, typed once as you go to sleep. It runs a chain, one session per step, each launched and driven by it:

1. Fix what reads red, at its cause.
2. Push, fixing each red GitHub reads.
3. Your project's own steps after its push. Its skill holds a stand-in row: write yours there.

It builds nothing itself. Nothing waits on you: it answers as you. That one line is your push word for the night.

In the morning, its report sits on its Explanation tab: the chain, what is live, each decision taken for you, what waits on you, and what stays unproven.

## Unproven here

- `/night-lead`. No walk ran it here.
- This night under today's commands, `/1-team drive plan` and `/0-session 10`. My walk ran older ones.
- A whole night. My first night ran twelve minutes. No walk has run a drive longer.
- A ruling taken for you, and its wave in the morning. No walk tested it.
- The wait's hold keeping a Mac awake on power. My test ran on battery, where it does nothing.
- A limit reached mid-drive, and a Mac asleep at its reset. Nothing reached a limit.
- Every line of "Your limits". They come from my code: nothing capped while my walks ran.
- Playwright's first run on a Mac that never ran it. Mine already held its browser.
- `/session-chrome` in a drive. My walk used Playwright alone.
- A drive across several accounts, or several teams. My drive ran on one account, as one team.
- A pause point, and a failed arrangement. No walk tested them.

## Check

The morning after your first night:

- Your team lead's last turn lists what finished, and nothing waits on you but its stop.
- `.claude/state/sessions/10/drive.json` reads `"state": "ended"`.
- `findings/python.md` and `findings/iterm2.md` each hold three lines.
