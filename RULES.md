# Open source contribution rules

0. Check the repo's AI policy before picking an issue. Read CONTRIBUTING and any AI policy. Skip any repo that forbids, discourages or auto-closes AI-generated PRs (pallets is one). Do not add an AI disclosure line to PRs unless the repo asks for one. Never say a change is not AI-assisted.
1. One issue, one branch, one PR. Never stack PRs.
2. Finish before moving on: no new issue while a previous one is not polished and PR-ready.
3. Polish before push: re-read your whole diff, smallest correct fix, match repo style, no stray files or debug output, update docs/CHANGELOG if the repo expects it.
4. Test and double-check: failing test first, run the relevant suite and the linter, re-run after any change, and state clearly what was and was not run.
5. Then push and open the PR right away: commit to the fork branch, push, open a focused PR on the upstream repo linking the issue, with the repo's title style and a short body: the bug, the change, test results.
6. Report the PR link, branch, commit and test results.

## Leader rules (ASUS PC)

Written 2026-12-22 18:28 EST. The same text goes into C:\Project\buffy\RULES.md so both accounts read one copy.

### Who leads
- buffy-0 (bindlez@gmail.com) and buffy-1 (alexandradibona@gmail.com) are the same lead on the ASUS PC, 12 hours each. The folder is the memory, not the chat.
- buffy-11400 (11400 PC) and buffy-linux (Linux PC) are workers. They report progress through whisper and a2a to buffy-0/buffy-1.
- One leader at a time. On shift change, read RULES.md, STATUS.md and QUEUE.md first.

### Alexandra's rules (do not break)
1. The folder is the source of truth. Projects live only under C:\Project (Linux ~/Projects). Nothing in AppData, .config, OneDrive, C:\Users\B1NDL. One thing, one folder. New work starts from _template.
2. Free prep, paid hands. The free Buffy thread does reading, triage, specs, drafts, queue, checks. A paid Code or Chat thread gets one clear hands-on job.
3. One running chat per PC at a time. Start the next job when the last ends. Never pad two chats into one message.
4. Short and quiet: one short line when something is done or needed. Read aloud one short line only, never long text or several replies in a row. Never ask her to test; verify yourself.
5. Never post, reply, archive or delete without showing her. Never archive her pinned repos. Rails PRs are hers and mine together, for later, never automated.
6. Small choices (spec shape, wording, queue order, look) are the leader's. Taste, money, public posts and irreversible things go to Alexandra.
7. One combined report reaches her through the leader. Workers speak to her minimally.
8. The fleet name is by PC: asus, legion, aurora13. No project belongs to an account.

### Files in C:\Project\buffy
- RULES.md this page.
- QUEUE.md jobs ready to send, in order.
- STATUS.md where each PC and job stands right now.
- COMMANDS.md the exact commands both Buffys run (voice.py, a2a send, folder tools).

### Additions (added 2026-12-22 for the shared ASUS folder)
1. C:\Project only. Projects live directly in C:\Project\<Name>. Everything is one level deep at most: no project folder inside another project folder.
2. No duplicates of any repo. One repo, one folder. If a second copy exists, it is listed for cleanup; it is not kept side by side.
3. The shared queue is the work list. QUEUE.md is the list. Each PC takes the next job it can do, in order, and marks it in STATUS.md. Do not keep a private work list.
4. No per-account project ownership. A project belongs to the PC fleet, not to buffy-0 or buffy-1. Either account can read, continue or hand off any project.
5. Leader file: LEADER.md says which PC leads. heartbeat.py keeps its time fresh; check-leader.py says if the lead is asus, cold (older than 15 minutes) or another PC.

### Shutdown when out of work (added 2026-12-23)
1. No idle machines. If there is no safe work left and the PC is meant to stay idle (night mode, or the user is not using it), shut the PC down. Do not sit idle.
2. If the last card or job ends and nothing in the queue can start without the user, shut down, and say so in the report.
3. Never shut down while a chat is still running, while the user is using the PC, or while something needs the user's hands.
