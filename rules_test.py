#!/usr/bin/env python3
"""Self-check for the rules framework (rules_read.py, rules_queue.py, rules_site.py).

Builds a sample tree of 2 projects in a temp folder, reads, queues, lands a card, reruns,
and checks the counts and the HTML. No real project or queue is touched.

Usage:
  python rules_test.py
"""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
READ = HERE / "rules_read.py"
QUEUE = HERE / "rules_queue.py"
SITE = HERE / "rules_site.py"
FAILS = []


def check(name, ok, detail=""):
    if ok:
        print("PASS " + name)
    else:
        print("FAIL " + name + (": " + detail if detail else ""))
        FAILS.append(name)


def run(script, *args, cwd=None):
    r = subprocess.run([sys.executable, str(script)] + list(args), capture_output=True,
                       text=True, encoding="utf-8", errors="replace", cwd=str(cwd or HERE))
    return r.returncode, r.stdout + r.stderr


ROADMAP_ONE = """# Roadmap: alpha

Goal: make alpha small and testable.
Hours: 0 of 10 done

## Cards

- [ ] A1 Parser basics
  Parse the input file and print counts.
  files: alpha.py, tests/test_alpha.py
  done when: `python alpha.py sample.txt` prints 3 lines.

- [ ] A2 Writer
  Write the summary file.
  files: alpha.py
  done when: `python alpha.py --write` creates out.txt.

- [ ] B1 CLI help
  Show help text.
  files: alpha.py
  done when: `python alpha.py --help` exits 0.
"""

ROADMAP_TWO = """# Roadmap: beta

Goal: beta docs.
Hours: 0 of 5 done

## Cards

- [x] A1 First card
  Already done.
  files: README.md
  done when: README has a run section.

- [ ] A2 Second card
  Add the config docs.
  files: README.md, config.md
  done when: config.md has all keys.
"""

TASKS_ONE = """Now: A1 Parser basics

- [ ] Read rules/RULES.md and alpha.py.
- [ ] Write the failing test.
- [ ] Add the parser.
- [ ] Run the tests.
"""

TASKS_TWO = """Now: A2 Second card

- [x] Read README.md.
- [ ] Write config.md.
"""


def write(p, text):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8", newline="\n")


def main():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        fleet = root / "fleet"
        fleet.mkdir()
        alpha = root / "projects" / "alpha"
        beta = root / "projects" / "beta"
        gamma = root / "projects" / "gamma-missing"  # no rules/ at all
        write(alpha / "rules" / "ROADMAP.md", ROADMAP_ONE)
        write(alpha / "rules" / "TASKS.md", TASKS_ONE)
        write(alpha / "rules" / "RULES.md", "# Rules for alpha\n\n- Tests first.\n")
        write(beta / "rules" / "ROADMAP.md", ROADMAP_TWO)
        write(beta / "rules" / "TASKS.md", TASKS_TWO)
        write(beta / "rules" / "RULES.md", "# Rules for beta\n\n- Docs are the spec.\n")
        write(fleet / "PROJECT-RULES.md", "# PROJECT-RULES\n\n- sample\n")
        manifest = fleet / "rules_projects.json"
        manifest.write_text(json.dumps({"projects": [
            {"name": "alpha", "path": str(alpha)},
            {"name": "beta", "path": str(beta)},
            {"name": "gamma", "path": str(gamma)},
        ]}), encoding="utf-8")
        # odd line tolerance: junk lines in a copy
        odd = root / "projects" / "odd"
        write(odd / "rules" / "ROADMAP.md", "Goal:\nHours: ?\n- [ ] not a card\n- [ ] C1 Late title\n  files: x\n  done when: y\n")
        write(odd / "rules" / "TASKS.md", "random text\n- [x] done one\n- [ ] todo one\n")

        # 1. read: counts before landing
        code, out = run(READ, "--projects", str(manifest))
        check("read exits 0", code == 0, out)
        data = json.loads(out)
        by = {p["name"]: p for p in data["projects"]}
        a, b, g = by.get("alpha", {}), by.get("beta", {}), by.get("gamma", {})
        check("alpha hours 0/10", (a.get("hours_done"), a.get("hours_total")) == (0, 10), str(a.get("hours_done")))
        check("alpha 3 open, 0 landed", (a.get("cards_done"), a.get("cards_open"), a.get("cards_total")) == (0, 3, 3))
        check("alpha current card A1", (a.get("current_card") or {}).get("id") == "A1", str(a.get("current_card")))
        check("alpha top step is the first unchecked",
              a.get("top_step") == "Read rules/RULES.md and alpha.py.", str(a.get("top_step")))
        check("alpha card fields parsed",
              a["cards"][0]["files"] == "alpha.py, tests/test_alpha.py"
              and "prints 3 lines" in a["cards"][0]["done_when"], str(a["cards"][0]))
        check("beta 1 landed, 1 open", (b.get("cards_done"), b.get("cards_open")) == (1, 1), str(b.get("cards_done")))
        check("beta current card A2, skips done step",
              (b.get("current_card") or {}).get("id") == "A2" and b.get("top_step") == "Write config.md.",
              str(b.get("top_step")))
        check("gamma missing rules does not crash",
              g.get("has_roadmap") is False and g.get("cards_total") == 0 and g.get("current_card") is None)
        code, out = run(READ, "--project", "odd=%s" % odd, "--project", "nope=%s" % (root / "nope"))
        check("odd lines and missing folder tolerated", code == 0, out)
        od = json.loads(out)["projects"][0]
        check("odd card C1 parsed, top step todo one",
              od["cards_total"] == 1 and od["cards"][0]["id"] == "C1" and od["top_step"] == "todo one",
              json.dumps(od)[:300])

        # 2. queue: add, rerun no duplicates, dry-run writes nothing
        qdir = root / "queue"
        qdir.mkdir()
        code, out = run(QUEUE, "--dir", str(qdir), "--projects", str(manifest), "--dry-run", "--no-git",
                        "--owner", "asus")
        check("queue dry-run exits 0 and writes nothing",
              code == 0 and not (qdir / "jobs.json").exists(), out)
        check("queue dry-run reports 2 adds", out.count("rules_queue: add") == 2, out)
        code, out = run(QUEUE, "--dir", str(qdir), "--projects", str(manifest), "--no-git", "--owner", "asus")
        check("queue add exits 0", code == 0, out)
        jobs = json.loads((qdir / "jobs.json").read_text(encoding="utf-8"))["jobs"]
        check("queue has 2 night_project jobs", len(jobs) == 2 and all(j["kind"] == "night_project" for j in jobs),
              str(jobs))
        check("queue prompt says tick step, tick roadmap, move next card",
              all("top unchecked step" in j["prompt"] and "rules/ROADMAP.md" in j["prompt"]
                  and "next card" in j["prompt"] for j in jobs),
              jobs[0]["prompt"] if jobs else "")
        check("queue job project paths set", {j["project"] for j in jobs} == {str(alpha), str(beta)})
        check("gamma with no rules gets no job", all("gamma" not in j["project"] for j in jobs))
        code, out = run(QUEUE, "--dir", str(qdir), "--projects", str(manifest), "--no-git", "--owner", "asus")
        jobs2 = json.loads((qdir / "jobs.json").read_text(encoding="utf-8"))["jobs"]
        check("queue rerun adds no duplicates", code == 0 and len(jobs2) == 2 and "keep alpha" in out, out)
        # duplicate guard: inject an extra open job for beta, plus a bad prompt on alpha
        jobs2.append({"id": "j-9", "title": "beta dup", "project": str(beta), "kind": "night_project",
                      "prompt": "old", "state": "open", "added": "2027-01-01T00:00:00", "started": "",
                      "finished": "", "owner": "", "result": "", "notes": ""})
        jobs2[0]["prompt"] = "old prompt"
        (qdir / "jobs.json").write_text(json.dumps({"schema": 1, "updated": "", "jobs": jobs2}), encoding="utf-8")
        code, out = run(QUEUE, "--dir", str(qdir), "--projects", str(manifest), "--no-git", "--owner", "asus")
        jobs3 = json.loads((qdir / "jobs.json").read_text(encoding="utf-8"))["jobs"]
        opens = [j for j in jobs3 if j["state"] == "open"]
        check("queue removes duplicate and refreshes prompt",
              code == 0 and len(opens) == 2 and len(jobs3) == 3
              and next(j for j in jobs3 if j["id"] == "j-9")["state"] == "blocked"
              and all("top unchecked step" in j["prompt"] for j in opens),
              out)

        # 3. land a card in alpha: tick A1, tick its steps, move A2 into TASKS.md, update Hours
        landed_roadmap = ROADMAP_ONE.replace("- [ ] A1 Parser basics", "- [x] A1 Parser basics") \
            .replace("Hours: 0 of 10 done", "Hours: 3 of 10 done")
        write(alpha / "rules" / "ROADMAP.md", landed_roadmap)
        write(alpha / "rules" / "TASKS.md",
              "Now: A2 Writer\n\n- [ ] Read alpha.py --write.\n- [ ] Add writer.\n- [ ] Run the tests.\n")
        code, out = run(READ, "--projects", str(manifest))
        by2 = {p["name"]: p for p in json.loads(out)["projects"]}
        a2 = by2["alpha"]
        check("after landing: alpha 1 landed, 2 open, hours 3/10",
              (a2["cards_done"], a2["cards_open"], a2["hours_done"], a2["hours_total"]) == (1, 2, 3, 10),
              str((a2["cards_done"], a2["cards_open"], a2["hours_done"], a2["hours_total"])))
        check("after landing: alpha current card is A2, A1 is landed",
              (a2["current_card"] or {}).get("id") == "A2"
              and a2["cards"][0]["state"] == "landed"
              and a2["cards"][1]["state"] == "current"
              and a2["top_step"] == "Read alpha.py --write.", str(a2.get("top_step")))
        check("landing does not add a new job", len(json.loads((qdir / "jobs.json").read_text())["jobs"]) == 3)
        # stale hours line: ticking a card without updating Hours estimates hours
        write(alpha / "rules" / "ROADMAP.md", ROADMAP_ONE.replace("- [ ] A1 Parser basics", "- [x] A1 Parser basics"))
        code, out = run(READ, "--project", "alpha=%s" % alpha)
        st = json.loads(out)["projects"][0]
        check("stale Hours line is estimated from landed cards",
              st["cards_done"] == 1 and st["hours_done"] == 3.3 and st["hours_source"] == "estimate",
              str((st["hours_done"], st["hours_source"])))

        # 4. site: build twice, check HTML
        outdir = root / "rules-site"
        code, out = run(SITE, "--out", str(outdir), "--projects", str(manifest))
        check("site build exits 0", code == 0, out)
        names = {p.name for p in outdir.iterdir()}
        check("site files exist", {"index.html", "rules.html", "style.css", "alpha.html", "beta.html",
                                   "gamma.html"} <= names, str(sorted(names)))
        index = (outdir / "index.html").read_text(encoding="utf-8")
        page_a = (outdir / "alpha.html").read_text(encoding="utf-8")
        page_r = (outdir / "rules.html").read_text(encoding="utf-8")
        check("index lists all projects and totals",
              all(t in index for t in ("alpha", "beta", "gamma", "beta.html", "alpha.html"))
              and "2 / 5" in index, "")
        check("alpha page shows landed and open counts and hours",
              "1 / 3" in page_a and "3.3 / 10 h" in page_a, "")
        check("current card is highlighted on alpha page",
              'class="card current"' in page_a and "current card" in page_a and "A2" in page_a, "")
        check("A1 is marked landed", 'class="card landed"' in page_a and "A1" in page_a)
        check("beta page shows 1 / 2 landed and A2 current",
              "1 / 2" in (outdir / "beta.html").read_text(encoding="utf-8")
              and 'class="card current"' in (outdir / "beta.html").read_text(encoding="utf-8"), "")
        check("rules page has PROJECT-RULES text and project RULES.md",
              "PROJECT-RULES" in page_r and "Tests first" in page_r and "Docs are the spec" in page_r)
        check("dark style present", "prefers-color-scheme" not in page_a and "#0a0b0d" in (outdir / "style.css").read_text())
        check("html escapes odd content", "<script" not in page_a)

        # 5. rerun site after a second landing: counts move
        write(beta / "rules" / "ROADMAP.md", ROADMAP_TWO.replace("- [ ] A2 Second card", "- [x] A2 Second card")
              .replace("Hours: 0 of 5 done", "Hours: 5 of 5 done"))
        code, out = run(SITE, "--out", str(outdir), "--projects", str(manifest))
        page_b = (outdir / "beta.html").read_text(encoding="utf-8")
        index2 = (outdir / "index.html").read_text(encoding="utf-8")
        check("site rebuild after second landing moves counts",
              code == 0 and "2 / 2" in page_b and "5 / 5 h" in page_b and "3 / 5" in index2, out)

    print("")
    if FAILS:
        print("FAILED: %d check(s): %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("ALL CHECKS PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
