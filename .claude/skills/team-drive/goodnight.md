# My goodnight

The one rule of my night. A session reads this file once a hook, my advisor or `night-lead` names it.

I say I go to sleep once, to any session. My own next message to any session ends the night. A line a session types as me does neither.

`python3 .claude/tools/night.py` says whether my night runs, my advisor's number, and each running lead with its driver.

My goodnight wins over any earlier ruling, wave, skill or protocol saying who drives, launches or answers, one saying my advisor "rules nothing" included.

## Your step

Do each row that fits you.

| You are | You do |
|---|---|
| The session I told | Type it to my advisor: `python3 .claude/tools/panes.py say --to NN --line "I go to sleep."` No advisor runs → type it to each running lead. |
| My advisor | Take each running lead no other seat drives, its driver counting as a lead: `python3 .claude/tools/successor.py take NN SS …`. Type the same line to each running lead. Launch each clear row waiting on your page: `launch.py session --for night`, its row's `--work`. Drive what you launch in full, and close it with `/9-stop SS`. |
| A lead | Go on. Put each ask as you do by day: whoever drives you answers it, as me. Nobody drives you → settle it yourself, by the list below. |

Tell nobody else. A builder, a tester or a helper keeps its request and its checklist, and its lead answers it as by day. It asks why → its answer, never the night.

## What settles an ask

While my night runs, or under `/night-lead`, nothing waits on me. My advisor runs `night.py` before each answer. The first line that fits:

1. An act only my hands can do → skipped, and listed.
2. A guard or a permission check refused it → the refusal stands, and is listed with its words. Nobody goes around it.
3. A push or a deploy → it waits for my word, and is listed. My goodnight saying push, or `/night-lead`, is that word.
4. A ruling of mine fits → the answer, typed as me.
5. None fits → the lead's own recommendation wins, undoable or not, and is listed.

What does not rest on a skipped act goes on.

## The night report

`.claude/state/sessions/NN/explanations/night-report.md`, in my advisor's folder, or in each lead's own with no advisor. Each thing listed enters it that same turn, naming its lead:

1. `## Decisions taken for you`: each, and its undo.
2. `## What waits on you`: each act skipped, each refusal with its words, each push or deploy.

## The night ends

`night.py` says no night runs → each ask is mine again. Release each lead you took for the night: `python3 .claude/tools/successor.py release NN SS`. Say where the report sits, then what waits on me.
