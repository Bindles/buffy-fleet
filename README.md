# C:\projects\buffy

One shared commands and memory folder for both Buffys on the ASUS PC:
buffy-0 (bindlez@gmail.com) and buffy-1 (alexandradibona@gmail.com).
They are the same lead, 12 hours each. The folder is the memory, not the chat.
Plain files and plain Python. No services, no new dependencies.

## Files

| File | What it is |
| --- | --- |
| `RULES.md` | Leader rules from `Bindles/whisper` `LEADER_RULES.md` plus the ASUS additions: C:\projects only and one level deep, no duplicate repos, shared queue is the work list, no per-account project ownership. |
| `LEADER.md` | One line: `leader: <pc> | since: <time> | heartbeat: <time>`, plus the order asus, legion, aurora13. |
| `QUEUE.md` | The shared work list, in order. Each PC takes the next job it can do. |
| `STATUS.md` | Where each PC and the voice setup stand right now. |
| `COMMANDS.md` | The exact commands both Buffys run: `voice.py`, `move-project.py`, a2a send, heartbeat and check. |
| `heartbeat.py` | Plain Python. Rewrites the heartbeat time in `LEADER.md` every 5 minutes while running. |
| `check-leader.py` | Plain Python. Reads `LEADER.md` and prints `asus`, `cold` (older than 15 minutes) or `another PC`. |

## How to start a shift

1. Read `RULES.md`, `STATUS.md` and `QUEUE.md`.
2. Run `python C:\projects\buffy\check-leader.py`. If it says `cold`, the heartbeat is not running.
3. Take the top open job in `QUEUE.md`. Update `STATUS.md` as you go.

## On another account (buffy-1 on alexandradibona@gmail.com)

Open Freebuff, add `C:\projects` as a project, then send:

```
read C:\projects\buffy\RULES.md, STATUS.md and QUEUE.md and continue
```

## Heartbeat

`python C:\projects\buffy\heartbeat.py --once` updates the time once and exits.
`python C:\projects\buffy\heartbeat.py` updates now and every 5 minutes until Ctrl+C.
For automatic 5 minute heartbeats, register the Task Scheduler task in `COMMANDS.md`.
It is not registered yet; it needs Alexandra's yes.

## Case of the leader

If `check-leader.py` prints `another PC`, that PC leads while the heartbeat is fresh.
`python C:\projects\buffy\heartbeat.py --leader asus` sets the leader to asus and resets the `since` time.
