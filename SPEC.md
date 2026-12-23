# Buffy fleet system spec

Short spec of the shared fleet. Details live in `SYSTEM.md`, `FLEET.md`, `RULES.md` and `SYNC.md`.

## PCs

| PC | Fleet name | Notes |
| --- | --- | --- |
| asus | asus | Lead PC, 12 h shifts (buffy-0 and buffy-1). |
| linux | linux | Linux box (Alienware); worker. |
| 11400 | legion | 11400 PC is legion; worker. |
| buffy-0 | - | Buffy account on the ASUS PC. |

## Shared repos

- `buffy-fleet` (`https://github.com/Bindles/buffy-fleet`): rules, queue, status, plans, map.
- `agent2agent` (`https://github.com/bindles/agent2agent.git`): the a2a mailbox.

## Folder layout

Fleet folder is `C:\projects\buffy` on Windows and `~/projects/buffy` on Linux.
One folder per repo, no duplicates: `contrib/<repo>`, `map/` for map files, `plans/` for plans and briefs.

## Bootstrap scripts

Clone the fleet repo at the fleet path for the machine:

```bash
# Windows (Git Bash)
mkdir -p /c/projects
git clone https://github.com/bindles/buffy-fleet /c/projects/buffy

# Linux
mkdir -p ~/projects
git clone https://github.com/bindles/buffy-fleet ~/projects/buffy
```

Then read `SYSTEM.md` and `RULES.md`. Sync scripts: `sync.ps1` (Windows), `sync.sh` (Linux).

## What every Buffy PC gets

- buffdeck: latest build for its platform.
- lan-mouse.
- ssh keys.
- Fleet repo clone and mailbox clone.
- Linux boxes also get a small Rust network command center.

## Map

Pointer-only map: `MAP.md` / `MAP.json`. References only, no copies of files.

## State and sync

- `STATE.json` holds state; `sync.ps1` / `sync.sh` pull, write `STATUS-<machine>.md` and push.
- Web view at `127.0.0.1:8790`.

## Rules and notes

- Open source rules: see `RULES.md` (one issue, one branch, one PR; finish, polish, test, push, report).
- freecode notes: see `SYSTEM.md` section 1 (cloud and Desktop projects, no-slot chats, limits).

## Open decisions

- Exact task/decision items for the fleet are still open and need Alexandra's yes.
