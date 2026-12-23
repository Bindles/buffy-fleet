# USAGE: how every Buffy box spends its work time

One copy for the whole fleet. Every box syncs this repo (sync.ps1 / sync.sh every 5 min) and reads this file. If it disagrees with anything else, the newest line here wins.

## 1. Freecode first on project work
- For Nick's projects, start a freecode agent first, in the project folder, and send the task into freecode itself. Do not do the work as shell commands next to it. The routine and prompt template are in FREECODE.md.
- Keep Freebuff (any harness) for planning, review, merges, PRs and anything that needs judgement.
- Freecode runs cost no Freebuff hours. Freebuff chat slots are the scarce thing.

## 2. Where freecode runs
- Windows PCs: freecode CLI, `freecode` then `freecode login`. A tested copy of the ASUS CLI (Windows x64, 0.1.0-rc.1993) is kept privately at `bindlez/freecode-cli-backup`, release `v0.1.0-rc.1993-win-x64`, asset `freecode-cli-backup.zip`, sha256 `531a0c9c4f57b4f6dfbfdc767d9d9e2419c1bba4473fa068621b4c2f793f3966`. Restore steps are in the README inside the zip. Restore into a fresh prefix and leave any existing install alone; never update, move or delete a running ASUS install. Node LTS 22.18 or later is needed for the npm wrapper; the payload's freecode.exe also runs on its own.
- Linux boxes: no freecode CLI. Use https://freecode.sh/app in a browser, or freecode Desktop for Linux.
- A cloud Freebuff chat runs on a Linux VM, not on the PC. It cannot install anything or see files on the PC. Install work must run in a local project chat on that PC.

## 3. Limits
- The freecode account has a cap on concurrent runs. Five windows at once hit it ("All runs are busy").
- How many to open: start one run in one window. Add a second, a third and so on until a new one says "All runs are busy". That number is your cap for now. Keep that many running, and the moment one finishes send the next issue into that window. Never flood past the cap.
- Open source (Nick, 22:28 ET): no NEW open source work is added. No new issues, repos or jobs are picked. The only open source work left is our own fixes already in flight: get each one added to the queue, pushed, PR opened, kept alive and followed to merged or closed. Flag anything stale. No fix and no PR is wasted or left stale. One job at a time. The rest of the work time goes to Nick's projects.

## 4. Accounts and limits
- Never switch GitHub accounts or tokens to get around a rate limit. Wait it out.
- A clean repo transfer from one of Nick's own accounts to another is fine.

## 5. Night mode
- Nick turns night mode on when he sleeps. While it is on: 1 or 2 chats busy, only his six projects: buffdeck, Codefield, projmap, fitnessx, orbit, iron. No open source work at night.
- No texts to Nick unless something is broken or needs his hands. Short report when he is up.

## 6. Night mode per box
- The six projects live on different PCs. Each box runs the night chats for the projects it holds, one or two chats at a time. Record which project lives where in MAP.md.

## 7. Freebuff session cap
- The ASUS refuses a new chat with "sessions_in_use" when its model sessions are full. That is normal: wait for a running chat to end, then send the queued step.
