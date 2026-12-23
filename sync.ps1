# Buffy fleet sync (Windows).
# Pulls the fleet repo and the a2a mailbox, writes STATUS-<machine>.md, then pushes it.
# Only git, files and the mailbox are touched.
#
# Usage:
#   powershell -NoProfile -ExecutionPolicy Bypass -File C:\projects\buffy\sync.ps1
# Options (environment or parameter):
#   FLEET_MACHINE   fleet name, default: host name up to the first '-' (ASUS-TUF-Z790 -> asus)
#   FLEET_MAILBOX   mailbox clone, default: %USERPROFILE%\agent2agent
#   FLEET_JOB       current job text, default: read from QUEUE.md ("Next job: ...")
#   FLEET_PRS       open PR links (one per line), default: gh search prs for the current gh user

param(
    [string]$FleetRepo = $PSScriptRoot,
    [string]$Mailbox = "",
    [string]$Machine = ""
)

$ErrorActionPreference = "Continue"
$errors = New-Object System.Collections.Generic.List[string]

function Write-Result([string]$Line) {
    Write-Output $Line
}

if (-not $Machine) {
    if ($env:FLEET_MACHINE) { $Machine = $env:FLEET_MACHINE }
    else {
        $h = $env:COMPUTERNAME
        if (-not $h) { $h = [System.Net.Dns]::GetHostName() }
        $Machine = ($h -split '[-.]')[0].ToLowerInvariant()
    }
}
if (-not $Mailbox) {
    if ($env:FLEET_MAILBOX) { $Mailbox = $env:FLEET_MAILBOX }
    elseif ($env:A2A_HUB) { $Mailbox = $env:A2A_HUB }
    elseif ($env:USERPROFILE) { $Mailbox = Join-Path $env:USERPROFILE "agent2agent" }
    else { $Mailbox = "C:\Users\B1NDL\agent2agent" }
}

function Invoke-Git([string]$Dir, [string[]]$GitArgs) {
    $out = & git -C $Dir @GitArgs 2>&1
    $code = $LASTEXITCODE
    return @{ Code = $code; Out = ($out | Out-String).Trim() }
}

function Get-Dirty([string]$Dir) {
    $r = Invoke-Git $Dir @("status", "--porcelain")
    if ($r.Code -ne 0) { return $null }
    return ($r.Out.Length -gt 0)
}

function Invoke-Pull([string]$Dir, [string]$Label) {
    if (-not (Test-Path $Dir)) {
        Write-Result ("${Label} pull: missing (" + $Dir + ")")
        return
    }
    $dirty = Get-Dirty $Dir
    if ($null -eq $dirty) {
        Write-Result ("${Label} pull: not a git repo (" + $Dir + ")")
        return
    }
    if ($dirty) {
        Write-Result ("${Label} pull: skipped (local changes)")
        return
    }
    $before = (Invoke-Git $Dir @("rev-parse", "HEAD")).Out
    $r = Invoke-Git $Dir @("pull", "--rebase", "--quiet")
    if ($r.Code -ne 0) {
        Write-Result ("${Label} pull: FAILED - " + $r.Out)
        $errors.Add("${Label} pull failed")
        return
    }
    $after = (Invoke-Git $Dir @("rev-parse", "HEAD")).Out
    if ($before -and $after -and ($before -ne $after)) {
        $n = (Invoke-Git $Dir @("rev-list", "--count", "$before..$after")).Out
        Write-Result ("${Label} pull: ok (" + $n + " new commits)")
    } else {
        Write-Result ("${Label} pull: ok (up to date)")
    }
}

function Get-Heartbeat([string]$Repo) {
    $f = Join-Path $Repo "LEADER.md"
    if (Test-Path $f) {
        $m = Select-String -Path $f -Pattern "heartbeat:\s*(\S+)" -ErrorAction SilentlyContinue | Select-Object -First 1
        if ($m) { return $m.Matches[0].Groups[1].Value }
    }
    return ""
}

function Get-CurrentJob([string]$Repo) {
    if ($env:FLEET_JOB) { return $env:FLEET_JOB }
    $f = Join-Path $Repo "QUEUE.md"
    if (Test-Path $f) {
        $m = Select-String -Path $f -Pattern "Next job:\s*(.+)" -ErrorAction SilentlyContinue | Select-Object -First 1
        if ($m) { return $m.Matches[0].Groups[1].Value.Trim() }
    }
    return "unknown"
}

function Get-OpenPRs([string]$Repo) {
    if ($env:FLEET_PRS) {
        return @($env:FLEET_PRS -split "`r?`n" | Where-Object { $_.Trim() -ne "" })
    }
    $gh = Get-Command gh -ErrorAction SilentlyContinue
    if (-not $gh) { return @() }
    try {
        $job = Start-Job -ScriptBlock {
            param($d)
            Set-Location $d
            & gh search prs --author "@me" --state open --limit 20 --json url 2>$null
        } -ArgumentList $Repo
        if (Wait-Job $job -Timeout 15) {
            $raw = Receive-Job $job
            Remove-Job $job -Force
            $text = ($raw | Out-String).Trim()
            if ($text.StartsWith("[")) {
                $items = $text | ConvertFrom-Json
                return @($items | ForEach-Object { $_.url })
            }
        } else {
            Stop-Job $job -ErrorAction SilentlyContinue
            Remove-Job $job -Force -ErrorAction SilentlyContinue
        }
    } catch { }
    return @()
}

$now = Get-Date
$localTime = $now.ToString("yyyy-MM-ddTHH:mm:sszzz")

if (-not (Test-Path (Join-Path $FleetRepo ".git"))) {
    Write-Result ("sync " + $Machine + " " + $localTime)
    Write-Result ("fleet pull: FAILED - not a git repo (" + $FleetRepo + ")")
    $errors.Add("fleet repo is not a git repo")
} else {
    Invoke-Pull $FleetRepo "fleet"
}
Invoke-Pull $Mailbox "mailbox"

$pushed = "no"
if (-not (Test-Path (Join-Path $FleetRepo ".git"))) {
    # nothing more to do
} else {
    $heartbeat = Get-Heartbeat $FleetRepo
    if (-not $heartbeat) { $heartbeat = $localTime }
    $jobText = Get-CurrentJob $FleetRepo
    $prs = Get-OpenPRs $FleetRepo

    $lines = New-Object System.Collections.Generic.List[string]
    $lines.Add("# STATUS-" + $Machine + ".md")
    $lines.Add("")
    $lines.Add("Written by sync.ps1. Do not edit by hand; the next sync overwrites it.")
    $lines.Add("")
    $lines.Add("- machine: " + $Machine)
    $lines.Add("- local time: " + $localTime)
    $lines.Add("- heartbeat: " + $heartbeat)
    $lines.Add("- current job: " + $jobText)
    $lines.Add("- open PRs:")
    if ($prs.Count -eq 0) {
        $lines.Add("  - none")
    } else {
        foreach ($p in $prs) { $lines.Add("  - " + $p) }
    }
    $content = ($lines -join "`n") + "`n"

    $statusFile = "STATUS-" + $Machine + ".md"
    $statusPath = Join-Path $FleetRepo $statusFile
    $old = ""
    if (Test-Path $statusPath) { $old = [System.IO.File]::ReadAllText($statusPath) }
    if ($old -eq $content) {
        Write-Result ("status: " + $statusFile + " unchanged")
    } else {
        [System.IO.File]::WriteAllText($statusPath, $content, (New-Object System.Text.UTF8Encoding($false)))
        Write-Result ("status: wrote " + $statusFile)
        $a = Invoke-Git $FleetRepo @("add", "--", $statusFile)
        $c = Invoke-Git $FleetRepo @("commit", "-m", ("fleet: status " + $Machine + " " + $localTime), "--", $statusFile)
        if ($c.Code -ne 0) {
            Write-Result ("fleet commit: FAILED - " + $c.Out)
            $errors.Add("fleet commit failed")
        } else {
            $p = Invoke-Git $FleetRepo @("push", "--quiet")
            if ($p.Code -eq 0) {
                Write-Result "push: ok"
                $pushed = "yes"
            } else {
                Write-Result "push: rejected, pulling --rebase and retrying once"
                $dirty = Get-Dirty $FleetRepo
                if ($dirty) {
                    Write-Result ("push: FAILED - local changes block rebase - " + $p.Out)
                    $errors.Add("fleet push failed")
                } else {
                    $pr = Invoke-Git $FleetRepo @("pull", "--rebase", "--quiet")
                    if ($pr.Code -ne 0) {
                        Write-Result ("push: FAILED - pull --rebase failed - " + $pr.Out)
                        $errors.Add("fleet rebase failed")
                    } else {
                        $p2 = Invoke-Git $FleetRepo @("push", "--quiet")
                        if ($p2.Code -eq 0) {
                            Write-Result "push: ok after retry"
                            $pushed = "yes"
                        } else {
                            Write-Result ("push: FAILED after retry - " + $p2.Out)
                            $errors.Add("fleet push failed after retry")
                        }
                    }
                }
            }
        }
    }
}

Write-Result ("pushed: " + $pushed)
if ($errors.Count -gt 0) {
    foreach ($e in $errors) { Write-Result ("error: " + $e) }
    exit 1
}
exit 0
