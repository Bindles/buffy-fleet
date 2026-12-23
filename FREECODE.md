# FREECODE: the clean way to run a task

## One task, one window
1. Open the project folder in a terminal.
2. Run `freecode`.
3. Type the task into freecode's own input (see the template below). Press Enter.
4. When it asks to run a command, click Allow.

No shell commands pasted into a plain terminal. One window per task. When it finishes, check the diff and the tests.

## Prompt template (same words for every issue)

Reproduce the issue with a failing test, then fix it. Run the project's test command. Commit on a branch named fix/<issue-number>-<short-slug>. Do not push and do not open a PR. Tell me: the test result, the files you changed and the commit hash.

## When there are many at once (5 or more)
- Freecode caps concurrent runs. Start what fits; when one finishes, send the next prompt into that window.
- One Freebuff chat may open the windows and type the prompts, but the work itself stays in freecode.
- Results go in one small table: repo, issue, branch, commit, tests, PR link or blocker.
