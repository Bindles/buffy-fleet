#!/usr/bin/env python3
"""Read every project's rules/ folder and print one JSON summary per project.

Plain Python, stdlib only.

Reads rules/ROADMAP.md (Goal, Hours line, cards: - [ ] A7 title, files:, done when:)
and rules/TASKS.md (Now: <card id> <name> line and checkbox steps).

Never crashes on missing files or odd lines.

Usage:
  python rules_read.py                       # JSON for the projects in rules_projects.json
  python rules_read.py --projects FILE       # JSON for the projects in FILE
  python rules_read.py --project NAME=PATH   # one project, repeatable
  python rules_read.py --brief               # one line per project
"""

import argparse
import datetime
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_MANIFEST = HERE / "rules_projects.json"

CARD_RE = re.compile(r"^\s*[-*]\s*\[([ xX])\]\s*([A-Za-z]+[-_]?\d+)\b[\s:.\-]*(.*)$")
CHECK_RE = re.compile(r"^\s*[-*]\s*\[([ xX])\]\s*(.*)$")
GOAL_RE = re.compile(r"^\s*Goal\s*:\s*(.*)$", re.I)
HOURS_RE = re.compile(r"^\s*Hours\s*:\s*(\d+(?:\.\d+)?)\s+of\s+(\d+(?:\.\d+)?)", re.I)
FILES_RE = re.compile(r"^\s*files\s*:\s*(.*)$", re.I)
DONE_RE = re.compile(r"^\s*done\s+when\s*:\s*(.*)$", re.I)
NOW_RE = re.compile(r"^\s*Now\s*:\s*([A-Za-z]+[-_]?\d+)?\s*(.*)$", re.I)


def read_text(path):
    try:
        return Path(path).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def num(value):
    try:
        f = float(value)
    except (TypeError, ValueError):
        return 0
    return int(f) if f == int(f) else f


def parse_roadmap(text):
    """Return goal, hours line (done, total or None), cards list."""
    goal = ""
    hours = None
    cards = []
    cur = None
    for raw in str(text or "").splitlines():
        line = raw.rstrip()
        if not line.strip():
            continue
        if not goal:
            m = GOAL_RE.match(line)
            if m:
                goal = m.group(1).strip()
                continue
        if hours is None:
            m = HOURS_RE.match(line)
            if m:
                hours = (num(m.group(1)), num(m.group(2)))
                continue
        m = CARD_RE.match(line)
        if m:
            cur = {
                "id": m.group(2),
                "done": m.group(1).lower() == "x",
                "title": m.group(3).strip(),
                "files": "",
                "done_when": "",
            }
            cards.append(cur)
            continue
        if cur is not None:
            m = FILES_RE.match(line)
            if m:
                cur["files"] = m.group(1).strip()
                continue
            m = DONE_RE.match(line)
            if m:
                cur["done_when"] = m.group(1).strip()
                continue
            # Tolerate a wrapped title/description line.
            if line.startswith(" ") or line.startswith("\t"):
                extra = line.strip()
                if extra and not cur["files"] and not cur["done_when"]:
                    cur["title"] = (cur["title"] + " " + extra).strip()
    return goal, hours, cards


def parse_tasks(text):
    """Return now id, now title, steps list and the top unchecked step."""
    now_id = ""
    now_title = ""
    steps = []
    for raw in str(text or "").splitlines():
        line = raw.rstrip()
        if not line.strip():
            continue
        if not now_id and not now_title:
            m = NOW_RE.match(line)
            if m:
                now_id = (m.group(1) or "").strip()
                now_title = (m.group(2) or "").strip()
                continue
        m = CHECK_RE.match(line)
        if m:
            steps.append({"text": m.group(2).strip(), "done": m.group(1).lower() == "x"})
    top = next((s["text"] for s in steps if not s["done"]), "")
    return now_id, now_title, steps, top


def read_project(entry):
    """Read one project entry {name, path}. Always returns a full dict."""
    name = str(entry.get("name") or "")
    path = str(entry.get("path") or "")
    rules = Path(path) / "rules" if path else None
    roadmap_path = rules / "ROADMAP.md" if rules else None
    tasks_path = rules / "TASKS.md" if rules else None
    rules_path = rules / "RULES.md" if rules else None
    has_roadmap = bool(roadmap_path and roadmap_path.is_file())
    has_tasks = bool(tasks_path and tasks_path.is_file())
    goal = ""
    hours = None
    cards = []
    if has_roadmap:
        goal, hours, cards = parse_roadmap(read_text(roadmap_path))
    now_id = now_title = top = ""
    steps = []
    if has_tasks:
        now_id, now_title, steps, top = parse_tasks(read_text(tasks_path))

    total = len(cards)
    landed = [c for c in cards if c["done"]]
    opened = [c for c in cards if not c["done"]]

    # Current card: the one named in TASKS.md Now:, else the first open card.
    current = None
    if now_id:
        current = next((c for c in opened if c["id"].lower() == now_id.lower()), None)
    if current is None and opened:
        current = opened[0]

    if hours is not None:
        hours_done, hours_total = hours
        hours_source = "line"
        if hours_done == 0 and landed and total and hours_total:
            # Hours line is stale: estimate in proportion to landed cards.
            hours_done = round(hours_total * len(landed) / float(total), 1)
            hours_done = int(hours_done) if hours_done == int(hours_done) else hours_done
            hours_source = "estimate"
    else:
        hours_total = total
        hours_done = len(landed)
        hours_source = "cards"

    out_cards = []
    for c in cards:
        row = dict(c)
        if c["done"]:
            row["state"] = "landed"
        elif current is not None and c["id"] == current["id"]:
            row["state"] = "current"
        else:
            row["state"] = "open"
        out_cards.append(row)

    current_out = None
    if current is not None:
        current_out = {
            "id": current["id"],
            "title": current["title"],
            "files": current["files"],
            "done_when": current["done_when"],
            "steps_total": len(steps),
            "steps_done": sum(1 for s in steps if s["done"]),
            "top_step": top,
        }

    return {
        "name": name,
        "path": path,
        "has_rules": bool(rules_path and rules_path.is_file()),
        "has_roadmap": has_roadmap,
        "has_tasks": has_tasks,
        "goal": goal,
        "hours_total": hours_total,
        "hours_done": hours_done,
        "hours_source": hours_source,
        "cards_total": total,
        "cards_done": len(landed),
        "cards_open": len(opened),
        "current_card_id": current["id"] if current else "",
        "now_card_id": now_id,
        "now_card_title": now_title,
        "current_card": current_out,
        "top_step": top,
        "steps": steps,
        "cards": out_cards,
        "roadmap_md": read_text(roadmap_path) if has_roadmap else "",
        "tasks_md": read_text(tasks_path) if has_tasks else "",
        "rules_md": read_text(rules_path) if (rules_path and rules_path.is_file()) else "",
    }


def load_projects(manifest=None):
    """Load the project manifest (rules_projects.json). Bad or missing entries are kept empty."""
    path = Path(manifest) if manifest else DEFAULT_MANIFEST
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    items = data.get("projects") if isinstance(data, dict) else data
    if not isinstance(items, list):
        return []
    out = []
    for it in items:
        if isinstance(it, dict):
            out.append({"name": str(it.get("name") or ""), "path": str(it.get("path") or "")})
        elif isinstance(it, str):
            out.append({"name": Path(it).name, "path": it})
    return out


def read_all(entries):
    result = []
    for entry in entries or []:
        try:
            result.append(read_project(entry))
        except Exception as exc:  # never crash on one bad project
            result.append({
                "name": str((entry or {}).get("name") or ""),
                "path": str((entry or {}).get("path") or ""),
                "has_rules": False, "has_roadmap": False, "has_tasks": False,
                "goal": "", "hours_total": 0, "hours_done": 0, "hours_source": "cards",
                "cards_total": 0, "cards_done": 0, "cards_open": 0,
                "current_card_id": "", "now_card_id": "", "now_card_title": "",
                "current_card": None, "top_step": "", "steps": [], "cards": [],
                "roadmap_md": "", "tasks_md": "", "rules_md": "",
                "error": str(exc),
            })
    return result


def build(entries=None, manifest=None):
    if entries is None:
        entries = load_projects(manifest)
    projects = read_all(entries)
    return {
        "generated": datetime.datetime.now().astimezone().replace(microsecond=0).isoformat(),
        "projects": projects,
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description="Read rules/ folders and print JSON per project.")
    ap.add_argument("--projects", help="manifest file (default: rules_projects.json)")
    ap.add_argument("--project", action="append", default=[], metavar="NAME=PATH",
                    help="project entry, repeatable; replaces the manifest")
    ap.add_argument("--brief", action="store_true", help="one short line per project")
    args = ap.parse_args(argv)
    entries = None
    if args.project:
        entries = []
        for item in args.project:
            name, _, path = item.partition("=")
            entries.append({"name": name.strip(), "path": path.strip()})
    data = build(entries=entries, manifest=args.projects)
    if args.brief:
        for p in data["projects"]:
            print("%-14s cards %d/%d  hours %s/%s  now %s  top: %s" % (
                p["name"], p["cards_done"], p["cards_total"], p["hours_done"], p["hours_total"],
                (p["current_card"] or {}).get("id", "-"), p["top_step"] or "-"))
    else:
        sys.stdout.write(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
