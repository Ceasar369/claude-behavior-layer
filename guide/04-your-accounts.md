# 04 — Your accounts

Your own accounts, joined to my layer: Claude's first, other companies' if you have them. Do this before any step launches a second session.

My layer prefers Claude. Other companies' accounts are extra seats beside it.

## What a Claude account is

An account is one Claude login, kept in one folder on your Mac. Its number, 1 to 9, is the name my layer gives it.

You choose how many you use, which number goes to which login, and each one's folder. The list pairs them; the folder's name never has to match the number.

My layer launches each session on one of them. `~/.claude-accounts.json` names them for it: one file per Mac, for every project. With no file, there is one account, 1, in `~/.claude`.

## One account

Nothing more is needed. Documents 02 and 03 did it all.

Your status line opens `[1]`, your account's number. To show your name and plan instead, write `~/.claude-accounts.json`. Type this line, with your name in place of `<your name>`, and your plan, like `20x`:

```
printf '%s\n' '{"accounts": {"1": {"folder": "~/.claude", "plan": "20x", "name": "<your name>"}}}' > ~/.claude-accounts.json
```

Its name starts with a dot, so Finder hides it. `cat ~/.claude-accounts.json` shows it.

The status line then opens with your name. 1100's System page shows your plan after `/00-sessions-dashboard restart`: 1100 reads the list once, as it starts.

## Each extra account: four acts

Account 2, in `~/.claude-work`, is the example. Each one after it is the same, with its own number and its own new, empty folder.

**1. Its login, in its own folder** (your hands). In iTerm2, type:

```
CLAUDE_CONFIG_DIR=~/.claude-work claude
```

The first time, it shows "Welcome to Claude Code", then a choice of text style, then its login. Log in with that account. Then type `/exit`.

Never move or rename that folder after its login. Claude Code keys the login's Keychain entry to the folder's path. A folder moved onto another's old path opens that other login.

Never start account 1 with `CLAUDE_CONFIG_DIR=~/.claude`. Claude Code would then read another file, `~/.claude/.claude.json`, with a trust list of its own. Account 1 starts with plain `claude`.

**2. Its zero-turn mod** (your hands). Outside Claude Code, in an iTerm2 terminal at your project's root, type each line:

```
CLAUDE_CONFIG_DIR=~/.claude-work claude plugin marketplace add --scope local ./.claude/mods
CLAUDE_CONFIG_DIR=~/.claude-work claude plugin install --scope local zero-turn@layer-mods
```

Use each account's own folder for it. The marketplace points to this project's `.claude/mods` folder: keep it in place. New sessions load the mod after installation.

**3. Its trust, in each project** (your hands). In your project's folder, type the same line:

```
CLAUDE_CONFIG_DIR=~/.claude-work claude
```

The trust dialog of 03 shows again, though account 1 trusts the project. Each account keeps its own trust list. Press Down, then Return. Then type `/exit`.

Skipped, every launch on that account stops at the dialog, and never claims its number. After 90 seconds, the launch page says: "failed: 05 never claimed its number."

**4. Its line in the list.** Write both accounts into `~/.claude-accounts.json`. This line replaces the whole file, the one-account line included:

```
printf '%s\n' '{"accounts": {"1": {"folder": "~/.claude", "plan": "20x", "name": "<your name>"}, "2": {"folder": "~/.claude-work", "plan": "20x", "name": "<its name>"}}}' > ~/.claude-accounts.json
```

A number is one digit, 1 to 9. A folder starts with `~` or `/`. Two accounts never share a folder.

Skipped, my layer never uses that account. A session you start on it by hand reads `[?]`, and my layer never sees it run.

## Then, on 1100

Type `/00-sessions-dashboard restart`. Each account then shows on 1100: a pill on the launch and handover pages, `claude-1`, and a card on System, at `http://localhost:1100/system`.

On System, set an order: type `1 2` in its order box, then Save. Each launch naming no account takes the next turn. With no order, every launch takes account 1.

The box shows `1` in grey. It is only an example. A number your list lacks turns red.

Three accounts take an order such as `3 2 1 3 2`. Each account's share of the turns is its share of the launches.

## Auto mode, on each account

From Claude Code 2.1.283, nothing to set: 02.

## Chrome, with several accounts

Nothing to set. A session on any account drives your Chrome, through the Playwright Extension: 15.

## Codex accounts

`~/.codex-accounts.json` lists your Codex accounts, one file per Mac. Each holds a number and its Codex folder:

```
{"accounts": {"1": {"folder": "~/.codex"}}}
```

With no file, my layer offers no Codex account. Each listed one shows on 1100's launch page as a pill, `codex-1`, with what its week has left when 1100 can read it.

## Gemini accounts

`~/.gemini-accounts.json` lists your Gemini accounts, the same way:

```
{"accounts": {"1": {"folder": "<its folder>"}}}
```

With no file, my layer offers no Gemini account. Each listed one shows on the launch page as a pill, `gemini-1`.

## Retiring an account

1. Take its line out of `~/.claude-accounts.json`, then type `/00-sessions-dashboard restart`. Its card and pills leave 1100.
2. Leave its folder where it is. Never move or rename it, nor give its path to another account: its path still opens its login.
3. Archive or delete the folder only once no session runs on it. For a folder `~/.claude-old`, this line then prints `0`:

```
ps -Eww -o command | grep "CLAUDE_CONFIG_DIR=$HOME/.claude-old" | grep -vc grep
```

What still names the retired number is passed over:

- Its turns stay in each project's order, skipped, so a list mended later finds the order whole.
- A handover that saved it takes the order's next account instead.
- A launch row naming it is refused: "Row 1: account 5 is not on this Mac's list."
- Its `limits-N.json` is no longer written, nor shown on System.

## Renumbering an account

A number is only the list's name for a folder. To renumber, change the number in the list, never the folder. Then restart 1100.

Each project's saved state names accounts by number. Change each from the old number to the new one, in every project:

| File | What names the number |
|---|---|
| `.claude/state/accounts/order.json` | each turn in `order` |
| `.claude/state/accounts/pins.json` | each key |
| `.claude/state/finish/limits-N.json` | the file's name: account 5 renumbered 3 renames `limits-5.json` to `limits-3.json` |
| `.claude/state/sessions/NN/record.json` | `account` |
| `.claude/state/sessions/NN/resume.json` | `account`, kept for a handover |
| `.claude/state/sessions/NN/launch.json`, `stages.json` | each row's `account` |

A number moved onto one the list just retired takes that number's old files. Set the old ones aside first: a retired account's `limits-3.json` would show as the new account 3's until its first read.

A session already running keeps its folder. Its records name the old number until it stops.

## Unproven here

- Logging an account in, and `/exit` after it. My walk logged nothing in.
- Installing the zero-turn mod on an extra account. No walk tested it.
- Yes at the trust dialog on a second account. My walk only saw the dialog show.
- A launch failing on an account that never trusted the project. The 90 seconds come from my code.
- Typing the order, and pressing Save. My walk set it through the same code.
- 1100's restart showing a new account. My walk drew it on a fresh copy of 1100.
- Moving Chrome to another account.
- Writing the list with these lines.
- Retiring and renumbering by these steps. No walk did either.
- Codex's and Gemini's lists, and their pills. Read from my code; no walk wrote one.
- How a Codex or Gemini account logs in, and which folder Gemini's needs. No walk did it.
- What a Codex or Gemini account has left, on 1100. It needs a usage reader no walk set up.

## Check

- 1100's System page shows one card per Claude account in your list.
- Its launch page, behind Launch under the utilities button, shows one pill per account, of every company you listed.
- On each extra Claude account, `CLAUDE_CONFIG_DIR=~/.claude-work claude` at your project's root opens with no trust dialog. Type `/exit`.

Opening the launch page the first time installs iTerm2's Python package into `.claude/state/iterm/venv`: 20 MB, over the network, once per project. The page reads, splits and rearranges your panes through it. It needs version 1.14 or newer.
