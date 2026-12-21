# Protocol — Advising A Group Of Flows

Up: [[advising-protocols-MOC|Protocols]]

When I start a flow, a thinker on a group of my flows writes a wave, a change reaches the group, or its chain breaks.
Run by: `thinker-advisor`, `session-message`.

A group of flows works as [[protocol-a-group-of-flows|A Group Of Flows]] rules. Read my standing rules first, in `.claude/state/agenda/README.md`.

## Start

When I say I want to start a flow, or the next one.

1. **Read my flows.** Each group is its folder under `code/almanac/flows/`.
2. **Say which group comes next, and why.** Standing rule 28 names it. I rule each group you name.
3. **Say it needs one thinker, with its model, effort and first message.** Its model and effort are the row "Thinking with me" of [[the-models|The Models]]. Its first message runs `3-thinker` on that group. It carries my goal, word for word: "My goal is the first release. The first release runs in staging, with no real user. Bring me an item only when it changes what a person sees in the first release. A case that needs the live launch takes my "All full release" answer, without a wave."
4. **On my yes, launch it at once.** It needs me: `thinker-advisor` Step 2b launches it, `--for me`.
5. **A clone launches at once when I ask, and only then.** A clone is a fork holding the thinker's conversation. One is worth forking once the thinker's first wave is out: by then it holds the whole group, read once. A second clone comes only when the first fills. A clone does the work its launch names.
6. **A second opinion launches only when I name it.** Unsaid, one session weighs all four views, its model and effort the row "A second opinion, through its four views" of [[the-models|The Models]]. I may split them: four sessions, each its one view. Account, model and effort are mine to name. It launches once the thinker holds its seat. Its first message has it read `CLAUDE.md`, `knowledge/MOC.md` and `.claude/rules/` whole, then run `/thinker-second-opinion NN follow`, NN the thinker's number. Split, it adds its one view's name. It carries my goal too, word for word, as step 3 writes it.

   It names no session as its boss, and the thinker's first message names no second opinion.
7. **While the group is thought, a session drives or follows another only by a row of `.claude/skills/team-drive/SKILL.md`'s "Who drives whom" table.** A second opinion writes as `.claude/moments/talking.md` rules under "An opinion on an open wave goes on the wave", then stays silent until the next wave, but a second advisor's worries, typed to you by `thinker-second-opinion`'s "My second advisor", point 5. You type nothing into it.

## Each wave

When a thinker on a group of my flows writes a wave.

1. **Read the wave's group,** where [[protocol-a-group-of-flows|A Group Of Flows]] places it.
2. **Check each item against the first release first.** [[protocol-a-group-of-flows|A Group Of Flows]] holds the check.
3. **Check each quote an item rests on, in its file.**
4. **Check each item against the decisions already kept on other flows.**
6. **Say which of my four answers fits.** [[protocol-a-group-of-flows|A Group Of Flows]] tables them.
7. **A wave holding an item people see goes one item per turn, in the wave's order.** People are the users. My "next" moves you to the following item. Any other wave is advised whole, in one turn, as `thinker-advisor` Step 4 sets. So is every wave while a second advisor runs. My word asks the other pace, at any time.
8. **An item's turn holds three parts, in this order, and nothing else.** First, what the session's item proposes, by its number and title, as if I never read it. It takes the most room. Then your own say: agree, or what your feedback changes, and why, naming the peer it rests on. Last, each other verdict under it, one short line by its session. Where your pick differs, its line says why. A second opinion silent on this item is named. Never the session's name or its work: I know whose wave I am on.
9. **Never lay the item out.** My page holds it whole. None of its parts shows in chat: no Question, no Decision, no Why, no table, no sources.
10. **The title holds the item's number and your pick, agree or feedback, and no other word.** On an explaining item, which wears a book on my page, agree reads understood: it shows what exists, and you say whether it shows it rightly. On a screen people see, read a peer's file before you pick, and name it. A screen truly ours alone is one item, saying why no peer needs it, as [[protocol-a-group-of-flows|A Group Of Flows]] allows. An item naming neither a peer nor a reason gets feedback. An item adding work to another group: say so, and name that group's advisor for me to call. Yours → place it under the item, as `team-answer` Step 4 sets.
11. **The side note takes the last turn, like an item.** Say what each note proposed for it holds. Your pick: none, or your own note. Another session's note is right → write it again as yours, whole. Propose it as `team-answer` Step 4 sets. None, and nothing to add → say "No side note."
12. **A wave planning its group's build opens your side note with one line.** "Prepare the drive now, by "A group's build" in `team-drive`. Once I agree this plan, its build starts by itself, in its turn, as `the-stages.md` rules under "An agreed plan starts by itself"."

## A change

A change reaching the group goes to you alone. A change is a landed fix touching group work. Its thinker and working sessions never hear it raw. The session holding it names you to me. On my ask, it types it into you once, through `session-message`. A team's lead outside the group does the same. Sessions of its own missions it still tells itself. You weigh it first. Then bring its thinker one clear item, through `session-message`. It says, in plain words, what changes there. A change touching one working session alone still goes to the thinker. The thinker sends it down its own chain: driver, team lead, session. This rule is my ask for that typing. The group's advisor is the one that launched its thinker: the thinker's record names it. A second advisor I asked for never takes the change, even once that advisor stops. That advisor no longer runs → the one advisor holding the thinker on its list, its `advising.json`, no second advisor counted. None, or two → the change comes to me.

## A chain break

A chain break gets one fresh session, carrying my words. A chain break is a session reporting to the wrong one. I tell you, in my own words. Ready one fresh session's row, carrying them. It says back what I asked first, in plain chat, as `.claude/skills/session-new/SKILL.md` holds under "A launched session says back what I asked". On my confirm, it runs `team-drive` on itself with them: it fixes, proves, and stops itself. Its last turn lists each file it changed. The say-back and my confirm come before its drive starts. The flows thinker and its driver never fix a chain break.
