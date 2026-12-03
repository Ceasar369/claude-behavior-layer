#!/usr/bin/env python3
"""agenda.py — the one door to my agenda's folder, .claude/state/agenda/.

A session writes it only on my word, and only through here. lib/agenda.py
holds its rules: an item's file, its topics, its note's shape, its column,
and the refusals.

  agenda.py list [ITEM ...]         every item, or those named: its column, phase, topics, waits and note
  agenda.py titles                  every item's title and file name, and nothing more
  agenda.py topics                  the topics, in order, each with the items under it
  agenda.py where ITEM              what ITEM waits on, what waits on it, whether it is ready, its phase, topics and Mine
  agenda.py add NAME --topics TOPIC ... [--phase PHASE] --note TEXT [--after ITEM ...] [--before ITEM ...]
                                    a new item I dictate, in its phase when the agenda has phases; each --before
                                    item then waits on it; a plain item is refused when sized small, and when
                                    its phase's Open item would never wait on it
  agenda.py under ITEM TOPIC ...    ITEM's topics, replaced
  agenda.py phase ITEM PHASE        ITEM moves to PHASE, refused while a wait joins it to another
  agenda.py link ITEM PARENT        ITEM now waits on PARENT too
  agenda.py unlink ITEM PARENT      ITEM no longer waits on PARENT
  agenda.py rename ITEM NAME        every item waiting on it follows
  agenda.py note ITEM               its note, replaced by the text on stdin, in the README's shape
  agenda.py down ITEM              dealt with: it comes down, and what waited on it moves up; a flow never does
  agenda.py check                   what a hand edit broke, or that nothing is

A flow is an item whose What opens with Build, added like any other, under its group:

  agenda.py group NAME [--colour C] a new group, last in topics.json
  agenda.py retitle GROUP NAME      GROUP's name, replaced, its place kept; its flows and its marks follow;
                                    refused for a name another group holds, by its name or its code
  agenda.py groups                  each group, in my order: its place, code, name, ruled count, built
                                  count and mark, done, building, ruled, now, next or later
  agenda.py order GROUP ...         topics.json's groups, set in this order, each named once
  agenda.py now GROUP [--by NN]     the group a thinker starts, or its one flow, marked now, two at most;
                                    --by writes thinks.json in session NN's folder, so its waves'
                                    ruling items each need their phase1 (clarify-page.py's);
                                    its last flow ruled lifts the mark; refused while a group it rests on
                                    is not ruled, for a second while topics.json's "second" group is not
                                    ruled, and while an earlier group is free, each named
  agenda.py now GROUP --off         its now mark lifted before its last flow is ruled, as a mark set
                                    while no thinker holds it; refused while it is not marked now
  agenda.py build GROUP            the group whose build starts, marked building, by the session starting
                                    its drive; its last flow built lifts the mark; refused unless it is ruled,
                                    while another group reads Building, while it is held by a question
                                    raised from another group, and while an earlier group waits in turn,
                                    each named
  agenda.py card ITEM               a flow's card, or a phase's Verify item's, replaced by stdin's text
  agenda.py fact FLOW LINE --source SOURCE
                                    one fact line of FLOW's card, named by its label, as "Tests", replaced by
                                    stdin's one line, its source kept at its end; on a flow open, ruled or
                                    built; never a rule, which changes only through a reopening
  agenda.py fact FLOW "Rule N" --file OLD --source SOURCE
                                    the file OLD inside rule N's Test line, renamed to stdin's one line, every
                                    other word kept; never its sentence, nor its Passing line
  agenda.py show GROUP              each flow, with its state, its open questions, each beside the step it
                                    waits on, its ended questions, its rules and its places' verdicts; a
                                    GROUP may be one flow, as a group of one; never refused for a build
  agenda.py closing GROUP [--into NN]
                                    the group's closing page, any day, as markdown: what waits on me, then
                                    each flow's state, rules, ended questions and places; --into writes it
                                    into session NN's Explanation tab
  agenda.py ask FLOW --from FLOW [--blocks]
                                    a question on stdin joins FLOW, raised reviewing the other
  agenda.py rephrase FLOW QUESTION --source SOURCE
                                    QUESTION's text, replaced by stdin's, its source kept under it; its number,
                                    state, date and raising flow kept; a built flow's too
  agenda.py answer FLOW QUESTION --source SOURCE
                                    the rule on stdin answers it, from a turn or a wave item, as 01:64;
                                    it reads proposed
  agenda.py end FLOW QUESTION --source SOURCE
                                    an open question ends, its ending on stdin kept under it, with its
                                    source; on a flow open, ruled or built; no rule, place or state changes
  agenda.py until FLOW QUESTION --source SOURCE
                                    the step an open question waits on, one line on stdin, kept under it,
                                    with its source; on a flow open, ruled or built
  agenda.py agree FLOW RULE         a proposed rule reads ruled, only after my yes
  agenda.py reword FLOW RULE --source SOURCE
                                    a proposed rule's text, replaced by stdin's, and its source; its number
                                    and question kept; it still reads proposed
  agenda.py unagree FLOW RULE --source SOURCE
                                    only on my word: a ruled rule reads proposed again, where I said it and
                                    my reason, on stdin, kept on it
  agenda.py standing N --source SOURCE
                                    the README's standing rule N, replaced by stdin's one line, SOURCE in
                                    its brackets
  agenda.py ruled FLOW              open → ruled
  agenda.py built FLOW              each rule's test and passing line on stdin, as "Rule 1", "Test: …",
                                    "Passing: …", and one line per place of its card, as "Place: Code ·
                                    right", "· none" or "· fixed · what it does now"; ruled → built;
                                    refused while an open question holds no step from until; its old
                                    name, locked, still works until M1's build ends
  agenda.py reopen FLOW --by FLOW   its reason on stdin, then one line per other flow of its group, as
                                    "FLOW · touched · why" or "FLOW · untouched · why"; back to open, each
                                    touched flow with it; refused while a flow of its group lacks its line;
                                    --by names the flow that caused it, or a set in my references, as
                                    outside-documents/its-folder
  agenda.py later FLOW --topics TOPIC ... [--by SET]
                                    one line on stdin, a Phase 2 item's What, kept on FLOW and added; a
                                    built flow takes one only --by a set in my references, and stays built
  agenda.py stop FLOW               "Where:", "Reads:" and "Lifts:" lines on stdin

An ITEM is its file name or its name. A TOPIC is one of the topics, as "Side
project" or "side-project"; a GROUP one of the groups, as "M8 Sign-up" or "M8".
A write prints what it did, then each item a new link pushed to another column.
A refusal prints its sentence and exits 1. --dir points every verb at another
folder, for tests.
"""

import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import agenda  # noqa: E402


def listing(folder: str, names: list = ()) -> list:
    """Every item, or only those named, each with its note."""
    items, broken = agenda.read(folder)
    shown_only = {agenda.find(items, n) for n in names}
    out = [] if items else ["The agenda holds no item."]
    cols = agenda.columns(items)
    for i in sorted(items, key=lambda i: (cols[i], i)):
        if shown_only and i not in shown_only:
            continue
        it = items[i]
        waits = ("waits on " + ", ".join(items[p]["title"] if p in items else f"{p} (no item)" for p in it["after"])
                 if it["after"] else "waits on nothing")
        out.append(f"{it['title']} ({i}) · column {cols[i]}" + (f" · phase {it['phase']}" if it["phase"] else "")
                   + (f" · a flow, {it['state']}" if it["state"] else "")
                   + f" · under {', '.join(it['topics']) or 'no topic'} · {waits}")
        out += [f"    {line}" for line in it["note"].splitlines()]
    out += [f"Could not read: {name}" for name in broken]
    return out


def titles(folder: str) -> list:
    """Every item's title and file name, one a line, by title."""
    items, broken = agenda.read(folder)
    out = [f"{it['title']} ({i})" for i, it in sorted(items.items(), key=lambda p: p[1]["title"].lower())]
    return (out or ["The agenda holds no item."]) + [f"Could not read: {name}" for name in broken]


def topics(folder: str) -> list:
    """The topics, in order, each with the items under it, by column, then
    by title."""
    items, broken = agenda.read(folder)
    cols, out = agenda.columns(items), []
    for name in agenda.NAMES:
        under = sorted((i for i, it in items.items() if name in agenda.placed(it)),
                       key=lambda i: (cols[i], items[i]["title"].lower()))
        out.append(f"{name}: " + (f"{len(under)} item" + ("" if len(under) == 1 else "s") if under else "no item"))
        out += [f"    column {cols[i]} · {items[i]['title']} ({i})" for i in under]
    return out + [f"Could not read: {name}" for name in broken]


def flat(text: str) -> str:
    """A section's text on one line."""
    return " ".join(text.split())


def alone(items: dict, name: str) -> str:
    """The flow a name gives, read as a group of one, or ""."""
    try:
        i = agenda.find(items, name)
    except agenda.Refused:
        return ""
    return i if items[i]["state"] else ""


def asking(q: dict) -> str:
    """How an open question waits: it blocks, or waits, beside the step
    it waits on and its source once named."""
    return ("blocks" if q["blocks"] else "waits") + (
        f" until \"{q['until']['text']}\", from {q['until']['source']}" if q["until"] else "")


def show(folder: str, name: str) -> list:
    """A group's flows, by column, then by title: one line each, ending
    with its state, then its open questions, the blocking ones first, each
    beside the step it waits on once named, its ended questions, each with
    its ending, and its rules, each with its test and its passing line once
    kept. A group
    is a mapped group, or one flow by its item, as a group of one. A read
    is never refused for a build."""
    items, _ = agenda.read(folder)
    g, under = members(folder, items, name)
    out = [] if under else [f"{g} holds no flow."]
    for i in under:
        it, flow = items[i], items[i]["flow"]
        out.append(f"{it['title']} · {it['state']}")
        for q in sorted((q for q in flow["questions"] if q["open"]), key=lambda q: (not q["blocks"], q["n"])):
            out.append(f"    Question {q['n']}, {asking(q)}: {flat(q['text'])}")
        out += [f"    Question {q['n']}, ended, from {q['ending']['source']}: {q['ending']['text']}"
                for q in flow["questions"] if q["ended"]]
        for r in flow["rules"]:
            out.append(f"    Rule {r['n']}, {r['status']}, answers question {r['question']}, from {r['source']}: "
                       f"{flat(r['text'])}")
            out += [f"        Unagreed, from {u['source']}: {u['reason']}" for u in r["unagreed"]]
            out += [f"        {n}: {r[n.lower()]}" for n in ("Test", "Passing") if r[n.lower()]]
        out += [f"    {agenda.place_text(p)}" for p in flow["places"]]
    return out


def members(folder: str, items: dict, name: str) -> tuple:
    """The group a name gives, and its flows, by column, then by title: a
    mapped group, or one flow by its item, as a group of one. Refused,
    naming the groups, when it names neither."""
    g, one = agenda.group(name, folder), ""
    if not g and not (one := alone(items, name)):
        every = ", ".join(n for n, _ in agenda.groups(folder)[0]) or "none yet"
        raise agenda.Refused(f"{name!r} is none of the groups, nor a flow: {every}.")
    cols = agenda.columns(items)
    return (g or items[one]["title"]), sorted(
        ([one] if one else (i for i, it in items.items() if it["state"] and g in agenda.placed(it, folder))),
        key=lambda i: (cols[i], items[i]["title"].lower()))


def standing_groups(folder: str) -> list:
    """Each group, in topics.json's order: its place, its name, its ruled
    count before its built count, and its mark, a marked flow named
    beside it."""
    p = agenda.progress(folder)
    through = {n["group"]: n["number"] for n in p["now"] if n["number"]}
    out = [f"{g['place']} · {g['name']} · {g['ruled']} ruled, {g['built']} of {g['total']} built · {g['mark']}"
           + (f", through flow {through[g['name']]}" if g["mark"] == "now" and g["name"] in through else "")
           for g in p["groups"]]
    return out or ["topics.json names no group."]


def closing(folder: str, name: str) -> list:
    """A group's closing page, as markdown for an Explanation tab, drawn
    again any day from the agenda's records. What waits on me comes first:
    each open question naming no step, on its flow, the blocking ones
    first. Then each open question waiting on a step, beside that step.
    Then each flow, in its group's order:
    its number, name and state; its rules, each with its test and its
    result; its ended questions, each with its ending and its source, when
    it holds any; its places, one line each, a fixed one
    with what it does now, each "not checked" while the flow is not built.
    Never refused while another group builds. Returns the group's name,
    and the page's lines."""
    items, _ = agenda.read(folder)
    g, under = members(folder, items, name)
    called = {i: (f"Flow {n}, " if (n := agenda.number(items[i]["flow"]["card"])) else "") + items[i]["title"]
              for i in under}
    open_ = [(i, q) for i in under for q in sorted((q for q in items[i]["flow"]["questions"] if q["open"]),
                                                   key=lambda q: (not q["blocks"], q["n"]))]
    waits = [f"- {called[i]}: question {q['n']}, {asking(q)}. {flat(q['text'])}" for i, q in open_ if not q["until"]]
    steps = [f"- {called[i]}: question {q['n']}, {asking(q)}. {flat(q['text'])}" for i, q in open_ if q["until"]]
    out = [f"# {g}: its closing page", "",
           "For you. Drawn again from the agenda's records, as each flow's item reads today.", "",
           "## What still waits on you", "", *(waits or ["Nothing waits on you."])]
    out += ["", "## What waits on a step", "", *steps] if steps else []
    for i in under:
        it, flow = items[i], items[i]["flow"]
        n = agenda.number(flow["card"])
        out += ["", f"## {'Flow ' + n + ' · ' if n else ''}{it['title']} · {it['state']}", "", "### Its rules", ""]
        for r in flow["rules"]:
            out.append(f"- Rule {r['n']}, {r['status']}: {flat(r['text'])}")
            out += ([f"  - Its test: {r['test']}"] if r["test"] else ["  - No test yet."])
            out += [f"  - Its result: {r['passing']}"] if r["passing"] else []
        out += [] if flow["rules"] else ["It holds no rule."]
        if ended := [q for q in flow["questions"] if q["ended"]]:
            out += ["", "### Its ended questions", ""]
            for q in ended:
                out += [f"- Question {q['n']}: {flat(q['text'])}",
                        f"  - Its ending, from {q['ending']['source']}: {q['ending']['text']}"]
        out += ["", "### Its places", ""]
        names = agenda.card_places(flow["card"])
        if it["state"] != "built":
            out += [f"- {p} · not checked" for p in names] or ["Its card lists no places."]
        else:
            out += ([f"- {p['place']} · {p['verdict']}" + (f" · {p['now']}" if p["now"] else "")
                     for p in flow["places"]] or ["Built before its places were asked: no verdict is kept."])
    return g, out


def into(sessions: str, nn: str, name: str, page: list) -> list:
    """The closing page, written as one document of session NN's
    Explanation tab, explanations/closing-<group>.md, rewritten each time.
    Refused for a session holding no folder."""
    if not (re.fullmatch(r"\d{2}", nn or "") and os.path.isdir(os.path.join(sessions, nn))):
        raise agenda.Refused(f"Session {nn} holds no folder: --into names a session by its two digits.")
    path = os.path.join(sessions, nn, "explanations", f"closing-{agenda.slug(name)}.md")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    agenda.registry.write_whole(path, "\n".join(page) + "\n")
    return [f"{name}'s closing page is written into session {nn}'s Explanation tab, as {path}."]


def where(folder: str, name: str) -> list:
    items, _ = agenda.read(folder)
    i = agenda.find(items, name)
    it, cols = items[i], agenda.columns(items)
    waiting = [o["title"] for o in items.values() if i in o["after"]]
    state = ("ready: it waits on nothing." if not it["after"] else
             "waiting on " + ", ".join(items[p]["title"] if p in items else p for p in it["after"]) + ".")
    mine = [f"Mine: {text}" for name, text in agenda.note_lines(it["note"]) if name == "Mine"]
    return [f"{it['title']} ({i}), column {cols[i]}" + (f", phase {it['phase']}" if it["phase"] else "")
            + (f", a flow, {it['state']}" if it["state"] else "") + f", under {', '.join(it['topics']) or 'no topic'}: {state}",
            *mine, "Waiting on it: " + (", ".join(waiting) if waiting else "nothing") + "."]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", default=agenda.FOLDER)
    sub = ap.add_subparsers(dest="verb", required=True)
    sub.add_parser("list").add_argument("items", nargs="*")
    sub.add_parser("titles")
    sub.add_parser("topics")
    sub.add_parser("where").add_argument("item")
    a = sub.add_parser("add")
    a.add_argument("name")
    a.add_argument("--topics", nargs="*", default=[])
    a.add_argument("--after", nargs="*", default=[])
    a.add_argument("--before", nargs="*", default=[])
    a.add_argument("--note", default="")
    a.add_argument("--phase", default="")
    u = sub.add_parser("under")
    u.add_argument("item")
    u.add_argument("topics", nargs="*")
    ph = sub.add_parser("phase")
    ph.add_argument("item")
    ph.add_argument("phase")
    for verb in ("link", "unlink"):
        v = sub.add_parser(verb)
        v.add_argument("item")
        v.add_argument("parent")
    r = sub.add_parser("rename")
    r.add_argument("item")
    r.add_argument("name")
    sub.add_parser("note").add_argument("item")
    sub.add_parser("down").add_argument("item")
    sub.add_parser("check")
    g = sub.add_parser("group")
    g.add_argument("name")
    g.add_argument("--colour", default="")
    rt = sub.add_parser("retitle")
    rt.add_argument("group")
    rt.add_argument("name")
    sub.add_parser("groups")
    sub.add_parser("order").add_argument("groups", nargs="+")
    n = sub.add_parser("now")
    n.add_argument("group")
    n.add_argument("--by", default="")
    n.add_argument("--off", action="store_true")
    sub.add_parser("build").add_argument("group")
    sub.add_parser("show").add_argument("group")
    cl = sub.add_parser("closing")
    cl.add_argument("group")
    cl.add_argument("--into", default="")
    sub.add_parser("card").add_argument("item")
    fa = sub.add_parser("fact")
    fa.add_argument("flow")
    fa.add_argument("line")
    fa.add_argument("--source", default="")
    fa.add_argument("--file", default="")
    # locked: built's old name, kept until M1's build ends.
    for verb in ("ruled", "built", "locked", "stop"):
        sub.add_parser(verb).add_argument("flow")
    q = sub.add_parser("ask")
    q.add_argument("flow")
    q.add_argument("--from", dest="by", default="")
    q.add_argument("--blocks", action="store_true")
    for verb in ("answer", "rephrase", "end", "until"):
        an = sub.add_parser(verb)
        an.add_argument("flow")
        an.add_argument("question")
        an.add_argument("--source", default="")
    ag = sub.add_parser("agree")
    ag.add_argument("flow")
    ag.add_argument("rule")
    for verb in ("reword", "unagree"):
        v = sub.add_parser(verb)
        v.add_argument("flow")
        v.add_argument("rule")
        v.add_argument("--source", default="")
    st = sub.add_parser("standing")
    st.add_argument("n")
    st.add_argument("--source", default="")
    ro = sub.add_parser("reopen")
    ro.add_argument("flow")
    ro.add_argument("--by", default="")
    la = sub.add_parser("later")
    la.add_argument("flow")
    la.add_argument("--topics", nargs="*", default=[])
    la.add_argument("--by", default="")
    # Where a source's waves are read: the sessions folder, or a test's.
    ap.add_argument("--sessions", default=agenda.registry.WORK, help=argparse.SUPPRESS)
    args = ap.parse_args()
    folder = args.dir

    try:
        if args.verb == "list":
            out = listing(folder, args.items)
        elif args.verb == "titles":
            out = titles(folder)
        elif args.verb == "topics":
            out = topics(folder)
        elif args.verb == "where":
            out = where(folder, args.item)
        elif args.verb == "add":
            out = agenda.add(folder, args.name, args.topics, args.after, args.note, args.phase, args.before)
        elif args.verb == "under":
            out = agenda.set_topics(folder, args.item, args.topics)
        elif args.verb == "phase":
            out = agenda.set_phase(folder, args.item, args.phase)
        elif args.verb == "link":
            out = agenda.link(folder, args.item, args.parent)
        elif args.verb == "unlink":
            out = agenda.unlink(folder, args.item, args.parent)
        elif args.verb == "rename":
            out = agenda.rename(folder, args.item, args.name)
        elif args.verb == "note":
            out = agenda.set_note(folder, args.item, sys.stdin.read())
        elif args.verb == "down":
            out = agenda.down(folder, args.item)
        elif args.verb == "check":
            found = agenda.problems(folder)
            print("\n".join(found) if found else "The agenda checks: nothing is broken.")
            sys.exit(1 if found else 0)
        elif args.verb == "group":
            out = agenda.add_group(folder, args.name, args.colour)
        elif args.verb == "retitle":
            out = agenda.retitle_group(folder, args.group, args.name)
        elif args.verb == "groups":
            out = standing_groups(folder)
        elif args.verb == "order":
            out = agenda.order_groups(folder, args.groups)
        elif args.verb == "now" and args.off:
            out = agenda.lift_now(folder, args.group)
        elif args.verb == "now":
            out = agenda.mark_now(folder, args.group)
            if args.by.isdigit():
                # Its thinker's mark: each ruling item of its waves then needs its phase1.
                mine = os.path.join(args.sessions, f"{int(args.by):02d}")
                os.makedirs(mine, exist_ok=True)
                agenda.registry.write_whole(os.path.join(mine, "thinks.json"),
                                            json.dumps({"group": args.group}) + "\n")
        elif args.verb == "build":
            out = agenda.mark_building(folder, args.group)
        elif args.verb == "show":
            out = show(folder, args.group)
        elif args.verb == "closing":
            g, out = closing(folder, args.group)
            out = into(args.sessions, args.into, g, out) if args.into else out
        elif args.verb == "card":
            out = agenda.set_card(folder, args.item, sys.stdin.read())
        elif args.verb == "fact":
            out = agenda.fact(folder, args.flow, args.line, args.source, sys.stdin.read(), args.file)
        elif args.verb == "ask":
            out = agenda.ask(folder, args.flow, args.by, sys.stdin.read(), args.blocks)
        elif args.verb == "answer":
            out = agenda.answer(folder, args.flow, args.question, args.source, sys.stdin.read(), args.sessions)
        elif args.verb == "rephrase":
            out = agenda.rephrase(folder, args.flow, args.question, args.source, sys.stdin.read())
        elif args.verb == "end":
            out = agenda.end(folder, args.flow, args.question, args.source, sys.stdin.read())
        elif args.verb == "until":
            out = agenda.until(folder, args.flow, args.question, args.source, sys.stdin.read())
        elif args.verb == "agree":
            out = agenda.agree(folder, args.flow, args.rule)
        elif args.verb == "reword":
            out = agenda.reword(folder, args.flow, args.rule, args.source, sys.stdin.read())
        elif args.verb == "unagree":
            out = agenda.unagree(folder, args.flow, args.rule, args.source, sys.stdin.read(), args.sessions)
        elif args.verb == "standing":
            out = agenda.standing(folder, args.n, args.source, sys.stdin.read())
        elif args.verb == "ruled":
            out = agenda.rule_flow(folder, args.flow)
        elif args.verb in ("built", "locked"):
            out = agenda.build_flow(folder, args.flow, sys.stdin.read())
        elif args.verb == "reopen":
            out = agenda.reopen(folder, args.flow, args.by, sys.stdin.read())
        elif args.verb == "later":
            out = agenda.later(folder, args.flow, sys.stdin.read(), args.topics, args.by)
        elif args.verb == "stop":
            out = agenda.stop(folder, args.flow, sys.stdin.read())
    except agenda.Refused as e:
        print(f"Refused. {e}", file=sys.stderr)
        sys.exit(1)
    print("\n".join(out))


if __name__ == "__main__":
    main()
