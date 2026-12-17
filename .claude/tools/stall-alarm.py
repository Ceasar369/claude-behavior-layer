#!/usr/bin/env python3
"""stall-alarm.py — turns the stall alarm off and on, for the sessions I name or for every one."""

import argparse
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import registry  # noqa: E402
import stall_alarm  # noqa: E402


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter, epilog="""\
  stall-alarm.py             which sessions it is off for
  stall-alarm.py off 11 12   off for those; naming none, off for every session
  stall-alarm.py on 11 12    on again for those; naming none, on for every session

1100's next pass, within a minute, reads it. Off lasts until on, through a
restart of 1100, and ends with the session: another on its number starts on.""")
    p.add_argument("verb", nargs="?", choices=["off", "on"])
    p.add_argument("numbers", nargs="*")
    args = p.parse_args()
    if bad := [n for n in args.numbers if not re.fullmatch(r"\d{1,2}", n)]:
        sys.exit(f"{', '.join(bad)}: a session's number, like 11. Nothing changed.")
    numbers = [f"{int(n):02d}" for n in args.numbers]
    if args.verb == "off":
        held = registry.entries()
        if gone := [n for n in numbers if n not in held]:
            sys.exit(f"No session holds {', '.join(gone)}. Nothing changed.")
        stall_alarm.turn_off(numbers)
    elif args.verb == "on":
        stall_alarm.turn_on(numbers)
    kept = stall_alarm.turned_off()
    if stall_alarm.EVERY in kept:
        print("The stall alarm is off for every session.")
    elif quiet := sorted(n for n in kept if stall_alarm.off(n)):
        print(f"The stall alarm is off for {', '.join(quiet)}, and on for every other session.")
    else:
        print("The stall alarm is on for every session.")


if __name__ == "__main__":
    main()
