# Bootstrap: get the Buffy system on a PC with one command

One command installs the whole system on a PC:

- Fleet folder: `C:\projects\buffy` on Windows, `~/projects/buffy` on Linux (clone or pull of `Bindles/buffy-fleet`).
- Mailbox: `C:\Users\<user>\agent2agent` on Windows, `~/agent2agent` on Linux (clone or pull of `Bindles/agent2agent`), with `./a2a` executable.
- Folders: `contrib/`, `map/`, `plans/` inside the fleet folder.

Run it again any time: it is idempotent and never overwrites local changes. It needs no sudo and no admin.

## Windows

From a clone of `buffy-fleet`, in the repo folder:

```powershell
powershell -ExecutionPolicy Bypass -File install.ps1
```

From nothing (download the script, then run it):

```powershell
powershell -ExecutionPolicy Bypass -Command "Invoke-WebRequest https://raw.githubusercontent.com/Bindles/buffy-fleet/main/install.ps1 -OutFile install.ps1; powershell -ExecutionPolicy Bypass -File install.ps1"
```

## Linux

From nothing (curl to bash):

```bash
curl -fsSL https://raw.githubusercontent.com/Bindles/buffy-fleet/main/install.sh | bash
```

If the raw file is not reachable, clone first, then run the script:

```bash
git clone https://github.com/Bindles/buffy-fleet ~/projects/buffy && bash ~/projects/buffy/install.sh
```

## After install

1. Read `RULES.md` and `SYSTEM.md` in the fleet folder.
2. Run the sync: `sync.ps1` on Windows (`powershell -ExecutionPolicy Bypass -File "C:\projects\buffy\sync.ps1"`), `sync.sh` on Linux (`bash ~/projects/buffy/sync.sh`).
3. Tell the leader in a2a that the PC is installed: `~/agent2agent/a2a --as <your-name> send buffy-1 "installed on <pc>"` (on Windows: `C:\Users\<user>\agent2agent\a2a`).
