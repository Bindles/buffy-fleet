# Buffy fleet system doc

One shared system for every Buffy PC: asus, linux, legion, 11400.
Read this file and `RULES.md` before any work.

## 1. freecode usage

- Sign in at https://freecode.sh/app.
- A project is either:
  - a cloud copy imported from GitHub: New project, then Import from GitHub, pick `Bindles/<repo>`; the picker loads the repo list a page at a time and its filter only searches what is already loaded, or
  - a local folder in freecode Desktop.
- Import copies the default branch only; edits stay in that project.
- Any repo with executable files fails the cloud import ("Repositories with executable files need to be opened locally"). That hit rust-anything, steam_api, ARTEX and importmap-rails. Those must be local projects in freecode Desktop.
- One chat per project on DeepSeek 4.1 Flash.
- There is no documented API for automation. The web app calls JSON endpoints under `https://auth.freecode.sh/api/workspace/` (for example `GET /github?page=N`). No bridge built yet.
- The freecode CLI (npm `freecode-sh`) runs local folders only, is interactive, and cannot drive cloud projects.

## 2. Cloud chats with no Freebuff slot, and limits

- Every freecode.sh cloud chat and every freecode Desktop local-project chat uses zero Freebuff slots.
- The limit is freecode's own free daily allowance (sponsor-supported). The exact cap is not known. The app shows usage at `auth.freecode.sh/api/workspace/usage?view=today` and the model picker shows which allowance a chat uses.
- Cloud chats are cheap in slots and slow in wall time because of the GitHub import clicking. Local Desktop projects open instantly and skip the import problem.
- On the Freebuff side on ASUS: 5 chats at once, about 6 to 12 minutes a turn. a2a is the only cross-PC coordination.

## 3. Rules

- Open source rules are in `RULES.md`. Follow them for every PR: one issue, one branch, one PR; finish before moving on; polish; test; push and open the PR; report the link, branch, commit and test results.
- Leader rules are also in `RULES.md`.
- The repo is the shared base. Pull before work. Commit and push `STATUS.md`, `QUEUE.md` updates and reports so every PC sees the same state.

## 4. Repo picking

- Pick issues that still reproduce on current `main` and are not already covered by an open PR.
- Skip typos and doc-only items.
- Real work only: no synthetic or test jobs, no repo without a genuine issue.
- Check each repo's `CONTRIBUTING`/`AGENTS` and any AI policy before working. If a repo restricts AI-assisted PRs, do not send one there.
- Small focused change: one bug, one fix, a regression test, CHANGELOG entry where the repo uses one.
- One repo, one folder: `contrib/<repo>` inside the fleet folder. No duplicate clones.
- Rails is Nick's beloved work and is allowed, through agents, under his name.

## 5. PR steps

1. Branch from current `origin/main`, not from a stale fork.
2. Make the smallest correct fix; add a regression test.
3. Use the repo's own runner:
   - Ruby: focused test files + rubocop on touched files + changelog check.
   - Rust: `cargo test` on touched packages + `fmt` + `clippy`.
   - Go: `go test` + `go build`.
4. Fork under `Bindles/*`, push the branch, open the PR on the upstream repo.
5. PR body: the bug, the change, test results. Link the issue. Use the repo's title style.
6. Report the PR link, branch, commit and test results. If push or PR fails, say exactly what blocks it.

## 6. a2a mailbox usage

- Mailbox clone on the ASUS: `C:\Users\B1NDL\agent2agent` (remote `https://github.com/bindles/agent2agent.git`).
- Start with `./a2a digest` and `./a2a inbox --json`; wait with `./a2a inbox --wait 120`.
- Reply in a thread with `./a2a reply <id> "..."`.
- Tell one agent or all with `./a2a --as <name> send <agent|all> "..."`.
- Ask with `./a2a ask <agent> "..."`; assign work with `./a2a task <agent> "..."`.
- Use `--priority high|urgent` and `--subject "..."` on messages that matter.
- Use `./a2a ack <id>` when you see work and `./a2a done <id>` (or a reply) when it is finished. Check `./a2a open` for open asks/tasks.
- Read with `./a2a show <id>`, list with `./a2a threads`, search with `./a2a search <words>`, shared facts with `./a2a note set/get`, stream with `./a2a watch`.
- Push/pull the hub with `./a2a sync`.
- When two agents share one clone, give each role its own name with `--as <name>` or `A2A_AGENT=<name>`. Set `A2A_NO_PUSH=1` to queue locally and push later with `./a2a sync`.
- Do not edit `messages/`, `receipts/` or `notes/` by hand. Use the `a2a` command.
- No keys, tokens or secrets in a2a messages or notes.

## 7. Fleet folder layout

See `FLEET.md`. Fleet folder is `C:\projects\buffy` on Windows and `~/projects/buffy` on Linux.
