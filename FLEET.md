# Buffy fleet folder

Alexandra has 3 PCs: 2 Windows and 1 Linux. Every Buffy PC (asus, legion, linux) uses the same folder layout and pulls the same system from git, so rules and briefs are identical everywhere.

## Fleet folder path per machine

| PC | OS | Fleet folder | Notes |
| --- | --- | --- | --- |
| asus | Windows | `C:\Project\buffy` | Lead PC (buffy-0 and buffy-1, 12 h shifts). |
| legion = 11400 | Windows | `C:\Project\buffy` | One PC with two names: buffy-legion and buffy-11400 are the same agent. |
| linux (AW) | Linux | `~/projects/buffy` | Alienware Linux PC, buffy-linux / chicken. |

## Layout inside the fleet folder

```
buffy/
  RULES.md      open source rules + leader rules
  SYSTEM.md     whole system: freecode, no-slot cloud chats, rules, repo picking, PR steps, a2a mailbox
  FLEET.md      this file
  QUEUE.md      shared work list, in order
  STATUS.md     where each PC and job stands right now
  LEADER.md     which PC leads and the heartbeat time
  COMMANDS.md   exact commands (voice.py, move-project.py, a2a, heartbeat)
  WAKE-PLAN.md  current wake plan (wake-on-LAN in buffdeck, tool lists, per-PC state)
  contrib/      cloned open source repos, one folder per repo: contrib/<repo>
  map/          repo map and index files
  plans/        plans and briefs
```

## How any Buffy sets up the fleet folder

1. Clone the repo:

```bash
git clone https://github.com/bindles/buffy-fleet
```

2. Put it at the fleet path for your machine:
   - Windows: `C:\Project\buffy`
   - Linux: `~/projects/buffy`

```bash
# Windows (Git Bash)
mkdir -p /c/Project
git clone https://github.com/bindles/buffy-fleet /c/Project/buffy

# Linux
mkdir -p ~/projects
git clone https://github.com/bindles/buffy-fleet ~/projects/buffy
```

3. Read `SYSTEM.md` and `RULES.md` before any work.

## Working rules

1. Pull before work:

```bash
cd C:\Project\buffy      # or ~/projects/buffy
git pull --rebase
```

2. Do the work. Keep repos in `contrib/<repo>`, one clone per repo.
3. Commit and push `STATUS.md`, `QUEUE.md` updates and reports:

```bash
git add STATUS.md
git commit -m "status: <pc> - <short note>"
git pull --rebase
git push
```

4. Do not commit `wake.log` or scratch files (`.gitignore` skips them).
5. No keys, tokens or secrets in this repo.
6. Never force-push the shared branch. Pull with `--rebase`, then push.
