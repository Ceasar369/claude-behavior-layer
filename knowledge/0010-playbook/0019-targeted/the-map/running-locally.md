# Running Locally

Up: [[the-map-MOC|The Map]]

How a port is derived, and how a session reaches another layer.

## A port is derived, never chosen

Every port is four digits, before the shift. Three things make it.

```
<folder><role><session>
```

Nothing is registered. No two sessions collide.

## The shift

While `.claude/state/ports/shift.json` holds a shift, these ports add it: `1100`, `1400`, each session's derived ports, and every port band 00's command names.

It keeps this project clear of another project's ports on the same Mac.

`/00-sessions-dashboard flip` sets it, and clears it.

A project can fix its shift in `.claude/project.json`. `flip` then refuses.

A server started before a flip keeps the port it bound.

## Each server folder holds one first digit

Each folder under `code/` that runs a server holds one first digit.

> **Stand-in.** This project's digits: each one, its folder, and what it is.

No tool turns a digit into a vault folder.

Digit `0` is unassigned.

## The role digit

| Digit | Role |
|---|---|
| `1` | Backend |
| `2` | Frontend |

Digit `0` is never a role. Nothing binds it.

> **Stand-in.** Any folder taking site digits in place of roles.

## The session digits

A session is two digits, `01` through `99`.

`/0-session` gives a session its digits. Without it, a session holds no ports.

`.claude/lib/launch.py` decides which seat a launch takes: my advisor's `01`, my behaviour lead's `02`, a team lead's ten, a mission's, or a side number.

> **Stand-in.** A session's port, from this project's digits.

## Band 00 is what `/00-sessions-dashboard` brings up

`/00-sessions-dashboard` starts every server `.claude/project.json` names, on band 00.

It runs the command `.claude/project.json` names, so I never type it.

Band 00 belongs to no session. It is mine, to look at what exists.

Every band runs the same commands, so a name matches every band's servers.

## Reaching another layer

A session's backend reaches every other layer on band 00.

> **Stand-in.** One backend's port, and the band-00 address it calls.

Every reach address comes from the environment.

The code never changes. Only the environment does.

## The behaviour band

Digit `1` holds band `00`, the almanac on `1500` included, and each session's copy of a band-00 server.

`1100` is the one page server, `00-sessions-dashboard`'s. It draws every session's pages itself.

## Blocked ports

Browsers, AirPlay and adb hold `4045`, `5000`, `5037`, `5060`, `5061`, `6000`, `7000`.

Each has `0` as its second digit. No derived port does.

## The database

> **Stand-in.** This project's database, when it has one: its port, and what writes to it.

## A port that answers is somebody working

Something already answering means another session has it.
