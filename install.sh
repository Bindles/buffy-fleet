#!/usr/bin/env bash
# Buffy fleet bootstrap (Linux).
# One command installs the whole Buffy system on this PC:
#   - fleet folder  ~/projects/buffy  (clone or pull of Bindles/buffy-fleet)
#   - mailbox       ~/agent2agent  (clone or pull of Bindles/agent2agent)
#   - folders       contrib/, map/, plans/ inside the fleet folder
# Safe to run again and again: it never overwrites local changes, needs no sudo and no admin.
#
# Usage (from a clone of buffy-fleet, or through curl | bash):
#   bash install.sh

set -u

FLEET_URL='https://github.com/Bindles/buffy-fleet'
MAILBOX_URL='https://github.com/Bindles/agent2agent'
FLEET_DIR="$HOME/projects/buffy"
MAILBOX_DIR="$HOME/agent2agent"
PROBLEMS=0

if ! command -v git >/dev/null 2>&1; then
    echo 'error: git is not installed or not on PATH. Install git, then run again.'
    exit 1
fi

# update_repo <label> <dir> <url> <pull args...>
# Sets STATE to: installed | updated | current | skipped | failed
update_repo() {
    local label="$1" dir="$2" url="$3"
    shift 3
    local before after dirty
    if [ -e "$dir" ] && [ ! -d "$dir" ]; then
        echo "error: $dir exists but is not a folder. Nothing changed."
        STATE='failed'
        return
    fi
    if [ ! -d "$dir" ]; then
        mkdir -p "$(dirname "$dir")" || { STATE='failed'; return; }
        echo "$label: cloning $url -> $dir"
        if ! git clone "$url" "$dir"; then
            echo "error: $label clone failed. Check the network or the URL."
            STATE='failed'
            return
        fi
        STATE='installed'
        return
    fi
    if [ ! -d "$dir/.git" ]; then
        echo "warning: $dir exists but is not a git repo. Left as is, nothing overwritten."
        STATE='skipped'
        return
    fi
    dirty="$(git -C "$dir" status --porcelain 2>/dev/null)" || { STATE='failed'; return; }
    if [ -n "$dirty" ]; then
        echo "$label: local changes found in $dir. Skipped pull, nothing overwritten."
        STATE='skipped'
        return
    fi
    before="$(git -C "$dir" rev-parse HEAD 2>/dev/null)"
    echo "$label: git pull $*"
    if ! git -C "$dir" pull "$@"; then
        echo "warning: $label pull failed in $dir. Folder left as is."
        STATE='failed'
        return
    fi
    after="$(git -C "$dir" rev-parse HEAD 2>/dev/null)"
    if [ "$before" != "$after" ]; then STATE='updated'; else STATE='current'; fi
}

echo '--- Buffy fleet bootstrap (Linux) ---'

update_repo 'fleet  ' "$FLEET_DIR" "$FLEET_URL" --rebase
FLEET_STATE="$STATE"
[ "$FLEET_STATE" = 'failed' ] && PROBLEMS=$((PROBLEMS + 1))

update_repo 'mailbox' "$MAILBOX_DIR" "$MAILBOX_URL"
MAILBOX_STATE="$STATE"
[ "$MAILBOX_STATE" = 'failed' ] && PROBLEMS=$((PROBLEMS + 1))

# Fleet folders (contrib, map, plans).
if [ -d "$FLEET_DIR" ]; then
    mkdir -p "$FLEET_DIR/contrib" "$FLEET_DIR/map" "$FLEET_DIR/plans"
else
    echo "warning: fleet folder $FLEET_DIR is missing, skipped contrib/map/plans."
    PROBLEMS=$((PROBLEMS + 1))
fi

# Make ./a2a executable.
if [ -f "$MAILBOX_DIR/a2a" ]; then
    chmod +x "$MAILBOX_DIR/a2a" || echo "warning: could not set +x on $MAILBOX_DIR/a2a"
    echo "mailbox: a2a is ready at $MAILBOX_DIR/a2a"
fi

echo ''
echo '--- Installed ---'
echo "fleet   : $FLEET_DIR  ($FLEET_STATE)"
echo "mailbox : $MAILBOX_DIR  ($MAILBOX_STATE)"
[ -d "$FLEET_DIR" ] && echo "folders : $FLEET_DIR/contrib, $FLEET_DIR/map, $FLEET_DIR/plans"
echo ''
echo 'Next step:'
echo "  1. Read $FLEET_DIR/RULES.md and $FLEET_DIR/SYSTEM.md"
echo "  2. Run the sync:  bash \"$FLEET_DIR/sync.sh\""
if [ "$PROBLEMS" -gt 0 ]; then
    echo ''
    echo "Done with $PROBLEMS warning(s). Fix them, then run this script again."
    exit 1
fi
exit 0
