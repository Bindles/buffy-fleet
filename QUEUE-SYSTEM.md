# Queue system (QUEUE-SYSTEM.md)

The fleet job queue is one file, `jobs.json`, plus a small runner, `queue_run.py`.
`QUEUE.md` is the human table. The runner rewrites it from `jobs.json` on every change, so they never disagree.

## Files

| File | What it is |
| --- | --- |
| `jobs.json` | Jobs and their state. The single source of truth. |
| `QUEUE.md` | Human table, generated from `jobs.json`. Do not edit the table by hand. |
| `queue_run.py` | Runner: `add`, `list`, `next`, `start`, `finish`, `fail`, `status`. |
| `queue_watch.ps1` | Watcher for Task Scheduler every 5 minutes. |
| `queue_test.py` | Self-check in a temp folder. |
| `FREECODE.md` | The launch line that `start` prints. |

## jobs.json schema

```json
{
  "schema": 1,
  "updated": "2026-12-23T02:04:36+00:00",
  "jobs": [
    {
      "id": "j-6",
      "title": "ARTEX #1627 and #1580 CodeRabbit comments",
      "project": "ARTEX",
      "kind": "open_source",
      "prompt": "Address the CodeRabbit review comments on ARTEX pull requests #1627 and #1580.",
      "state": "open",
      "added": "2026-12-22T00:00:00-05:00",
      "started": "",
      "finished": "",
      "owner": "",
      "result": "",
      "notes": ""
    }
  ]
}
```

| Field | Meaning |
| --- | --- |
| `id` | Short job id, `j-N`. |
| `title` | One line job name. |
| `project` | Repo or project name under `C:\projects`, or a full path. |
| `kind` | `open_source`, `night_project` or `infra`. |
| `prompt` | Task text sent to freecode. |
| `state` | `open`, `running`, `done`, `failed` or `blocked`. |
| `added` | Time the job joined the queue (ISO 8601). |
| `started` | Time the job was claimed. |
| `finished` | Time the job ended. |
| `owner` | PC that runs the job (`asus`, `legion`, ...). |
| `result` | Branch, commit, PR link or error text. |
| `notes` | Free text. |

## Limits

- At most 1 `open_source` job running across the fleet.
- At most 2 freecode runs at a time (all running jobs).
- Night mode: when `NIGHT.md` has `night mode: on` or `STATE.json` has `"night_mode": true`, only `night_project` jobs may start. Everything else waits.

## Commands

Run from the fleet folder (`C:\projects\buffy`). Every command accepts `--dir DIR` to use another folder, `--no-git` to write files only, and `--no-push` to commit without pushing. By default changes to `jobs.json` and `QUEUE.md` are committed and pushed.

```bash
python queue_run.py add --title "Fix issue 12" --project myrepo --kind open_source --prompt "Fix issue 12 and open a PR"
python queue_run.py list
python queue_run.py next
python queue_run.py start j-6 --owner asus
python queue_run.py finish j-6 --result "branch fix-12, PR https://github.com/..."
python queue_run.py fail j-6 --result "error text"
python queue_run.py status
```

- `next` picks the oldest `open` job allowed now. It prints `next: <id>` with the launch line, or `wait: <reason>`.
- `start <id>` claims the job (`state` running, `owner`, `started`) and prints the freecode launch line: open the project folder and run `freecode "<prompt>"`. It refuses a job that is not `open` or not allowed now.
- `finish <id>` marks the job `done` and frees its slot.
- `fail <id>` marks the job `failed` and frees its slot.
- `status` shows night mode, state counts, slot use and the next job.

## How to add a job

```bash
python C:\projects\buffy\queue_run.py add \
  --title "Short job name" \
  --project projmap \
  --kind night_project \
  --prompt "Task text for freecode" \
  --notes "Where it came from"
```

`kind` must be `open_source`, `night_project` or `infra`. If `--prompt` is left out, the title is used as the prompt. `QUEUE.md` updates on the same run.

## Watcher (Windows Task Scheduler every 5 minutes)

`queue_watch.ps1` runs `status`, then `next`. If a slot is free and a job is allowed, it runs `start <id>` and prints the launch line. When night mode is on, it only starts `night_project` jobs. Use `-NoClaim` to print only, and `-Machine <pc>` to set the owner.

Register (not registered yet):

```powershell
schtasks /Create /TN "BuffyQueueWatch" /SC MINUTE /MO 5 /TR "C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe -NoProfile -ExecutionPolicy Bypass -File C:\projects\buffy\queue_watch.ps1" /F
```

Check, run once now, or remove:

```powershell
schtasks /Query /TN "BuffyQueueWatch" /V /FO LIST
schtasks /Run /TN "BuffyQueueWatch"
schtasks /Delete /TN "BuffyQueueWatch" /F
```

## Self-check

```bash
python C:\projects\buffy\queue_test.py
```

Runs on a temp folder. No real `STATE.json` or `jobs.json` is touched. Covers add and list, both caps, start claims once, finish frees the slot, night mode blocks `open_source`, and `QUEUE.md` stays in sync.
