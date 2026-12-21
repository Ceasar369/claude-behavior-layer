# Taking a drive of teams

`team-drive` Step 1 reads this file, for a team a drive launched, a thinker's row and several teams.

## A team a drive launched

Your first message is `/team-drive take MM`: MM's drive wrote your plan. It moves into your folder, and your lead's drive starts:

```
python3 .claude/tools/drive.py take NN MM
python3 .claude/tools/drive.py take NN plan
```

## A thinker's row

A thinker hands its plan over by `knowledge/0010-playbook/0013-thinking/the-hand-over.md`. Its row sits on its wave's own line, its model and effort its row "Driving teams" in System's chart, `python3 .claude/tools/launch.py chart`:

```
python3 .claude/tools/clarify-page.py row NN <<'EOF'
{"name": "driver", "model": "<its row's model>", "effort": "<its row's effort>", "message": "/team-drive take NN"}
EOF
```

Teams in a row run with no driver: my advisor's seat, 01, holds them, in its own pane. `chain` moves the plan of teams there, `seat` puts each team's plan in its own seat's folder, and `row` puts the first team's row on my advisor's page. It fires that row, as `knowledge/0010-playbook/0011-teams/the-stages.md` rules under "An agreed plan starts by itself":

```
python3 .claude/tools/drive.py chain 01 MM
python3 .claude/tools/drive.py seat 01 SS
python3 .claude/tools/drive.py row 01 SS
python3 .claude/tools/schedule.py fire 01
```

## Several teams, a thinker's

Your first message is `/team-drive take MM`, MM the thinker. The plan of teams and each waiting team's plan move into your folder, and your record names MM:

```
python3 .claude/tools/drive.py take NN MM
python3 .claude/tools/teams.py show NN
```

Your thinker's conversation is the only source of your answers. Read each file in `.claude/state/sessions/MM/handovers/` whole, oldest first, then copy the conversation and read the copy whole: `python3 .claude/tools/transcript.py copy MM --into NN`. Say in one line what you drive: each team, by its seat and name.

Read `knowledge/0010-playbook/0017-walking/walking-protocols/protocol-i-walk-my-app.md` whole. While I walk my app myself, it rules your seat.
