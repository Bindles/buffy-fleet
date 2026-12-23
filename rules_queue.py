#!/usr/bin/env python3
"""Keep the queue in step with rules/: one open night_project job per project with an open card.

Plain Python, stdlib only. Uses queue_run.py for jobs.json, QUEUE.md and git.

For each project with an open card in rules/ROADMAP.md:
- no open night_project job -> add one with the standard prompt
- one open night_project job -> keep it, refresh its prompt
- more than one -> keep the oldest, mark the extra ones blocked

Usage:
  python rules_queue.py                # write, commit and push
  python rules_queue.py --dry-run      # show what would change, write nothing
  python rules_queue.py --no-git       # write files only
  python rules_queue.py --no-push      # commit locally, do not push
"""

import argparse
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import queue_run  # noqa: E402
import rules_read  # noqa: E402

PROMPT = (
    "Read rules/RULES.md and rules/TASKS.md in this folder. "
    "Do the top unchecked step in rules/TASKS.md and tick it. "
    "When a card lands, tick it in rules/ROADMAP.md and move the next card's steps into rules/TASKS.md."
)


def norm(value):
    text = str(value or "").strip().replace("/", "\\")
    while "\\\\" in text:
        text = text.replace("\\\\", "\\")
    return os.path.normcase(os.path.normpath(text)).rstrip("\\")


def looks_like_path(value):
    text = str(value or "").strip()
    return bool(re.match(r"^[A-Za-z]:[\\/]", text)) or "/" in text or "\\" in text


def matches(job, entry):
    if job.get("kind") != "night_project" or job.get("state") != "open":
        return False
    project = str(job.get("project") or "").strip()
    if norm(project) == norm(entry["path"]):
        return True
    if not looks_like_path(project) and project.lower() in (
            entry["name"].lower(), Path(entry["path"].replace("\\", "/")).name.lower()):
        return True
    return False


def next_job_id(jobs):
    nums = [int(m.group(1)) for j in jobs
            for m in [re.search(r"(\d+)$", str(j.get("id", "")))] if m]
    return "j-%d" % ((max(nums) if nums else 0) + 1)


def plan(data, entries, owner):
    """Return (actions, changed). Actions are dicts for printing. No writes here."""
    jobs = data["jobs"]
    actions = []
    changed = False
    for entry in entries:
        if not entry["cards_open"]:
            continue
        name = entry["name"]
        open_jobs = sorted([j for j in jobs if matches(j, entry)], key=queue_run.job_order)
        if not open_jobs:
            job = {
                "id": next_job_id(jobs),
                "title": "%s night card" % name,
                "project": entry["path"],
                "kind": "night_project",
                "prompt": PROMPT,
                "state": "open",
                "added": queue_run.now_iso(),
                "started": "",
                "finished": "",
                "owner": owner,
                "result": "",
                "notes": "Night project; rules_queue.py. Card %s." % entry["current_card_id"],
            }
            jobs.append(job)
            changed = True
            actions.append({"action": "add", "name": name, "id": job["id"]})
            continue
        keep = open_jobs[0]
        if keep.get("prompt") != PROMPT:
            keep["prompt"] = PROMPT
            changed = True
            actions.append({"action": "prompt", "name": name, "id": keep["id"]})
        else:
            actions.append({"action": "keep", "name": name, "id": keep["id"]})
        for extra in open_jobs[1:]:
            extra["state"] = "blocked"
            extra["finished"] = queue_run.now_iso()
            extra["result"] = "duplicate of %s (rules_queue.py)" % keep["id"]
            changed = True
            actions.append({"action": "block", "name": name, "id": extra["id"]})
    return actions, changed


def main(argv=None):
    ap = argparse.ArgumentParser(description="Sync night_project jobs with project rules/ folders.")
    ap.add_argument("--dir", default=str(HERE), help="queue folder with jobs.json and QUEUE.md")
    ap.add_argument("--projects", help="manifest file (default: rules_projects.json)")
    ap.add_argument("--dry-run", action="store_true", help="show changes, write nothing")
    ap.add_argument("--no-git", "--write-only", dest="no_git", action="store_true")
    ap.add_argument("--no-push", action="store_true")
    ap.add_argument("--owner", default="", help="owner for new jobs (default: this machine)")
    args = ap.parse_args(argv)

    entries = rules_read.read_all(rules_read.load_projects(args.projects))
    data = queue_run.load_jobs(args.dir)
    owner = args.owner.strip() or queue_run.default_owner()
    actions, changed = plan(data, entries, owner)
    for a in actions:
        if a["action"] == "add":
            print("rules_queue: add %s -> %s" % (a["name"], a["id"]))
        elif a["action"] == "prompt":
            print("rules_queue: keep %s -> %s (prompt updated)" % (a["name"], a["id"]))
        elif a["action"] == "block":
            print("rules_queue: block duplicate %s (%s)" % (a["id"], a["name"]))
        else:
            print("rules_queue: keep %s -> %s" % (a["name"], a["id"]))
    if not actions:
        print("rules_queue: no project with an open card in the manifest")
    if args.dry_run:
        print("rules_queue: dry run; %s" % ("would change" if changed else "no change"))
        return 0
    if not changed:
        print("rules_queue: queue already in step")
        return 0
    data["updated"] = queue_run.now_iso()
    queue_run.save_jobs(data, args.dir)
    queue_run.write_queue_md(data, args.dir)
    if args.no_git:
        return 0
    return queue_run.commit_and_push("queue: rules night_project sync", args.dir, push=not args.no_push)


if __name__ == "__main__":
    sys.exit(main())
