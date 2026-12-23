# Status (ASUS shared folder)

Updated: 2026-12-22 20:30 EST. Read RULES.md, STATUS.md and QUEUE.md first on a shift change.

## Leader

- Leader: asus, buffy-1 leading this shift (shift started 2026-12-22 18:57 EST; wake-up check 2026-12-22 20:30 EST).
- Order: asus, legion, aurora13.
- LEADER.md holds the leader line and the heartbeat time. `check-leader.py` reads it.

## PCs

| PC | Role | State right now |
| --- | --- | --- |
| asus | Lead (12 h shifts: buffy-0 and buffy-1) | Shared folder C:\projects\buffy created. Files: RULES, LEADER, QUEUE, STATUS, COMMANDS, README, heartbeat.py, check-leader.py. Heartbeat task not scheduled yet; needs Alexandra's yes. |
| legion | Worker | No report in this folder yet. |
| aurora13 | Worker | No report in this folder yet. |
| 11400 PC (buffy-11400) | Worker | No report in this folder yet. |
| Linux PC (buffy-linux) | Worker | No report in this folder yet. |

## C:\projects right now

- `MusicTabRadar\` - Edge extension "Music Tab Radar" v1.2.0.
- `_template\` - starter files for a new project.
- `tools\move-project.py` - safe copy of a folder to C:\projects\<Name>.
- `buffy\` - this shared folder.
- `INVENTORY.md`, `README.md` - project list and layout notes.

## Voice setup on the ASUS (read-only check, 18:38 EST)

- Folder: `C:\Users\B1NDL\Work\buffy-voice` (not moved, not changed).
- model: ok. mic: ok (Microphone - High Definition Audio).
- headset: not selected. Input is the mic; output is D2719HGF (NVIDIA High Definition).
- Fortnite gateway: found (GameUserSettings.ini, Windowed Fullscreen; game window found).
- Freebuff window: found.
- mute: on. loop: stopped. game mode: off.
- send target: buffy (Buffy thread). read aloud: Buffy thread. read length: short.

## Jobs

See QUEUE.md. Job 1 is done. Next job: #2 (C:\projects\contrib, C:\projects\map\INDEX.md and duplicate list).

## Open questions for Alexandra

- Say yes to register the 5-minute Task Scheduler task for heartbeat.py (command is in COMMANDS.md).
