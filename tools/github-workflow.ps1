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
        throw 'new-branch cần -Task T-xxx và -Description mo-ta-ngan.'
    }
    $slug = ($Description.ToLowerInvariant() -replace '[^a-z0-9]+', '-') -replace '(^-|-$)', ''
    if ([string]::IsNullOrWhiteSpace($slug)) { throw 'Description không tạo được slug hợp lệ.' }
    Invoke-Git @('switch', $Base)
    Invoke-Git @('pull', '--ff-only', 'origin', $Base)
    Invoke-Git @('switch', '-c', "$Kind/$Task-$slug")
    Write-Host "Đã tạo branch $Kind/$Task-$slug. Hãy sửa, test và commit trước khi chạy open-pr."
    exit 0
}

if ([string]::IsNullOrWhiteSpace($Task)) {
    throw 'open-pr cần -Task T-xxx để kiểm tra branch hiện tại.'
}

gh auth status
if ($LASTEXITCODE -ne 0) { throw 'gh chưa đăng nhập. Chạy: gh auth login -h github.com -p https -w' }

$branch = (git branch --show-current).Trim()
if ($branch -eq $Base -or $branch -eq 'main' -or [string]::IsNullOrWhiteSpace($branch)) {
    throw "Đang ở '$branch'. Hãy mở PR từ branch chức năng, không phải $Base/main."
}

$status = git status --porcelain
if ($status) { throw 'Working tree còn thay đổi chưa commit. Hãy commit và chạy lại; script không tự gom file.' }

Invoke-Git @('push', '-u', 'origin', 'HEAD')
gh pr create --base $Base --head $branch --fill
if ($LASTEXITCODE -ne 0) { throw 'Không tạo được PR.' }
