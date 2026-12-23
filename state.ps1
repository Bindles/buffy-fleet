# Update one machine row in STATE.json and commit + push (pull --rebase).
# Examples:
#   .\state.ps1 set --machine asus --name buffy-1 --doing "working on job 9"
#   .\state.ps1 queue --machine asus --id q-2 --state doing
#   .\state.ps1 sync --machine asus --name buffy-1
param(
    [Parameter(Position = 0)][string]$Command = "set",
    [Parameter(ValueFromRemainingArguments = $true)][string[]]$Rest
)

$script = Join-Path $PSScriptRoot "fleet_state.py"
$py = "python"
& $py $script $Command @Rest
exit $LASTEXITCODE
