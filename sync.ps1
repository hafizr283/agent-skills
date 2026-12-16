<#
.SYNOPSIS
Sync Antigravity / agent skills and global GEMINI.md with hafizr283/agent-skills.

.DESCRIPTION
- Push (default): copies ~/.gemini/GEMINI.md, ~/.gemini/config/skills/* (excluding junctions),
  and ~/.agents/skills/* into this repository, scans staged diffs for secrets, commits, and pushes.
- Restore: installs GEMINI.md, config-skills/*, and agents-skills/* back into ~/.gemini and ~/.agents.
#>
[CmdletBinding()]
param(
    [ValidateSet("Push", "Restore")]
    [string]$Mode = "Push",
    [string]$CommitMessage = "",
    [switch]$NoPush
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$RepoRoot = $PSScriptRoot
$UserHome = [Environment]::GetFolderPath("UserProfile")
$GeminiMd = Join-Path $UserHome ".gemini\GEMINI.md"
$ConfigSkills = Join-Path $UserHome ".gemini\config\skills"
$AgentsSkills = Join-Path $UserHome ".agents\skills"

function Sync-SkillRoot {
    param(
        [Parameter(Mandatory)][string]$SourceRoot,
        [Parameter(Mandatory)][string]$DestRoot,
        [switch]$SkipJunctions,
        [switch]$MirrorDeletes
    )
    if (-not (Test-Path -LiteralPath $SourceRoot)) { return }
    New-Item -ItemType Directory -Force -Path $DestRoot | Out-Null

    # Skip dotfiles and optional junctions (e.g. remotion-best-practices linked to ~/.agents/skills)
    $sourceDirs = @(Get-ChildItem -LiteralPath $SourceRoot -Directory -Force | Where-Object {
        $_.Name -notlike ".*" -and
        (-not $SkipJunctions -or -not ($_.Attributes -band [IO.FileAttributes]::ReparsePoint))
    })
    $expectedNames = @($sourceDirs | ForEach-Object { $_.Name })

    if ($MirrorDeletes) {
        Get-ChildItem -LiteralPath $DestRoot -Directory -Force | Where-Object {
            $_.Name -notin $expectedNames
        } | ForEach-Object {
            Remove-Item -LiteralPath $_.FullName -Recurse -Force
        }
    }

    foreach ($dir in $sourceDirs) {
        $target = Join-Path $DestRoot $dir.Name
        if ($MirrorDeletes -and (Test-Path -LiteralPath $target)) {
            Remove-Item -LiteralPath $target -Recurse -Force
        }
        Copy-Item -LiteralPath $dir.FullName -Destination $DestRoot -Recurse -Force
    }
}

function Assert-NoSecretsStaged {
    param([string]$Repo)
    $diff = git -C $Repo diff --cached -U0
    if (-not $diff) { return }
    $secretRegex = '(ghp_[A-Za-z0-9]{20,}|gho_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|AIza[0-9A-Za-z_-]{20,}|sk-[0-9A-Za-z]{20,}|BEGIN (RSA|OPENSSH|EC) PRIVATE KEY)'
    $hits = $diff | Where-Object { $_ -match '^\+[^+]' -and $_ -match $secretRegex }
    if ($hits) {
        throw "Aborted sync: potential secret/token pattern detected in staged diff."
    }
}

if ($Mode -eq "Restore") {
    New-Item -ItemType Directory -Force -Path (Split-Path $GeminiMd -Parent) | Out-Null
    Copy-Item -LiteralPath (Join-Path $RepoRoot "GEMINI.md") -Destination $GeminiMd -Force
    Sync-SkillRoot -SourceRoot (Join-Path $RepoRoot "config-skills") -DestRoot $ConfigSkills
    Sync-SkillRoot -SourceRoot (Join-Path $RepoRoot "agents-skills") -DestRoot $AgentsSkills
    Write-Host "Restored GEMINI.md, config-skills, and agents-skills to $UserHome."
    exit 0
}

# Mode: Push
if (Test-Path -LiteralPath $GeminiMd) {
    Copy-Item -LiteralPath $GeminiMd -Destination (Join-Path $RepoRoot "GEMINI.md") -Force
}
Sync-SkillRoot -SourceRoot $ConfigSkills -DestRoot (Join-Path $RepoRoot "config-skills") -SkipJunctions -MirrorDeletes
Sync-SkillRoot -SourceRoot $AgentsSkills -DestRoot (Join-Path $RepoRoot "agents-skills") -MirrorDeletes

git -C $RepoRoot add -A
$status = git -C $RepoRoot status --porcelain
if (-not $status) {
    Write-Host "No skill or GEMINI.md changes to sync."
    exit 0
}

Assert-NoSecretsStaged -Repo $RepoRoot

if (-not $CommitMessage) {
    $changed = @(git -C $RepoRoot diff --cached --name-only | ForEach-Object {
        $parts = $_ -split '/'
        if ($parts.Count -ge 2 -and ($parts[0] -in @("config-skills", "agents-skills"))) { "$($parts[0])/$($parts[1])" } else { $_ }
    } | Select-Object -Unique)
    $preview = ($changed | Select-Object -First 4) -join ", "
    if ($changed.Count -gt 4) { $preview += " (+$($changed.Count - 4) more)" }
    $CommitMessage = "chore(skills): sync $preview"
}

git -C $RepoRoot commit -m $CommitMessage
if ($LASTEXITCODE -ne 0) { throw "git commit failed." }

if (-not $NoPush) {
    $hasRemoteMain = git -C $RepoRoot ls-remote --heads origin main
    if ($hasRemoteMain) {
        git -C $RepoRoot pull --rebase origin main
        if ($LASTEXITCODE -ne 0) { throw "git pull --rebase failed." }
    }
    git -C $RepoRoot push -u origin main
    if ($LASTEXITCODE -ne 0) { throw "git push failed. Ensure GitHub auth for hafizr283 is active." }
}

Write-Host "Synced and pushed skills to hafizr283/agent-skills."
