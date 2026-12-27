[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [ValidateSet('new-branch', 'open-pr')]
    [string]$Action,

    [string]$Task,
    [ValidateSet('feature', 'fix', 'docs')]
    [string]$Kind = 'feature',

    [string]$Description,
    [string]$Base = 'dev'
)

$ErrorActionPreference = 'Stop'

function Invoke-Git([string[]]$Arguments) {
    & git @Arguments
    if ($LASTEXITCODE -ne 0) { throw "git thất bại: git $($Arguments -join ' ')" }
}

if ($Action -eq 'new-branch') {
    if ([string]::IsNullOrWhiteSpace($Task) -or [string]::IsNullOrWhiteSpace($Description)) {
        throw 'new-branch requires -Task T-xxx and -Description short-slug.'
    }
    $slug = ($Description.ToLowerInvariant() -replace '[^a-z0-9]+', '-') -replace '(^-|-$)', ''
    if ([string]::IsNullOrWhiteSpace($slug)) { throw 'Description did not produce a valid slug.' }
    Invoke-Git @('switch', $Base)
    Invoke-Git @('pull', '--ff-only', 'origin', $Base)
    Invoke-Git @('switch', '-c', "$Kind/$Task-$slug")
    Write-Host "Created branch $Kind/$Task-$slug. Edit, test, and commit before running open-pr."
    exit 0
}

if ([string]::IsNullOrWhiteSpace($Task)) {
    throw 'open-pr requires -Task T-xxx.'
}

gh auth status
if ($LASTEXITCODE -ne 0) { throw 'gh is not authenticated. Run: gh auth login -h github.com -p https -w' }

$branch = (git branch --show-current).Trim()
if ($branch -eq $Base -or $branch -eq 'main' -or [string]::IsNullOrWhiteSpace($branch)) {
    throw "Current branch is '$branch'. Use a feature branch, not $Base/main."
}

$status = git status --porcelain
if ($status) { throw 'Working tree has uncommitted changes. Commit them first; this script never stages files.' }

Invoke-Git @('push', '-u', 'origin', 'HEAD')
gh pr create --base $Base --head $branch --fill
if ($LASTEXITCODE -ne 0) { throw 'Could not create the PR.' }
