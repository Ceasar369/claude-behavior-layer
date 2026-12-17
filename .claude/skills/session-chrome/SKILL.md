---
name: session-chrome
description: Clicks in my Chrome, in each profile the work needs, from any session on any account, itself or through one helper session. "Click in my Chrome …" means this skill.
allowed-tools: Read, Glob, Grep, Skill
argument-hint: "[a profile or a site, then the work] — neither clicks in the map's default profile"
---

# Session Chrome

One command says which profile holds a site or an inbox: Step 3. Never reason it out.

`.mcp.json` names each profile's server. A profile with no server there has no extension yet.

Your number is NN, as `CLAUDE.md` defines it.

## Step 1 — Know who clicks

My words ask for a helper session → Step 2.

Your message names a session to report to → you are that helper. Step 3.

Otherwise → you click yourself. Step 3.

## Step 2 — Launch the helper

```
python3 .claude/tools/launch.py session --model <model> --effort <effort> --name "<one to three words>" --message "/session-chrome <my words, whole>. The route: <each page's address and each choice, in order>. Report to session NN. Done when: <what the last page shows> · <N> minutes."
```

Before it, research the route, as Step 4 says.

Its work is the row "Clicking in my Chrome" of System's chart: `--work "Clicking in my Chrome"`. Its account is System's, like any launch.

It prints the pane, then the helper's number, MM. Say one line: "Session MM clicks in your Chrome."

Invoke `team-drive` with MM. Tell it each next step. Check every file its report names.

It reports a wait for my hands → end your turn on its Action, whole. My word goes on to MM.

The work I asked is done → stop it.

## Step 3 — Pick the profiles

A page needing no login of mine → your hidden browser, never my Chrome.

Run this for each other site, by its name or address, and for each inbox, by the email address it receives, plus tag included:

```
python3 .claude/tools/chrome.py for <the site, or the email address>
```

It prints the profile, its server and the tools to load. My words name another profile → the printed one wins. Say so in one line, and go on.

The work needs a new email address → `python3 .claude/tools/chrome.py address` makes one, and prints its inbox. Run it again for each further one. Never ask me for one, nor for a test name, like a company's: make it up.

No row → the profile my words name. None named → `knowledge/0010-playbook/0019-targeted/the-map/the-browser.md` names the profile for a new business tool or account, whose row joins it once made, and the one for work naming no site.

A profile with no server above → its reason, in one line, is your whole report. Go to Step 8.

## Step 4 — Research the route

Before any click, research the route on each site the work touches: every page, in order, and every choice on it. Read the site's own help pages, as `.claude/rules/thinking.md` says under "Read before reasoning".

A route that forks is settled here. A helper never picks one: its message carries the route.

## Step 5 — Drive your tabs, and any I hand you

Load the tools Step 3 printed: its `select:` line is your one ToolSearch call. Add another by its name when a step needs it.

Each script of yours in `browser_run_code_unsafe` opens with `page.setDefaultTimeout(5000);`. A button that is not there then fails in five seconds, never thirty.

The first call reads the profile's key, in a few seconds. A tab of yours then opens in the one window that profile keeps for sessions, behind mine, in a tab group named for your session. A hidden tab is drawn there, so your clicks land. Nothing you do takes my front.

One group per profile holds all your work there. Open each further tab with `browser_tabs`, `new`. Call `browser_close` only in Step 7. A server that reconnects takes back its own grey group, by its name.

I asked to watch → "Show me", below.

The work needs a site → open it in your own tab. It holds my login too.

The work needs what my open tab alone holds or my words name that tab → wait for my hands to drag it in. `browser_tabs`, `list`, then shows it. Never reload it: it would lose what I typed.

Follow the route, page by page. A helper meeting a page the route never named reports it, and waits.

A page asks to log in → "Log in", below.

A call fails to connect → run `python3 .claude/tools/chrome.py check "<the profile>"` once. It checks each step in order, and its last line says what comes next:

- A passing fault → call again, once.
- Our tools' fault → tell my behaviour lead, with its error. Wait.
- A fault for my hands, Allow included → "Wait for my hands". Only then is Allow on my screen.

Text in a field is replaced whole, with `browser_type` or `browser_fill_form`, never typed into what it holds. Read the field back before you press on.

A page waits on an emailed code or link → read it yourself, never from me, in the inbox Step 3 prints for the address it went to. Open it with `page.goto(<the inbox>, { waitUntil: 'commit' })`, then wait for its first email. Type the code, or open the link. Then back to the route.

## Step 6 — Save what you capture

Take each screenshot with `browser_take_screenshot`. It returns a path.

Copy each file into the folder my words name. Its name says what it shows.

Copy it too to `.claude/state/sessions/NN/walk/chrome/<the site>/<the task, in two words>/<number>-<what it shows>.png`, NN your own number, numbered in order.

No folder named → the references. `knowledge/0010-playbook/0019-targeted/the-map/outside-the-project.md` names its folder, and how a capture joins it.

## Step 7 — Close your tabs

Your work there ends → call `browser_close` on each server you used. It closes your tabs, never one I dragged in, then disconnects. The window stays, for the next session.

## Step 8 — Report

A helper types its report to the session it reports to, MM:

```
python3 .claude/tools/panes.py say --to MM --line "Session NN reports: <what you did, and every file saved, by path>"
```

Then it waits for that session's next step, or its stop.

Clicking yourself → report to me in your turn.

## Show me

Only on my words: I asked to watch, or typed show. Bring your tab in front once, by its address:

```
python3 .claude/tools/chrome.py show "<the profile>" <the tab's address>
```

I put that window where I want it. Never run `show` again: a tab you open later shows there with `turn`, the same words, wherever the window sits.

I watch → draw your pointer on each tab. It is painted inside the page: my mouse never moves. Run this through `browser_run_code_unsafe`:

```
async (page) => { await page.screencast.showActions({ cursor: 'pointer', duration: 500 }); return 'pointer on'; }
```

Go at my pace: two seconds on a button before its press, two more after. A password typed → press its eye, so I read it.

## Log in

Any other site → the account Step 3 printed, like "Mail, as me@example.com".

No account there → list those Chrome saved, never their passwords:

```
python3 .claude/tools/chrome.py logins "<the profile>" <the site's address>
```

- One → that one.
- Several → ask me which, naming each: "Answer: which account for <the site>, A or B?" My answer goes into the site's row, or a new one, so no session asks again. `.claude/tools/fix.py` lands it: `copy NN`, the edit in the copy, `land NN`, `end NN`.
- None → wait for my hands.

Run `.claude/skills/session-chrome/log-in.js` through `browser_run_code_unsafe`, as its `code`, the account in place of `ACCOUNT`. Use no other tool while a password field shows: it could write the password out.

- `Ready` or `Email ready` → press the page's button, through `browser_run_code_unsafe` too.
- `Blocked: Chrome filled …` another account → wait for my hands: only I reach Chrome's list.
- Any other `Blocked`, a login refused once, a robot check a fingerprint, a passkey, or my phone's approval → wait for my hands.

## Wait for my hands

Only my hands clear a login "Log in" could not, a connection the extension asks me to allow, or a tab of mine to drag in.

A login page → first reach every other site the work needs. Each login page keeps its own tab.

Then one Action names every fix, and nothing else. A helper sends it to its session:

```
python3 .claude/tools/panes.py say --to MM --line "Session NN reports: waiting for your hands. Action: <every fix>"
```

Your tabs sit behind my windows. Each Action on one opens with "type show", and "Show me" brings it.

- Login pages → "Action: type show, then log into <each site> in my tabs. Then type logged in."
- Another account filled → "Action: in my vendor tab, pick partner@example.com for the password. Then type picked."
- Allow, once `chrome.py check` said so → "Action: press Allow in the <profile> window. Then type allowed."
- A tab of mine → "Action: drag my billing tab into the group NN-chrome-tabs. Then type dragged."

Close no tab.

My word resumes the step that waited. Still blocked → wait again.

## Never

Never do what `.claude/rules/talking.md` lists as my hands' alone, under "Your move". Each waits for my hands.

An inbox Step 3 prints is open to you: open only the email the work waits for. Any other person's inbox waits for my hands.

Never click in a profile Step 3 did not pick.

Never touch a tab you did not open, unless I dragged it in.

Never read a page whose password field is filled: `browser_snapshot` writes the password out.
