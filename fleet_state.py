#!/usr/bin/env python3
"""Fleet state board: read and update STATE.json (the single source of truth).

Plain Python, stdlib only. Every machine edits only its own row in
"machines" and the queue items it owns. STATE.json is committed and pushed
with pull --rebase. If the rebase or push fails, the local file is kept and
the script says so.

Usage:
  python fleet_state.py set   --machine asus --name buffy-1 --doing "text"
  python fleet_state.py set   --machine asus --online false
  python fleet_state.py queue --machine asus --id q-2 --title "text" --state doing
  python fleet_state.py sync  --machine asus --name buffy-1
  python fleet_state.py show

Options for set/queue/sync:
  --no-git     only write STATE.json, do not commit or push
  --no-push    commit and pull --rebase, but do not push
  --repo DIR   fleet git repo (default: folder of this script)

Hook for a sync script: run
  python fleet_state.py sync --machine <pc> --name <agent> [--inbox DIR]
It sets last_seen and online true, and appends the newest a2a inbox messages.
Add --no-git if the sync script does its own commit and push.
"""

import argparse
import datetime
import json
import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
STATE_FILE = HERE / "STATE.json"
DEFAULT_INBOX = Path(r"C:\Users\B1NDL\agent2agent\messages")
MACHINES = ["asus", "linux", "legion", "11400"]
DEFAULT_NAMES = {
    "asus": "buffy-1",
    "linux": "buffy-linux",
    "legion": "buffy-legion",
    "11400": "buffy-11400",
}
MAX_MESSAGES = 100


# --------------------------------------------------------------- json helpers

def now_iso():
    return datetime.datetime.now().astimezone().replace(microsecond=0).isoformat()


def empty_machine(pc):
    return {
        "name": DEFAULT_NAMES.get(pc, pc),
        "online": False,
        "last_seen": "",
        "doing": "",
        "prs_open": [],
        "notes": "",
    }


def load_state(path=STATE_FILE):
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        data = {}
    if not isinstance(data, dict):
        data = {}
    data.setdefault("updated", "")
    data.setdefault("leader", "asus")
    machines = data.get("machines")
    if not isinstance(machines, dict):
        machines = {}
    for pc in MACHINES:
        row = machines.get(pc)
        base = empty_machine(pc)
        if isinstance(row, dict):
            base.update(row)
        machines[pc] = base
    data["machines"] = machines
    for key in ("queue", "prs", "messages"):
        if not isinstance(data.get(key), list):
            data[key] = []
    return data


def save_state(data, path=STATE_FILE):
    path = Path(path)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    os.replace(tmp, path)


# ------------------------------------------------------------------ git helpers

def git(*args, cwd=None):
    return subprocess.run(
        ["git", *args],
        cwd=str(cwd or HERE),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )


def pull_rebase(repo):
    """git pull --rebase. On failure abort the rebase and keep local files."""
    r = git("pull", "--rebase", cwd=repo)
    if r.returncode == 0:
        return True, ""
    git("rebase", "--abort", cwd=repo)
    return False, (r.stderr or r.stdout or "").strip()


def pull_before_edit(repo):
    """Best-effort pull so the edit starts from the newest STATE.json."""
    if not (Path(repo) / ".git").exists():
        return
    dirty = git("status", "--porcelain", "STATE.json", cwd=repo).stdout.strip()
    if dirty:
        return
    pull_rebase(repo)


def commit_and_push(message, repo=HERE, push=True):
    """Commit STATE.json, pull --rebase, push. Return an exit code."""
    repo = Path(repo)
    if not (repo / ".git").exists():
        print("state: no git repo in %s; STATE.json saved locally only" % repo)
        return 0
    r = git("add", "STATE.json", cwd=repo)
    if r.returncode != 0:
        print("state: git add failed: " + (r.stderr or r.stdout).strip())
        return 4
    r = git("commit", "-m", message, cwd=repo)
    if r.returncode != 0:
        out = (r.stdout + r.stderr).lower()
        if "nothing to commit" in out or "no changes added" in out:
            print("state: no change to commit")
        else:
            print("state: git commit failed: " + (r.stderr or r.stdout).strip())
            return 4
    ok, err = pull_rebase(repo)
    if not ok:
        print("state: pull --rebase failed. Local STATE.json is kept and committed, not pushed.")
        print("state: " + err)
        return 2
    if not push:
        print("state: committed locally, push skipped (--no-push)")
        return 0
    r = git("push", cwd=repo)
    if r.returncode != 0:
        print("state: push failed. Local STATE.json is kept and committed, not pushed.")
        print("state: " + (r.stderr or r.stdout).strip())
        return 3
    print("state: committed and pushed")
    return 0


# ---------------------------------------------------------------- commands

def cmd_set(args):
    pc = args.machine.strip()
    if not pc:
        print("error: --machine is required")
        return 1
    if args.no_git:
        pass
    else:
        pull_before_edit(args.repo)
    data = load_state()
    row = data["machines"].setdefault(pc, empty_machine(pc))
    base = empty_machine(pc)
    base.update(row)
    row = base
    if args.name is not None:
        row["name"] = args.name
    if args.doing is not None:
        row["doing"] = args.doing
    if args.notes is not None:
        row["notes"] = args.notes
    if args.online is not None:
        row["online"] = parse_bool(args.online)
    if args.prs_open is not None:
        row["prs_open"] = [u.strip() for u in args.prs_open.split(",") if u.strip()]
    row["last_seen"] = now_iso()
    data["machines"][pc] = row
    data["updated"] = row["last_seen"]
    save_state(data)
    print("state: wrote %s row (%s, online=%s)" % (pc, row["name"], row["online"]))
    if args.no_git:
        return 0
    msg = "state: %s - %s" % (pc, (row["doing"] or "update")[:60])
    return commit_and_push(msg, args.repo, push=not args.no_push)


def cmd_queue(args):
    pc = args.machine.strip()
    if not pc:
        print("error: --machine is required")
        return 1
    if args.state not in ("open", "doing", "done"):
        print("error: --state must be open, doing or done")
        return 1
    if not args.no_git:
        pull_before_edit(args.repo)
    data = load_state()
    item = None
    for q in data["queue"]:
        if isinstance(q, dict) and q.get("id") == args.id:
            item = q
            break
    if item is None:
        if not args.title:
            print("error: --title is required for a new queue item")
            return 1
        item = {"id": args.id, "title": args.title, "state": args.state, "owner": pc, "link": args.link or ""}
        data["queue"].append(item)
    else:
        owner = item.get("owner") or pc
        if owner != pc:
            print("error: queue item %s is owned by %s, not %s" % (args.id, owner, pc))
            return 1
        if args.title is not None:
            item["title"] = args.title
        if args.owner is not None and args.owner != pc:
            print("error: a machine can only own its own queue items")
            return 1
        item["state"] = args.state
        if args.link is not None:
            item["link"] = args.link
    data["updated"] = now_iso()
    save_state(data)
    print("state: queue %s is %s (owner %s)" % (item["id"], item["state"], item["owner"]))
    if args.no_git:
        return 0
    msg = "state: %s - queue %s %s" % (pc, item["id"], item["state"])
    return commit_and_push(msg, args.repo, push=not args.no_push)


def cmd_sync(args):
    pc = args.machine.strip()
    if not pc:
        print("error: --machine is required")
        return 1
    if not args.no_git:
        pull_before_edit(args.repo)
    data = load_state()
    row = data["machines"].setdefault(pc, empty_machine(pc))
    base = empty_machine(pc)
    base.update(row)
    row = base
    if args.name:
        row["name"] = args.name
    stamp = now_iso()
    row["online"] = True
    row["last_seen"] = stamp
    data["machines"][pc] = row

    added = 0
    if args.limit > 0:
        incoming = read_inbox(args.inbox, args.limit)
        seen = set(
            (m.get("time"), m.get("from"), m.get("to"), m.get("text"))
            for m in data["messages"]
            if isinstance(m, dict)
        )
        for m in incoming:
            key = (m["time"], m["from"], m["to"], m["text"])
            if key not in seen:
                data["messages"].append(m)
                seen.add(key)
                added += 1
        data["messages"].sort(key=lambda m: str(m.get("time", "")))
        if len(data["messages"]) > MAX_MESSAGES:
            data["messages"] = data["messages"][-MAX_MESSAGES:]
    data["updated"] = stamp
    save_state(data)
    print("state: sync %s (%s) online, last_seen %s, %d new message(s)" % (pc, row["name"], stamp, added))
    if args.no_git:
        return 0
    msg = "state: %s - sync (%d new message%s)" % (pc, added, "" if added == 1 else "s")
    return commit_and_push(msg, args.repo, push=not args.no_push)


def cmd_show(args):
    sys.stdout.write(json.dumps(load_state(), indent=2, ensure_ascii=False) + "\n")
    return 0


# --------------------------------------------------------------- a2a inbox

def read_inbox(inbox_dir, limit):
    """Return the newest `limit` messages from an a2a messages folder."""
    root = Path(inbox_dir)
    if not root.is_dir():
        return []
    files = sorted(p for p in root.rglob("*.md") if p.is_file())
    messages = []
    for p in files:
        try:
            text = p.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        meta = {}
        body = text
        if text.startswith("---"):
            parts = text.split("---", 2)
            if len(parts) == 3:
                for line in parts[1].splitlines():
                    if ":" in line:
                        k, v = line.split(":", 1)
                        meta[k.strip().lower()] = v.strip()
                body = parts[2]
        sender = meta.get("from", "").strip()
        if not sender:
            continue
        when = meta.get("date") or meta.get("time") or ""
        if not when:
            m = re.match(r"(\d{8}T\d{6})(?:\.\d+)?Z", p.name)
            if m:
                s = m.group(1)
                when = "%s-%s-%sT%s:%s:%sZ" % (s[0:4], s[4:6], s[6:8], s[9:11], s[11:13], s[13:15])
        one_line = " ".join(body.split())
        if len(one_line) > 400:
            one_line = one_line[:397] + "..."
        messages.append({
            "time": when,
            "from": sender,
            "to": meta.get("to", "").strip(),
            "text": one_line,
        })
    messages.sort(key=lambda m: m["time"])
    return messages[-limit:] if limit else []


def parse_bool(text):
    t = str(text).strip().lower()
    if t in ("1", "true", "yes", "on"):
        return True
    if t in ("0", "false", "no", "off"):
        return False
    raise argparse.ArgumentTypeError("expected true or false")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Read and update the fleet STATE.json board.")
    sub = ap.add_subparsers(dest="command")

    p_set = sub.add_parser("set", help="update one machine row")
    p_set.add_argument("--machine", required=True)
    p_set.add_argument("--name")
    p_set.add_argument("--doing")
    p_set.add_argument("--notes")
    p_set.add_argument("--online", type=parse_bool)
    p_set.add_argument("--prs-open", help="comma separated PR URLs")
    add_git_options(p_set)
    p_set.set_defaults(func=cmd_set)

    p_q = sub.add_parser("queue", help="add or update a queue item owned by this machine")
    p_q.add_argument("--machine", required=True)
    p_q.add_argument("--id", required=True)
    p_q.add_argument("--title")
    p_q.add_argument("--state", required=True)
    p_q.add_argument("--owner")
    p_q.add_argument("--link")
    add_git_options(p_q)
    p_q.set_defaults(func=cmd_queue)

    p_s = sub.add_parser("sync", help="set online + last_seen and append latest a2a messages")
    p_s.add_argument("--machine", required=True)
    p_s.add_argument("--name")
    p_s.add_argument("--inbox", default=str(DEFAULT_INBOX))
    p_s.add_argument("--limit", type=int, default=8)
    add_git_options(p_s)
    p_s.set_defaults(func=cmd_sync)

    p_show = sub.add_parser("show", help="print STATE.json")
    p_show.set_defaults(func=cmd_show)

    args = ap.parse_args(argv)
    if not getattr(args, "func", None):
        ap.print_help()
        return 1
    return args.func(args)


def add_git_options(parser):
    parser.add_argument("--no-git", "--write-only", dest="no_git", action="store_true", help="only write STATE.json")
    parser.add_argument("--no-push", action="store_true", help="commit and pull --rebase, do not push")
    parser.add_argument("--repo", default=str(HERE), help="fleet git repo folder")


if __name__ == "__main__":
    sys.exit(main())
