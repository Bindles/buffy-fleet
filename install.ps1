# Buffy fleet bootstrap (Windows).
# One command installs the whole Buffy system on this PC:
#   - fleet folder  C:\projects\buffy  (clone or pull of Bindles/buffy-fleet)
#   - mailbox       C:\Users\<user>\agent2agent  (clone or pull of Bindles/agent2agent)
#   - folders       contrib\, map\, plans\ inside the fleet folder
# Safe to run again and again: it never overwrites local changes, needs no sudo and no admin.
#
# Usage (from a clone of buffy-fleet, or anywhere):
#   powershell -ExecutionPolicy Bypass -File install.ps1

$ErrorActionPreference = 'Stop'

$FleetUrl    = 'https://github.com/Bindles/buffy-fleet'
$MailboxUrl  = 'https://github.com/Bindles/agent2agent'
$FleetDir    = 'C:\projects\buffy'
$MailboxDir  = Join-Path $env:USERPROFILE 'agent2agent'

$FleetState   = 'unknown'
$MailboxState = 'unknown'
$Problems     = 0

function Write-Info([string]$msg) { Write-Host $msg }

function Test-Git {
    if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
        Write-Host 'error: git is not installed or not on PATH. Install Git for Windows, then run again.'
        exit 1
    }
}

function Update-Repo([string]$Label, [string]$Dir, [string]$Url, [string]$PullMode) {
    # Returns: installed | updated | current | skipped | failed
    if (Test-Path -LiteralPath $Dir -PathType Leaf) {
        Write-Host "error: $Dir exists but is a file, not a folder. Nothing changed."
        return 'failed'
    }
    if (-not (Test-Path -LiteralPath $Dir -PathType Container)) {
        $parent = Split-Path -Parent $Dir
        if (-not (Test-Path -LiteralPath $parent -PathType Container)) {
            New-Item -ItemType Directory -Path $parent -Force | Out-Null
        }
        Write-Host "$Label : cloning $Url -> $Dir"
        & git clone $Url $Dir 2>&1 | ForEach-Object { Write-Host $_ }
        if ($LASTEXITCODE -ne 0) {
            Write-Host "error: $Label clone failed. Check the network or the URL."
            return 'failed'
        }
        return 'installed'
    }
    if (-not (Test-Path -LiteralPath (Join-Path $Dir '.git'))) {
        Write-Host "warning: $Dir exists but is not a git repo. Left as is, nothing overwritten."
        return 'skipped'
    }
    $dirty = git -C $Dir status --porcelain 2>$null
    if ($LASTEXITCODE -ne 0) {
        Write-Host "warning: $Label : cannot read git status in $Dir."
        return 'failed'
    }
    if ($dirty) {
        Write-Host "$Label : local changes found in $Dir. Skipped pull, nothing overwritten."
        return 'skipped'
    }
    $before = git -C $Dir rev-parse HEAD 2>$null
    Write-Host "$Label : git pull$PullMode"
    & git -C $Dir pull $PullMode 2>&1 | ForEach-Object { Write-Host $_ }
    if ($LASTEXITCODE -ne 0) {
        Write-Host "warning: $Label pull failed in $Dir. Folder left as is."
        return 'failed'
    }
    $after = git -C $Dir rev-parse HEAD 2>$null
    if ($before -ne $after) { return 'updated' }
    return 'current'
}

Test-Git

Write-Host '--- Buffy fleet bootstrap (Windows) ---'

$FleetState = Update-Repo 'fleet  ' $FleetDir $FleetUrl '--rebase'
if ($FleetState -eq 'failed') { $Problems++ }

$MailboxState = Update-Repo 'mailbox' $MailboxDir $MailboxUrl ''
if ($MailboxState -eq 'failed') { $Problems++ }

# Fleet folders (contrib, map, plans).
if (Test-Path -LiteralPath $FleetDir -PathType Container) {
    foreach ($name in @('contrib', 'map', 'plans')) {
        $p = Join-Path $FleetDir $name
        if (-not (Test-Path -LiteralPath $p -PathType Container)) {
            New-Item -ItemType Directory -Path $p -Force | Out-Null
        }
    }
} else {
    Write-Host "warning: fleet folder $FleetDir is missing, skipped contrib/map/plans."
    $Problems++
}

# Make ./a2a executable (Windows: set the git exec bit if it is missing).
$a2a = Join-Path $MailboxDir 'a2a'
if (Test-Path -LiteralPath $a2a -PathType Leaf) {
    $mode = (git -C $MailboxDir ls-files --stage -- a2a 2>$null) -split '\s+' | Select-Object -First 1
    if ($mode -and $mode -ne '100755') {
        git -C $MailboxDir update-index --chmod=+x -- a2a 2>$null | Out-Null
    }
    Write-Host "mailbox: a2a is ready at $a2a"
}

Write-Host ''
Write-Host '--- Installed ---'
Write-Host ("fleet   : {0}  ({1})" -f $FleetDir, $FleetState)
Write-Host ("mailbox : {0}  ({1})" -f $MailboxDir, $MailboxState)
if (Test-Path -LiteralPath $FleetDir -PathType Container) {
    Write-Host ("folders : {0}\contrib, {0}\map, {0}\plans" -f $FleetDir)
}
Write-Host ''
Write-Host 'Next step:'
Write-Host "  1. Read $FleetDir\RULES.md and $FleetDir\SYSTEM.md"
Write-Host "  2. Run the sync:  powershell -ExecutionPolicy Bypass -File `"$FleetDir\sync.ps1`""
if ($Problems -gt 0) {
    Write-Host ''
    Write-Host "Done with $Problems warning(s). Fix them, then run this script again."
    exit 1
}
exit 0
