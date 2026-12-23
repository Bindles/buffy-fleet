#!/usr/bin/env python3
"""Self-check for the fleet job queue. Runs in a temp folder; no real state is touched.

Usage:
  python queue_test.py
"""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUNNER = HERE / "queue_run.py"
sys.path.insert(0, str(HERE))
import queue_run  # noqa: E402

FAILS = []


def check(name, ok, detail=""):
    if ok:
        print("PASS " + name)
    else:
        print("FAIL " + name + (": " + detail if detail else ""))
        FAILS.append(name)


def run(folder, *args):
    cmd = [sys.executable, str(RUNNER), "--dir", str(folder), "--no-git",
           "--projects-root", str(folder / "projects")] + list(args)
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, r.stdout + r.stderr


def jobs_of(folder):
    return json.loads((folder / "jobs.json").read_text(encoding="utf-8"))["jobs"]


def job(folder, jid):
    for j in jobs_of(folder):
        if j["id"] == jid:
            return j
    return None


def queue_in_sync(folder):
    data = queue_run.load_jobs(folder)
    return (folder / "QUEUE.md").read_text(encoding="utf-8") == queue_run.render_queue_md(data, folder)


def main():
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        (folder / "projects").mkdir()

        # 1. add and list
        code, out = run(folder, "add", "--title", "OS one", "--project", "repo-a",
                        "--kind", "open_source", "--prompt", "Fix issue 1", "--added", "2026-12-22T01:00:00")
        code2, out2 = run(folder, "add", "--title", "Infra one", "--project", "infra-a",
                          "--kind", "infra", "--prompt", "Do infra", "--added", "2026-12-22T02:00:00")
        code3, out3 = run(folder, "add", "--title", "OS two", "--project", "repo-b",
                          "--kind", "open_source", "--added", "2026-12-22T03:00:00")
        code4, out4 = run(folder, "add", "--title", "Infra two", "--project", "infra-b",
                          "--kind", "infra", "--added", "2026-12-22T04:00:00")
        code5, out5 = run(folder, "add", "--title", "Night one", "--project", "projmap",
                          "--kind", "night_project", "--added", "2026-12-22T05:00:00")
        check("add exits 0", all(c == 0 for c in (code, code2, code3, code4, code5)),
              out + out2 + out3 + out4 + out5)
        code, listing = run(folder, "list")
        check("list shows all jobs", code == 0 and all(t in listing for t in
              ("OS one", "Infra one", "OS two", "Infra two", "Night one")), listing)
        j1 = job(folder, "j-1")
        fields = ("id", "title", "project", "kind", "prompt", "state", "added",
                  "started", "finished", "owner", "result", "notes")
        check("schema has all fields", j1 is not None and all(f in j1 for f in fields))
        check("new job is open", j1 is not None and j1["state"] == "open")
        check("QUEUE.md in sync after add", queue_in_sync(folder))

        # 2. next respects both caps
        code, out = run(folder, "next")
        check("next picks oldest open job", code == 0 and out.startswith("next: j-1"), out)
        code, out = run(folder, "start", "j-1")
        check("start claims job", code == 0 and job(folder, "j-1")["state"] == "running", out)
        check("start sets owner and started",
              bool(job(folder, "j-1")["owner"]) and bool(job(folder, "j-1")["started"]))
        check("start prints freecode launch line", "freecode \"Fix issue 1\"" in out, out)
        code, out = run(folder, "start", "j-1")
        check("start claims only once", code != 0 and job(folder, "j-1")["state"] == "running", out)

        code, out = run(folder, "next")
        check("open_source cap skips second open_source", code == 0 and out.startswith("next: j-2"), out)
        code, out = run(folder, "start", "j-2")
        check("start infra job with one open_source running", code == 0, out)
        code, out = run(folder, "next")
        check("freecode cap 2 gives wait", code == 0 and out.startswith("wait:"), out)
        code, out = run(folder, "start", "j-4")
        check("start blocked at 2 running", code != 0 and job(folder, "j-4")["state"] == "open", out)

        # 3. finish frees the slot
        code, out = run(folder, "finish", "j-2", "--result", "branch: main, commit abc123")
        check("finish marks done", code == 0 and job(folder, "j-2")["state"] == "done"
              and bool(job(folder, "j-2")["finished"]), out)
        code, out = run(folder, "next")
        check("finish frees slot; picks oldest allowed (j-4, j-3 still open_source cap)",
              code == 0 and out.startswith("next: j-4"), out)
        code, out = run(folder, "next")
        check("open_source still capped after finish", "next: j-3" not in out, out)
        code, out = run(folder, "fail", "j-1", "--result", "error: test")
        check("fail marks failed and frees slot", code == 0 and job(folder, "j-1")["state"] == "failed", out)
        code, out = run(folder, "next")
        check("open_source slot free again", code == 0 and out.startswith("next: j-3"), out)

        # 4. night mode blocks open_source (STATE.json and NIGHT.md)
        (folder / "STATE.json").write_text(json.dumps({"night_mode": True}), encoding="utf-8")
        code, out = run(folder, "next")
        check("night mode blocks open_source in state; picks night_project",
              code == 0 and out.startswith("next: j-5"), out)
        code, out = run(folder, "start", "j-3")
        check("night mode blocks open_source start", code != 0 and job(folder, "j-3")["state"] == "open", out)
        code, out = run(folder, "start", "j-5")
        check("night_project allowed in night mode", code == 0 and job(folder, "j-5")["state"] == "running", out)
        code, out = run(folder, "next")
        check("night mode blocks infra too", code == 0 and out.startswith("wait:"), out)

        (folder / "STATE.json").unlink()
        (folder / "NIGHT.md").write_text("night mode: on\n", encoding="utf-8")
        code, out = run(folder, "start", "j-4")
        check("NIGHT.md night mode blocks infra", code != 0 and job(folder, "j-4")["state"] == "open", out)
        (folder / "NIGHT.md").write_text("night mode: off\n", encoding="utf-8")
        code, out = run(folder, "next")
        check("night mode off allows open_source again", code == 0 and out.startswith("next: j-3"), out)

        # 5. QUEUE.md stays in sync
        code, out = run(folder, "status")
        check("QUEUE.md in sync after all changes", queue_in_sync(folder), out)
        check("status exits 0 and reports caps", code == 0 and "freecode slots" in out, out)
        check("QUEUE.md in sync after status", queue_in_sync(folder))

    print("")
    if FAILS:
        print("FAILED: %d check(s): %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("ALL CHECKS PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
