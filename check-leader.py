#!/usr/bin/env python3
"""Read LEADER.md and print who leads and if the heartbeat is fresh.

Plain Python, no AI. Runs once and exits.

States:
  asus      the lead is asus and the heartbeat is fresh (15 minutes or newer)
  cold      the heartbeat is older than 15 minutes
  another   another PC leads and the heartbeat is fresh

Exit codes: 0 asus, 1 cold, 2 another PC, 3 LEADER.md missing or unreadable.
"""

import datetime
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LEADER_FILE = os.path.join(HERE, "LEADER.md")
COLD_MINUTES = 15

LINE_RE = re.compile(
    r"^leader:\s*(?P<leader>[A-Za-z0-9_-]+)\s*\|\s*"
    r"since:\s*(?P<since>\S+)\s*\|\s*"
    r"heartbeat:\s*(?P<heartbeat>\S+)\s*$",
    re.M,
)


def parse_time(text):
    """Parse an ISO 8601 time. Naive times are taken as local time."""
    t = datetime.datetime.fromisoformat(text)
    if t.tzinfo is None:
        t = t.astimezone()
    return t


def main(argv=None):
    path = argv[0] if argv else LEADER_FILE
    try:
        with open(path, "r", encoding="utf-8") as f:
            text = f.read()
    except OSError as exc:
        print(f"state: unknown (cannot read {path}: {exc})")
        return 3

    m = LINE_RE.search(text)
    if not m:
        print(f"state: unknown (no leader line in {path})")
        return 3

    leader = m.group("leader")
    heartbeat_text = m.group("heartbeat")
    try:
        heartbeat = parse_time(heartbeat_text)
    except ValueError:
        print(f"leader: {leader}")
        print(f"heartbeat: {heartbeat_text} (cannot parse)")
        print("state: unknown (bad heartbeat time)")
        return 3

    now = datetime.datetime.now().astimezone()
    age_min = (now - heartbeat).total_seconds() / 60.0
    if age_min < 0:
        age_min = 0.0

    print(f"leader: {leader}")
    print(f"heartbeat: {heartbeat_text} ({age_min:.1f} minutes ago)")
    if age_min > COLD_MINUTES:
        print(f"state: cold (heartbeat is older than {COLD_MINUTES} minutes)")
        return 1
    if leader == "asus":
        print("state: asus")
        return 0
    print(f"state: another PC ({leader} is leader)")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
