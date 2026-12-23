#!/usr/bin/env python3
"""Fleet job queue runner: read and update jobs.json, keep QUEUE.md in step.

Plain Python, stdlib only. Same style as fleet_state.py.

Caps (measured fleet limits):
- At most 1 open_source job running across the fleet.
- At most 2 freecode runs (all running jobs) at a time.

Night mode: when NIGHT.md or STATE.json says night mode is on, only
night_project jobs may run.

Usage:
  python queue_run.py add --title "text" --project projmap --kind night_project --prompt "task text"
  python queue_run.py list
  python queue_run.py next
  python queue_run.py start <id> [--owner asus]
  python queue_run.py finish <id> --result "branch / PR link"
  python queue_run.py fail <id> --result "error text"
  python queue_run.py block <id> --result "reason"
  python queue_run.py status

Options: --dir DIR (queue folder, default: folder of this script)
         --no-git / --no-push (for mutations; default commits and pushes jobs.json + QUEUE.md)
"""

import argparse
import datetime
import json
import os
import re
import socket
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
KINDS = ("open_source", "night_project", "infra")
STATES = ("open", "running", "done", "failed", "blocked")
MAX_RUNNING = 2
MAX_OPEN_SOURCE = 1
DEFAULT_PROJECTS_ROOT = r"C:\projects"

JOB_FIELDS = [
    "id", "title", "project", "kind", "prompt", "state",
    "added", "started", "finished", "owner", "result", "notes",
]


# --------------------------------------------------------------- helpers

def now_iso():
    return datetime.datetime.now().astimezone().replace(microsecond=0).isoformat()


def default_owner():
    env = os.environ.get("FLEET_MACHINE", "").strip()
    if env:
        return env
    try:
        return socket.gethostname().split("-")[0].split(".")[0].lower() or "asus"
    except OSError:
        return "asus"


def load_jobs(queue_dir):
    path = Path(queue_dir) / "jobs.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        data = {}
    if not isinstance(data, dict):
        data = {}
    data.setdefault("schema", 1)
    data.setdefault("updated", "")
    jobs = data.get("jobs")
    if not isinstance(jobs, list):
        jobs = []
    clean = []
    for job in jobs:
        if not isinstance(job, dict):
            continue
        row = {k: "" for k in JOB_FIELDS}
        row.update(job)
        clean.append(row)
    data["jobs"] = clean
    return data


def save_jobs(data, queue_dir):
    path = Path(queue_dir) / "jobs.json"
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    os.replace(tmp, path)


def night_mode_on(queue_dir):
    """True when NIGHT.md or STATE.json says night mode is on."""
    queue_dir = Path(queue_dir)
    on = False
    night_file = queue_dir / "NIGHT.md"
    if night_file.is_file():
        try:
            text = night_file.read_text(encoding="utf-8", errors="replace")
        except OSError:
            text = ""
        found = False
        for m in re.finditer(r"night(?:\s*mode)?\s*[:=]\s*(on|off|true|false|yes|no)", text, re.I):
            found = True
            on = m.group(1).lower() in ("on", "true", "yes")
        if not found and re.search(r"\bon\b", text, re.I):
            on = True
    state_file = queue_dir / "STATE.json"
    if state_file.is_file():
        try:
            state = json.loads(state_file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            state = {}
        if isinstance(state, dict):
            for key in ("night_mode", "nightMode", "night"):
                val = state.get(key)
                if isinstance(val, dict):
                    val = val.get("on", val.get("enabled"))
                if val is True or str(val).strip().lower() in ("on", "true", "yes", "1"):
                    on = True
    return on


def running_jobs(jobs):
    return [j for j in jobs if j.get("state") == "running"]


def block_reason(job, jobs, night):
    """Why this job cannot start now, or "" when it can."""
    if night and job.get("kind") != "night_project":
        return "night mode is on (only night_project jobs allowed)"
    running = running_jobs(jobs)
    if job.get("kind") == "open_source":
        n = sum(1 for j in running if j.get("kind") == "open_source")
        if n >= MAX_OPEN_SOURCE:
            return "open_source cap reached (%d running)" % MAX_OPEN_SOURCE
    if len(running) >= MAX_RUNNING:
        return "freecode cap reached (%d running)" % MAX_RUNNING
    return ""


def job_order(job):
    m = re.search(r"(\d+)$", str(job.get("id", "")))
    return (str(job.get("added", "")), int(m.group(1)) if m else 0, str(job.get("id", "")))


def open_jobs(jobs):
    return sorted([j for j in jobs if j.get("state") == "open"], key=job_order)


def pick_next(jobs, night):
    """Return (job, reason). job is None when the queue must wait."""
    opens = open_jobs(jobs)
    if not opens:
        return None, "no open jobs"
    first_reason = ""
    for job in opens:
        reason = block_reason(job, jobs, night)
        if not reason:
            return job, ""
        if not first_reason:
            first_reason = "oldest open job %s blocked: %s" % (job.get("id"), reason)
    return None, first_reason


def project_path(project, projects_root):
    project = str(project or "").strip()
    if not project:
        return ""
    if re.match(r"^[A-Za-z]:[\\/]", project) or project.startswith("/") or project.startswith("\\\\"):
        return project
    if "/" in project or "\\" in project:
        return project
    return os.path.join(str(projects_root), project)


def launch_lines(job, projects_root):
    folder = project_path(job.get("project", ""), projects_root)
    prompt = " ".join(str(job.get("prompt", "")).split())
    prompt = prompt.replace('"', '\\"')
    return [
        "  cd %s" % folder,
        '  freecode "%s"' % prompt,
    ]


# --------------------------------------------------------------- QUEUE.md

def wake_tail(queue_dir):
    path = Path(queue_dir) / "QUEUE.md"
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return ""
    for i, line in enumerate(lines):
        if re.match(r"^- \[(ready|sent)\]", line):
            return "\n".join(lines[i:]).rstrip() + "\n"
    return ""


def cell(text):
    return " ".join(str(text or "").split()).replace("|", "\\|")


def render_queue_md(data, queue_dir):
    jobs = data["jobs"]
    night = night_mode_on(queue_dir)
    job, reason = pick_next(jobs, night)
    lines = [
        "# Shared queue (ASUS PC)",
        "",
        "Generated from `jobs.json` by `queue_run.py`. Do not edit the table by hand; edit `jobs.json` or use `queue_run.py add`.",
        "",
        "| id | Job | Kind | Project | State | Owner | Result |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for j in sorted(jobs, key=job_order):
        lines.append("| %s | %s | %s | %s | %s | %s | %s |" % (
            cell(j.get("id")), cell(j.get("title")), cell(j.get("kind")),
            cell(j.get("project")), cell(j.get("state")), cell(j.get("owner")),
            cell(j.get("result")),
        ))
    lines.append("")
    if job:
        lines.append("Next job: %s" % job.get("id"))
    else:
        lines.append("Next job: wait (%s)" % cell(reason))
    lines.append("")
    body = "\n".join(lines) + "\n"
    tail = wake_tail(queue_dir)
    if tail:
        body += tail
    return body


def write_queue_md(data, queue_dir):
    path = Path(queue_dir) / "QUEUE.md"
    content = render_queue_md(data, queue_dir)
    old = ""
    if path.is_file():
        try:
            old = path.read_text(encoding="utf-8")
        except OSError:
            old = ""
    if old == content:
        return False
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(content, encoding="utf-8", newline="\n")
    os.replace(tmp, path)
    return True


# --------------------------------------------------------------- git helpers

def git(*args, cwd=None):
    return subprocess.run(
        ["git", *args],
        cwd=str(cwd or HERE),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )


def commit_and_push(message, queue_dir, push=True):
    repo = Path(queue_dir)
    if not (repo / ".git").exists():
        print("queue: no git repo in %s; files saved locally only" % repo)
        return 0
    r = git("add", "jobs.json", "QUEUE.md", cwd=repo)
    if r.returncode != 0:
        print("queue: git add failed: " + (r.stderr or r.stdout).strip())
        return 4
    r = git("commit", "-m", message, "--", "jobs.json", "QUEUE.md", cwd=repo)
    if r.returncode != 0:
        out = (r.stdout + r.stderr).lower()
        if "nothing to commit" in out or "no changes added" in out:
            return 0
        print("queue: git commit failed: " + (r.stderr or r.stdout).strip())
        return 4
    r = git("pull", "--rebase", "--quiet", cwd=repo)
    if r.returncode != 0:
        git("rebase", "--abort", cwd=repo)
        print("queue: pull --rebase failed. Local files are committed, not pushed.")
        return 2
    if not push:
        print("queue: committed locally, push skipped (--no-push)")
        return 0
    r = git("push", "--quiet", cwd=repo)
    if r.returncode != 0:
        print("queue: push failed. Local files are committed, not pushed.")
        print("queue: " + (r.stderr or r.stdout).strip())
        return 3
    return 0


# --------------------------------------------------------------- commands

def find_job(data, job_id):
    for j in data["jobs"]:
        if j.get("id") == job_id:
            return j
    return None


def cmd_add(args):
    if args.kind not in KINDS:
        print("error: --kind must be one of: " + ", ".join(KINDS))
        return 1
    if not args.title.strip():
        print("error: --title is required")
        return 1
    data = load_jobs(args.dir)
    job_id = args.id.strip() if args.id else ""
    if job_id:
        if find_job(data, job_id):
            print("error: job %s already exists" % job_id)
            return 1
    else:
        nums = [int(m.group(1)) for j in data["jobs"]
                for m in [re.search(r"(\d+)$", str(j.get("id", "")))] if m]
        job_id = "j-%d" % ((max(nums) if nums else 0) + 1)
    job = {
        "id": job_id,
        "title": args.title.strip(),
        "project": args.project.strip(),
        "kind": args.kind,
        "prompt": args.prompt.strip() if args.prompt else args.title.strip(),
        "state": "open",
        "added": args.added.strip() if args.added else now_iso(),
        "started": "",
        "finished": "",
        "owner": args.owner.strip(),
        "result": "",
        "notes": args.notes.strip() if args.notes else "",
    }
    data["jobs"].append(job)
    data["updated"] = now_iso()
    save_jobs(data, args.dir)
    write_queue_md(data, args.dir)
    print("queue: added %s (%s, %s)" % (job_id, job["kind"], job["project"]))
    if args.no_git:
        return 0
    return commit_and_push("queue: add %s - %s" % (job_id, job["title"][:60]), args.dir, push=not args.no_push)


def cmd_list(args):
    data = load_jobs(args.dir)
    jobs = sorted(data["jobs"], key=job_order)
    if args.json:
        sys.stdout.write(json.dumps(jobs, indent=2, ensure_ascii=False) + "\n")
        return 0
    if not jobs:
        print("list: no jobs")
        return 0
    for j in jobs:
        extra = j.get("result") or j.get("notes") or ""
        print("%-5s %-8s %-13s %-16s %s%s" % (
            j.get("id"), j.get("state"), j.get("kind"), j.get("project"),
            j.get("title"), ("  [" + extra + "]") if extra else "",
        ))
    return 0


def cmd_next(args):
    data = load_jobs(args.dir)
    night = night_mode_on(args.dir)
    job, reason = pick_next(data["jobs"], night)
    if not job:
        print("wait: %s" % reason)
        return 0
    print("next: %s" % job.get("id"))
    print("job: [%s] %s (%s, project %s)" % (
        job.get("kind"), job.get("title"), job.get("id"), job.get("project")))
    print("launch:")
    for line in launch_lines(job, args.projects_root):
        print(line)
    return 0


def cmd_start(args):
    data = load_jobs(args.dir)
    job = find_job(data, args.id)
    if not job:
        print("error: job %s not found" % args.id)
        return 1
    if job.get("state") != "open":
        print("error: job %s is %s, not open" % (args.id, job.get("state")))
        return 1
    night = night_mode_on(args.dir)
    reason = block_reason(job, data["jobs"], night)
    if reason:
        print("wait: %s" % reason)
        return 1
    job["state"] = "running"
    job["owner"] = args.owner.strip() if args.owner else default_owner()
    job["started"] = now_iso()
    data["updated"] = now_iso()
    save_jobs(data, args.dir)
    write_queue_md(data, args.dir)
    print("queue: started %s on %s" % (job["id"], job["owner"]))
    print("launch:")
    for line in launch_lines(job, args.projects_root):
        print(line)
    if args.no_git:
        return 0
    return commit_and_push("queue: start %s on %s" % (job["id"], job["owner"]), args.dir, push=not args.no_push)


def close_job(args, state):
    data = load_jobs(args.dir)
    job = find_job(data, args.id)
    if not job:
        print("error: job %s not found" % args.id)
        return 1
    if job.get("state") != "running":
        print("error: job %s is %s, not running" % (args.id, job.get("state")))
        return 1
    job["state"] = state
    job["finished"] = now_iso()
    if args.result is not None:
        job["result"] = args.result.strip()
    if args.notes is not None:
        job["notes"] = args.notes.strip()
    data["updated"] = now_iso()
    save_jobs(data, args.dir)
    write_queue_md(data, args.dir)
    print("queue: %s %s" % (job["id"], state))
    if args.no_git:
        return 0
    return commit_and_push("queue: %s %s" % (job["id"], state), args.dir, push=not args.no_push)


def cmd_finish(args):
    return close_job(args, "done")


def cmd_fail(args):
    return close_job(args, "failed")


def cmd_block(args):
    data = load_jobs(args.dir)
    job = find_job(data, args.id)
    if not job:
        print("error: job %s not found" % args.id)
        return 1
    if job.get("state") not in ("open", "running"):
        print("error: job %s is %s, not open or running" % (args.id, job.get("state")))
        return 1
    job["state"] = "blocked"
    job["finished"] = now_iso()
    if args.result is not None:
        job["result"] = args.result.strip()
    if args.notes is not None:
        job["notes"] = args.notes.strip()
    data["updated"] = now_iso()
    save_jobs(data, args.dir)
    write_queue_md(data, args.dir)
    print("queue: %s blocked" % args.id)
    if args.no_git:
        return 0
    return commit_and_push("queue: block %s" % args.id, args.dir, push=not args.no_push)


def cmd_status(args):
    data = load_jobs(args.dir)
    jobs = data["jobs"]
    write_queue_md(data, args.dir)
    night = night_mode_on(args.dir)
    counts = {s: 0 for s in STATES}
    for j in jobs:
        s = j.get("state", "")
        if s in counts:
            counts[s] += 1
    running = running_jobs(jobs)
    os_running = [j for j in running if j.get("kind") == "open_source"]
    print("status: night mode %s" % ("on" if night else "off"))
    print("status: open=%d running=%d done=%d failed=%d blocked=%d" % (
        counts["open"], counts["running"], counts["done"], counts["failed"], counts["blocked"]))
    print("status: freecode slots %d/%d used; open_source running %d/%d" % (
        len(running), MAX_RUNNING, len(os_running), MAX_OPEN_SOURCE))
    for j in running:
        print("status: running %s (%s, %s, owner %s)" % (
            j.get("id"), j.get("title"), j.get("kind"), j.get("owner") or "-"))
    job, reason = pick_next(jobs, night)
    if job:
        print("status: next %s (%s, %s)" % (job.get("id"), job.get("title"), job.get("kind")))
    else:
        print("status: wait (%s)" % reason)
    return 0


# --------------------------------------------------------------- main

def main(argv=None):
    ap = argparse.ArgumentParser(description="Fleet job queue runner (jobs.json + QUEUE.md).")
    ap.add_argument("--dir", default=str(HERE), help="queue folder with jobs.json and QUEUE.md")
    ap.add_argument("--projects-root", default=DEFAULT_PROJECTS_ROOT, help="folder that holds project folders")
    ap.add_argument("--no-git", "--write-only", dest="no_git", action="store_true", help="only write files")
    ap.add_argument("--no-push", action="store_true", help="commit locally, do not push")
    sub = ap.add_subparsers(dest="command")

    p_add = sub.add_parser("add", help="add an open job")
    p_add.add_argument("--title", required=True)
    p_add.add_argument("--project", required=True)
    p_add.add_argument("--kind", required=True, help="open_source | night_project | infra")
    p_add.add_argument("--prompt", help="freecode task text (default: title)")
    p_add.add_argument("--id")
    p_add.add_argument("--owner", default="")
    p_add.add_argument("--notes", default="")
    p_add.add_argument("--added", help="timestamp (default: now)")
    p_add.set_defaults(func=cmd_add)

    p_list = sub.add_parser("list", help="list all jobs")
    p_list.add_argument("--json", action="store_true")
    p_list.set_defaults(func=cmd_list)

    p_next = sub.add_parser("next", help="print the oldest allowed open job, or wait")
    p_next.set_defaults(func=cmd_next)

    p_start = sub.add_parser("start", help="claim a job and print the freecode launch line")
    p_start.add_argument("id")
    p_start.add_argument("--owner", default="")
    p_start.set_defaults(func=cmd_start)

    p_finish = sub.add_parser("finish", help="mark a running job done and free its slot")
    p_finish.add_argument("id")
    p_finish.add_argument("--result", default=None)
    p_finish.add_argument("--notes", default=None)
    p_finish.set_defaults(func=cmd_finish)

    p_fail = sub.add_parser("fail", help="mark a running job failed and free its slot")
    p_fail.add_argument("id")
    p_fail.add_argument("--result", default=None)
    p_fail.add_argument("--notes", default=None)
    p_fail.set_defaults(func=cmd_fail)

    p_block = sub.add_parser("block", help="mark an open or running job blocked")
    p_block.add_argument("id")
    p_block.add_argument("--result", default=None)
    p_block.add_argument("--notes", default=None)
    p_block.set_defaults(func=cmd_block)

    p_status = sub.add_parser("status", help="show caps, night mode and next job")
    p_status.set_defaults(func=cmd_status)

    args = ap.parse_args(argv)
    if not getattr(args, "func", None):
        ap.print_help()
        return 1
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
