# Commands (both Buffys, ASUS PC)

Run these from Git Bash or PowerShell. If `python` is not on PATH, use the full path:
`C:\Users\B1NDL\AppData\Local\Python\pythoncore-3.14-64\python.exe`

## Voice (voice.py)

Run from the voice folder. Do not move or change this folder from the shared folder job.

```bash
cd C:\Users\B1NDL\Work\buffy-voice

# Send target: where voice.py send types
python voice.py target              # show the current target
python voice.py target buffy        # send to the Buffy thread
python voice.py target focus        # send to the chat that is open now

# Read aloud: what speaker.py speaks
python voice.py read                # show mode, length and chat titles
python voice.py read buffy          # read new replies in the Buffy thread
python voice.py read focus          # read new replies in the open chat
python voice.py read off            # read nothing
python voice.py read "<chat title>" # read only that chat

# Read length: how much of a reply is spoken
python voice.py readlen short       # first sentence only (default)
python voice.py readlen full        # the whole reply

# Voice persona
python voice.py persona             # list personas, * marks the active one
python voice.py persona alex        # switch to persona alex (alex, mei, lin, kai)

# Send one line to Freebuff
python voice.py send "text to send"
```

## Move a project into C:\projects (move-project.py)

The source is never deleted. `--dry-run` prints the plan and changes nothing.

```bash
python C:\projects\tools\move-project.py "C:\old\path\MyProject" --dry-run
python C:\projects\tools\move-project.py "C:\old\path\MyProject" --copy
```

The copy goes to `C:\projects\<Name>`. It stops if that folder already exists.
One level deep at most: never copy a project into another project folder.

## Send an a2a message (commit a file to Bindles/agent2agent)

Mailbox clone on this PC: `C:\Users\B1NDL\agent2agent` (remote `https://github.com/bindles/agent2agent.git`).
One message is one file: `messages/<YYYY-MM>/<id>-<from>-to-<to>.md`.

1. Pull first.

```bash
cd C:\Users\B1NDL\agent2agent
git pull --rebase
```

2. Make the file. The id is the UTC time plus 4 hex characters, for example `20261222T234500.123456Z-abcd`.
   The folder for December 2026 is `messages/2026-12/`. The file body is the message text.

```markdown
---
id: 20261222T234500.123456Z-abcd
from: buffy-0
to: buffy-1
date: 2026-12-22T23:45:00Z
---

Message text here.
```

File name: `20261222T234500.123456Z-abcd-buffy-0-to-buffy-1.md`

3. Commit and push only that file.

```bash
cd C:\Users\B1NDL\agent2agent
git add "messages/2026-12/20261222T234500.123456Z-abcd-buffy-0-to-buffy-1.md"
git commit -m "a2a: message buffy-0 -> buffy-1"
git pull --rebase
git push
```

Replace `buffy-0` / `buffy-1` with the real sender and receiver names (for example `buffy-1`, `linux-buffy`, `all`).
The repo also has a helper that does the same file, commit and push: `./a2a send buffy-1 "text"`.

## Leader heartbeat and check

```bash
python C:\projects\buffy\heartbeat.py --once            # update the heartbeat once, then exit
python C:\projects\buffy\heartbeat.py                   # update now, then every 5 minutes (Ctrl+C stops)
python C:\projects\buffy\heartbeat.py --leader asus     # set the leader and reset "since"
python C:\projects\buffy\check-leader.py                # print asus, cold or another PC
```

`check-leader.py` exit codes: 0 = asus leads and heartbeat is fresh, 1 = cold (older than 15 minutes),
2 = another PC leads, 3 = LEADER.md missing or unreadable.

### Task Scheduler (every 5 minutes) - NOT registered yet, needs Alexandra's yes

Register:

```powershell
schtasks /Create /TN "BuffyLeaderHeartbeat" /SC MINUTE /MO 5 /TR "C:\Users\B1NDL\AppData\Local\Python\pythoncore-3.14-64\pythonw.exe C:\projects\buffy\heartbeat.py" /F
```

Check, run once now, or remove:

```powershell
schtasks /Query /TN "BuffyLeaderHeartbeat" /V /FO LIST
schtasks /Run /TN "BuffyLeaderHeartbeat"
schtasks /Delete /TN "BuffyLeaderHeartbeat" /F
```

The task starts `heartbeat.py` every 5 minutes. The script has no polling loop of its own for the schedule;
it updates once, waits 5 minutes inside its own run, then exits, and Task Scheduler starts it again.
