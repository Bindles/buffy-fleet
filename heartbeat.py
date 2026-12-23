#!/usr/bin/env python3
"""Rewrite the heartbeat time in LEADER.md every 5 minutes while running.

Plain Python, no AI. Run it once by hand with --once, or let Task Scheduler
start it every 5 minutes (it then runs for 5 minutes and exits).

Usage:
  python heartbeat.py                 run: update now, then every 5 minutes
  python heartbeat.py --once          update once and exit (for hand checks)
  python heartbeat.py --leader legion set the leader to <pc> and reset "since"
  python heartbeat.py --interval 60   change the wait between updates (seconds)

LEADER.md line format:
  leader: asus | since: <time> | heartbeat: <time>
"""

import argparse
import datetime
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LEADER_FILE = os.path.join(HERE, "LEADER.md")
ORDER = ["asus", "legion", "aurora13"]
DEFAULT_INTERVAL = 300  # seconds = 5 minutes

LINE_RE = re.compile(
    r"^leader:\s*(?P<leader>[A-Za-z0-9_-]+)\s*\|\s*"
    r"since:\s*(?P<since>\S+)\s*\|\s*"
    r"heartbeat:\s*(?P<heartbeat>\S+)\s*$",
    re.M,
)


def now_text():
    return datetime.datetime.now().astimezone().replace(microsecond=0).isoformat()


def read_leader(path):
    """Return (text, leader, since, heartbeat) or (text, None, None, None)."""
    if not os.path.exists(path):
        return "", None, None, None
    with open(path, "r", encoding="utf-8") as f:
        text = f.read()
    m = LINE_RE.search(text)
    if not m:
        return text, None, None, None
    return text, m.group("leader"), m.group("since"), m.group("heartbeat")


def write_leader(path, leader, since, heartbeat):
    """Replace the leader line, or add it. Keep every other line. Atomic write."""
    text, old_leader, old_since, _ = read_leader(path)
    new_line = f"leader: {leader} | since: {since} | heartbeat: {heartbeat}"
    if old_leader is not None:
        new_text = LINE_RE.sub(new_line, text, count=1)
    else:
        new_text = new_line + "\n"
        if text:
            new_text += text if text.endswith("\n") else text + "\n"
        else:
            new_text += "order: " + ", ".join(ORDER) + "\n"
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(new_text)
    os.replace(tmp, path)
    return new_text


def update(path, want_leader=None):
    """Update the heartbeat time now. Return the LEADER.md text."""
    _, leader, since, _ = read_leader(path)
    now = now_text()
    if leader is None:
        leader = want_leader or ORDER[0]
        since = now
    elif want_leader and want_leader != leader:
        leader = want_leader
        since = now
    return write_leader(path, leader, since, now)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Rewrite the heartbeat time in LEADER.md.")
    ap.add_argument("--once", action="store_true", help="update once and exit")
    ap.add_argument("--leader", default=None, help="set the leader PC (asus, legion, aurora13)")
    ap.add_argument("--interval", type=int, default=DEFAULT_INTERVAL, help="seconds between updates")
    ap.add_argument("--file", default=LEADER_FILE, help="path to LEADER.md")
    args = ap.parse_args(argv)

    if args.leader and args.leader not in ORDER:
        print(f"error: leader must be one of: {', '.join(ORDER)}")
        return 1
    if args.interval < 1:
        print("error: interval must be at least 1 second")
        return 1

    try:
        while True:
            text = update(args.file, args.leader)
            args.leader = None  # only set the leader on the first pass
            first = text.splitlines()[0] if text else ""
            print(f"heartbeat: {first}")
            sys.stdout.flush()
            if args.once:
                return 0
            import time
            time.sleep(args.interval)
    except KeyboardInterrupt:
        print("heartbeat: stopped")
        return 0
    except OSError as exc:
        print(f"error: cannot write {args.file}: {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
