# Buffy queue watcher (Windows). Runs from Task Scheduler every 5 minutes.
# Runs "status", then "next". If a job slot is free and a job is allowed now,
# claims it with "start <id>" and prints the freecode launch line.
# Night mode (NIGHT.md or STATE.json) blocks everything except night_project jobs.
#
# Usage:
#   powershell -NoProfile -ExecutionPolicy Bypass -File C:\projects\buffy\queue_watch.ps1
#   ... -NoClaim   print status and next only, claim nothing
#   ... -Machine legion   set the owner for a claimed job (default: FLEET_MACHINE or host name)

param(
    [string]$FleetRepo = $PSScriptRoot,
    [string]$Machine = "",
    [switch]$NoClaim
)

$ErrorActionPreference = "Continue"
$script = Join-Path $FleetRepo "queue_run.py"
$py = "python"

function Run-Queue([string[]]$QueueArgs) {
    $out = & $py $script --dir $FleetRepo @QueueArgs 2>&1
    return @{ Code = $LASTEXITCODE; Lines = @($out | ForEach-Object { "$_" }) }
}

$status = Run-Queue @("status")
foreach ($line in $status.Lines) { Write-Output $line }

$next = Run-Queue @("next")
$first = ""
if ($next.Lines.Count -gt 0) { $first = $next.Lines[0] }
$m = [regex]::Match($first, '^next:\s*(\S+)')
if ($m.Success -and -not $NoClaim) {
    $id = $m.Groups[1].Value
    $startArgs = @("start", $id)
    if ($Machine) { $startArgs += @("--owner", $Machine) }
    $start = Run-Queue $startArgs
    foreach ($line in $start.Lines) { Write-Output $line }
    if ($start.Code -ne 0) {
        Write-Output ("queue_watch: start " + $id + " failed (exit " + $start.Code + ")")
        exit 1
    }
    exit 0
}

foreach ($line in $next.Lines) { Write-Output $line }
exit 0
