# Fleet sync (SYNC.md)

One command per machine keeps the fleet repo and the a2a mailbox in step.
Each machine runs `sync.ps1` (Windows) or `sync.sh` (Linux) on a timer.
It uses only git, plain files and the mailbox. It does not touch apps, settings or the screen.

## What one sync does

1. Pulls the fleet repo with `git pull --rebase`. If the folder has local changes, it skips the pull cleanly.
2. Pulls the a2a mailbox clone the same way. If the clone has local changes or is missing, it skips cleanly.
3. Writes `STATUS-<machine>.md` in the fleet repo with:
   - machine name
   - local time
   - heartbeat (the `heartbeat:` time from `LEADER.md`, else the local time)
   - current job (the `Next job:` line from `QUEUE.md`, else `unknown`)
   - open PR links (from `gh search prs --author @me --state open`, else `none`)
4. Commits only `STATUS-<machine>.md` and pushes it. If the push is rejected, it does `git pull --rebase` and retries the push once.
5. Prints a short result: what was pulled, what was pushed, and any error. Exit code 0 = ok, 1 = error.

## Locations and names

| Setting | Windows (ASUS) | Linux |
| --- | --- | --- |
| Fleet repo (`FLEET_REPO`) | folder of `sync.ps1` = `C:\projects\buffy` | folder of `sync.sh` = the clone, e.g. `~/projects/buffy` |
| Mailbox (`FLEET_MAILBOX`) | `%USERPROFILE%\agent2agent` (`C:\Users\B1NDL\agent2agent`) | `$A2A_HUB`, else `~/agent2agent`, else `~/Projects/agent2agent` |
| Machine (`FLEET_MACHINE`) | host name up to the first `-`, lower case (`ASUS-TUF-Z790` -> `asus`) | same (`legion-...` -> `legion`) |
| Current job (`FLEET_JOB`) | `Next job:` in `QUEUE.md` | same |
| Open PRs (`FLEET_PRS`) | `gh search prs` for the logged-in gh user | same |

Set `FLEET_MACHINE=legion` (or `aurora13`) in the timer environment when the host name does not start with the fleet name.
`FLEET_PRS` can be set to a list of links, one per line, to skip the gh lookup.

## Run it by hand

Windows (PowerShell or Git Bash):

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File C:\projects\buffy\sync.ps1
```

Linux:

```bash
~/projects/buffy/sync.sh
```

Example output:

```
sync asus 2026-12-23T10:05:00-0500
fleet pull: ok (2 new commits)
mailbox pull: ok (up to date)
status: wrote STATUS-asus.md
push: ok
pushed: yes
```

## Every 5 minutes on Windows (Task Scheduler)

Register the task (one line, cmd or PowerShell):

```powershell
schtasks /Create /TN "BuffyFleetSync" /SC MINUTE /MO 5 /TR "C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe -NoProfile -ExecutionPolicy Bypass -File C:\projects\buffy\sync.ps1" /F
```

Check, run once now, or remove:

```powershell
schtasks /Query /TN "BuffyFleetSync" /V /FO LIST
schtasks /Run /TN "BuffyFleetSync"
schtasks /Delete /TN "BuffyFleetSync" /F
```

The task runs as the logged-in user, so git and gh use the same saved login as the shell.
To set a different machine name on Windows, make a small `.cmd` wrapper that sets `FLEET_MACHINE=legion` (or `aurora13`) and then calls `sync.ps1`; point `/TR` at that `.cmd`.

## Every 5 minutes on Linux (systemd timer)

User timer files in `~/.config/systemd/user/`:

`buffy-sync.service`:

```ini
[Unit]
Description=Buffy fleet sync

[Service]
Type=oneshot
Environment=FLEET_MACHINE=linux
ExecStart=%h/buffy-fleet/sync.sh
```

`buffy-sync.timer`:

```ini
[Unit]
Description=Buffy fleet sync every 5 minutes

[Timer]
OnBootSec=1min
OnCalendar=*:0/5
Persistent=true

[Install]
WantedBy=timers.target
```

Enable it:

```bash
systemctl --user daemon-reload
systemctl --user enable --now buffy-sync.timer
systemctl --user list-timers buffy-sync.timer
journalctl --user -u buffy-sync.service -n 20
```

To run the timer when the user is not logged in: `sudo loginctl enable-linger $USER`.

## Every 5 minutes on Linux (cron line)

Same effect, if you prefer cron (`crontab -e`):

```cron
*/5 * * * * FLEET_MACHINE=legion /home/<user>/buffy-fleet/sync.sh >> /home/<user>/buffy-fleet/sync.log 2>&1
```

## Notes

- The git commit uses the machine's saved git user name and email. Set `git config --global user.name` and `user.email` once on each machine.
- Two machines never write the same `STATUS-<machine>.md`, so rebase merges stay clean.
- The sync does not register timers by itself. Register the task or timer only with Alexandra's yes.
