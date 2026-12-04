# Protocol — Starting A Group Of Flows

Up: [[advising-protocols-MOC|Protocols]]

When I say I want to start a flow, or the next one.

A group of flows works for the first release alone.

## The steps, in order

1. **Read my standing rules first, then my agenda.** `.claude/state/agenda/README.md` holds the rules. `python3 .claude/tools/agenda.py list` shows each flow, its group and its state.
2. **Say which group comes next, and why.** Standing rule 28 names it: the first group, in my order, whose needs are all ruled. Rule 5 orders the groups: by what rests on what. I rule each group you name.
3. **Check that the group can be thought.** `python3 .claude/tools/agenda.py groups` shows each group's mark. Each group it rests on reads ruled. A build never holds a thinker. One fails → say which, and ready nothing.
4. **Say it needs one thinker, with its model, effort and first message.** Its model and effort are the row "Thinking with me" of [[the-models|The Models]]. Its first message runs `3-thinker` on that group, in my voice. It carries my goal, word for word: "My goal is the first release. The first release runs in staging, with no real user. Bring me an item only when it changes what a person sees in the first release. A case that needs the live launch takes my "All Phase 2" answer, without a wave."
5. **On my yes, launch it at once.** It needs me: `my-advisor` Step 2b launches it, `--for me`, and confirms its say-back.
6. **A clone's row is readied only when I ask.** A clone is a fork holding the thinker's conversation. One is worth forking once the thinker's first wave is out: by then it holds the whole group, read once. A second clone comes only when the first fills. A clone gives me its opinion on its thinker, and nothing else.
7. **A second opinion's row is readied only when I name it.** Every second opinion weighs four views, as `.claude/skills/second-opinion/SKILL.md` Step 3b names them. Unsaid, one session weighs all four, its model and effort the row "A second opinion, through its four views" of [[the-models|The Models]]. I may split them: four sessions, each its one view. Account, model and effort are mine to name. Its row is readied once the thinker holds its seat. Its first message has it read `CLAUDE.md`, `knowledge/MOC.md` and `.claude/rules/` whole, then run `/second-opinion NN follow`, NN the thinker's number. Split, it adds its one view's name. It carries my goal too, word for word, as step 4 writes it.

   It names no session as its boss, and the thinker's first message names no second opinion.
8. **While the group is thought, a session drives or follows another only by a row of `.claude/skills/session-control/SKILL.md`'s "Who uses it" table.** A second opinion writes its opinions under each new wave's items, then stays silent until the next wave. You type nothing into it.
9. **A change reaching the group goes to you alone.** A change is a landed fix touching group work. Its thinker and working sessions never hear it raw. The session holding it names you to me. On my ask, it types it into you once, through `message`. A team's lead outside the group does the same. Sessions of its own missions it still tells itself. You weigh it first. Then bring its thinker one clear item, through `message`. It says, in plain words, what changes there. A change touching one working session alone still goes to the thinker. The thinker sends it down its own chain: driver, team lead, session. This rule is my ask for that typing. The group's advisor is the one that launched its thinker: the thinker's record names it. A second advisor I asked for never takes the change, even once that advisor stops. That advisor no longer runs → the one advisor holding the thinker on its list, its `advising.json`, no second advisor counted. None, or two → the change comes to me.
10. **A chain break gets one fresh session, carrying my words.** A chain break is a session reporting to the wrong one. I tell you, in my own words. Ready one fresh session's row, carrying them. It says my words back first, in plain chat, as `.claude/skills/another-session/SKILL.md` holds under "A launched session says my words back". On my confirm, it runs `self-drive` with them: it fixes, proves, and stops itself. Its last turn lists each file it changed. The say-back and my confirm come before `self-drive` starts: once started, a question of mine turns it off for good. The flows thinker and its driver never fix a chain break.
11. **Never think a flow in a thinker's place.**
