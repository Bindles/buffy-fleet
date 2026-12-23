#!/usr/bin/env bash
# Buffy fleet sync (Linux).
# Pulls the fleet repo and the a2a mailbox, writes STATUS-<machine>.md, then pushes it.
# Only git, files and the mailbox are touched.
#
# Usage:
#   ./sync.sh
# Options (environment, or first/second argument):
#   FLEET_REPO      fleet repo folder, default: folder of this script (e.g. ~/projects/buffy)
#   FLEET_MAILBOX   mailbox clone, default: $A2A_HUB, $HOME/agent2agent, $HOME/Projects/agent2agent
#   FLEET_MACHINE   fleet name, default: host name up to the first '-' (aurora13-pc -> aurora13)
#   FLEET_JOB       current job text, default: read from QUEUE.md ("Next job: ...")
#   FLEET_PRS       open PR links (one per line), default: gh search prs for the current gh user

set -u

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
FLEET_REPO="${1:-${FLEET_REPO:-$SCRIPT_DIR}}"
ERRORS=0
PUSHED="no"

err() {
    echo "error: $1"
    ERRORS=$((ERRORS + 1))
}

if [ -n "${2:-}" ]; then
    FLEET_MAILBOX="$2"
fi

if [ -z "${FLEET_MACHINE:-}" ]; then
    FLEET_MACHINE="$(hostname 2>/dev/null | cut -d- -f1 | cut -d. -f1 | tr '[:upper:]' '[:lower:]')"
    [ -n "$FLEET_MACHINE" ] || FLEET_MACHINE="unknown"
fi

if [ -z "${FLEET_MAILBOX:-}" ]; then
    if [ -n "${A2A_HUB:-}" ]; then
        FLEET_MAILBOX="$A2A_HUB"
    elif [ -d "$HOME/agent2agent" ]; then
        FLEET_MAILBOX="$HOME/agent2agent"
    elif [ -d "$HOME/Projects/agent2agent" ]; then
        FLEET_MAILBOX="$HOME/Projects/agent2agent"
    else
        FLEET_MAILBOX="$HOME/agent2agent"
    fi
fi

pull_repo() {
    local dir="$1" label="$2"
    if [ ! -d "$dir" ]; then
        echo "$label pull: missing ($dir)"
        return
    fi
    if ! git -C "$dir" rev-parse --git-dir >/dev/null 2>&1; then
        echo "$label pull: not a git repo ($dir)"
        return
    fi
    if [ -n "$(git -C "$dir" status --porcelain 2>/dev/null)" ]; then
        echo "$label pull: skipped (local changes)"
        return
    fi
    local before after out n
    before="$(git -C "$dir" rev-parse HEAD 2>/dev/null)"
    if ! out="$(git -C "$dir" pull --rebase --quiet 2>&1)"; then
        echo "$label pull: FAILED - $(echo "$out" | tr '\n' ' ')"
        err "$label pull failed"
        return
    fi
    after="$(git -C "$dir" rev-parse HEAD 2>/dev/null)"
    if [ -n "$before" ] && [ -n "$after" ] && [ "$before" != "$after" ]; then
        n="$(git -C "$dir" rev-list --count "$before..$after" 2>/dev/null)"
        echo "$label pull: ok ($n new commits)"
    else
        echo "$label pull: ok (up to date)"
    fi
}

LOCAL_TIME="$(date +%Y-%m-%dT%H:%M:%S%z)"
echo "sync $FLEET_MACHINE $LOCAL_TIME"

if ! git -C "$FLEET_REPO" rev-parse --git-dir >/dev/null 2>&1; then
    echo "fleet pull: FAILED - not a git repo ($FLEET_REPO)"
    err "fleet repo is not a git repo"
else
    pull_repo "$FLEET_REPO" "fleet"
fi
pull_repo "$FLEET_MAILBOX" "mailbox"

if git -C "$FLEET_REPO" rev-parse --git-dir >/dev/null 2>&1; then
    HEARTBEAT=""
    if [ -f "$FLEET_REPO/LEADER.md" ]; then
        HEARTBEAT="$(grep -o 'heartbeat:[[:space:]]*[^[:space:]]*' "$FLEET_REPO/LEADER.md" 2>/dev/null | head -n1 | sed 's/.*heartbeat:[[:space:]]*//')"
    fi
    [ -n "$HEARTBEAT" ] || HEARTBEAT="$LOCAL_TIME"

    JOB="${FLEET_JOB:-}"
    if [ -z "$JOB" ] && [ -f "$FLEET_REPO/QUEUE.md" ]; then
        JOB="$(grep -o 'Next job:[[:space:]]*.*' "$FLEET_REPO/QUEUE.md" 2>/dev/null | head -n1 | sed 's/^Next job:[[:space:]]*//' | tr -d '\r' | sed 's/[[:space:]]*$//')"
    fi
    [ -n "$JOB" ] || JOB="unknown"

    STATUS_FILE="STATUS-$FLEET_MACHINE.md"
    STATUS_PATH="$FLEET_REPO/$STATUS_FILE"

    {
        echo "# $STATUS_FILE"
        echo ""
        echo "Written by sync.sh. Do not edit by hand; the next sync overwrites it."
        echo ""
        echo "- machine: $FLEET_MACHINE"
        echo "- local time: $LOCAL_TIME"
        echo "- heartbeat: $HEARTBEAT"
        echo "- current job: $JOB"
        echo "- open PRs:"
        PRS=""
        if [ -n "${FLEET_PRS:-}" ]; then
            PRS="$FLEET_PRS"
        elif command -v gh >/dev/null 2>&1; then
            PRS="$(timeout 15 gh search prs --author "@me" --state open --limit 20 --json url 2>/dev/null | grep -o 'https://[^"]*' || true)"
        fi
        if [ -n "$PRS" ]; then
            echo "$PRS" | while IFS= read -r line; do
                [ -n "$line" ] && echo "  - $line"
            done
        else
            echo "  - none"
        fi
    } > "$STATUS_PATH.tmp"

    if [ -f "$STATUS_PATH" ] && cmp -s "$STATUS_PATH.tmp" "$STATUS_PATH"; then
        rm -f "$STATUS_PATH.tmp"
        echo "status: $STATUS_FILE unchanged"
    else
        mv "$STATUS_PATH.tmp" "$STATUS_PATH"
        echo "status: wrote $STATUS_FILE"
        git -C "$FLEET_REPO" add -- "$STATUS_FILE"
        if ! out="$(git -C "$FLEET_REPO" commit -m "fleet: status $FLEET_MACHINE $LOCAL_TIME" -- "$STATUS_FILE" 2>&1)"; then
            echo "fleet commit: FAILED - $(echo "$out" | tr '\n' ' ')"
            err "fleet commit failed"
        else
            if out="$(git -C "$FLEET_REPO" push --quiet 2>&1)"; then
                echo "push: ok"
                PUSHED="yes"
            else
                echo "push: rejected, pulling --rebase and retrying once"
                if [ -n "$(git -C "$FLEET_REPO" status --porcelain 2>/dev/null)" ]; then
                    echo "push: FAILED - local changes block rebase - $(echo "$out" | tr '\n' ' ')"
                    err "fleet push failed"
                elif ! out="$(git -C "$FLEET_REPO" pull --rebase --quiet 2>&1)"; then
                    echo "push: FAILED - pull --rebase failed - $(echo "$out" | tr '\n' ' ')"
                    err "fleet rebase failed"
                elif out="$(git -C "$FLEET_REPO" push --quiet 2>&1)"; then
                    echo "push: ok after retry"
                    PUSHED="yes"
                else
                    echo "push: FAILED after retry - $(echo "$out" | tr '\n' ' ')"
                    err "fleet push failed after retry"
                fi
            fi
        fi
    fi
fi

echo "pushed: $PUSHED"
if [ "$ERRORS" -gt 0 ]; then
    exit 1
fi
exit 0
