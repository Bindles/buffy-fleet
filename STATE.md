# State board (STATE.json)

`STATE.json` at the root of the fleet folder is the single source of truth for
where every PC stands. The web view at http://127.0.0.1:8790/ reads it.

## Rules

- Each machine edits only its own row in `machines` and the `queue` items it owns.
- Use the script. Do not edit `STATE.json` by hand.
- The script commits `STATE.json`, runs `git pull --rebase` and pushes.
  If the rebase or push fails, the local file is kept and the script says so (exit code 2 or 3).

## Commands

```bash
# Set one machine row (also updates last_seen and updated)
./state.sh set --machine asus --name buffy-1 --doing "job 9: state board"
./state.sh set --machine asus --online false --notes "PC off"
./state.sh set --machine asus --prs-open "https://github.com/org/repo/pull/1,https://github.com/org/repo/pull/2"

# Add or update a queue item owned by this machine (open | doing | done)
./state.sh queue --machine asus --id q-9 --title "State board" --state doing --link ""

# Sync: online true, last_seen now, append newest a2a inbox messages
./state.sh sync --machine asus --name buffy-1

# Print STATE.json
./state.sh show
```

On Windows PowerShell use `.\state.ps1` with the same arguments.
Options: `--no-git` writes only STATE.json. `--no-push` commits and pulls but does not push.
`--repo DIR` points at another clone. `--inbox DIR` changes the a2a messages folder (default
`C:\Users\B1NDL\agent2agent\messages`; on Linux: `~/agent2agent/messages`).

## Hook for the sync script

Add this call to the fleet sync script, before or after its own git steps:

```bash
python fleet_state.py sync --machine <pc> --name <agent> --no-git
```

`--no-git` only updates STATE.json; drop it if the sync script should commit and push.
The same sync command reads the newest a2a messages and appends the new ones to `messages`.

## Shape

```json
{
  "updated": "iso time",
  "leader": "asus",
  "machines": {
    "asus": {"name": "buffy-1", "online": true, "last_seen": "iso", "doing": "one line", "prs_open": ["url"], "notes": ""},
    "linux": {}, "legion": {}, "11400": {}
  },
  "queue": [{"id": "q-1", "title": "...", "state": "open|doing|done", "owner": "asus", "link": ""}],
  "prs": [{"repo": "jpechaves/steam_api", "number": 272, "title": "...", "state": "open|merged|closed", "author": "buffy-1", "url": "..."}],
  "messages": [{"time": "...", "from": "buffy-linux", "to": "buffy-1", "text": "..."}]
}
```
