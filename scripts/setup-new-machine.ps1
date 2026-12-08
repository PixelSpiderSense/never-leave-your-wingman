# setup-new-machine.ps1 — install this repo's Claude Code and Codex global setup (rules, settings,
# commands, skills, agents) on this machine.
#
# On a new machine:
#   1. Install Claude Code and git, sign in to Claude once.
#   2. Clone this repo to $env:USERPROFILE\SecondBrain
#   3. From the repo root:  powershell -ExecutionPolicy Bypass -File scripts\setup-new-machine.ps1
#
# Safe to re-run any time to pull the latest global CLAUDE.md / commands onto this machine.

$vault = Split-Path $PSScriptRoot -Parent
$claudeHome = Join-Path $env:USERPROFILE ".claude"

New-Item -ItemType Directory -Force (Join-Path $claudeHome "commands") | Out-Null

# Global instructions: vault copy is canonical, but never overwrite blind —
# show what would change and confirm, so a tampered/unexpected vault copy can't
# silently become global instructions on this machine.
$srcClaudeMd = Join-Path $vault ".claude\global\CLAUDE.md"
$dstClaudeMd = Join-Path $claudeHome "CLAUDE.md"
if ((Test-Path $dstClaudeMd) -and
    ((Get-FileHash $srcClaudeMd).Hash -ne (Get-FileHash $dstClaudeMd).Hash)) {
    Write-Host "CLAUDE.md differs from the vault copy:"
    git --no-pager diff --no-index -- $dstClaudeMd $srcClaudeMd
    $ans = Read-Host "Overwrite $dstClaudeMd with the vault copy? (y/N)"
    if ($ans -match '^[Yy]') {
        Copy-Item $srcClaudeMd $dstClaudeMd -Force
        Write-Host "Updated CLAUDE.md"
    } else {
        Write-Host "Skipped CLAUDE.md - left untouched"
    }
} else {
    Copy-Item $srcClaudeMd $dstClaudeMd -Force
}

# Codex reads ~/.codex/AGENTS.md as its global instructions; install the same shared file.
$codexHome = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $env:USERPROFILE ".codex" }
$dstCodex = Join-Path $codexHome "AGENTS.md"
if (-not (Test-Path $codexHome)) {
    Write-Host "Codex not found at $codexHome - skipped Codex AGENTS.md"
} elseif (-not (Test-Path $dstCodex)) {
    Copy-Item $srcClaudeMd $dstCodex
    Write-Host "Installed Codex AGENTS.md"
} elseif ((Get-FileHash $srcClaudeMd).Hash -ne (Get-FileHash $dstCodex).Hash) {
    Write-Host "Codex AGENTS.md differs from the vault copy:"
    git --no-pager diff --no-index -- $dstCodex $srcClaudeMd
    $codexAnswer = Read-Host "Overwrite $dstCodex with the vault copy? (y/N)"
    if ($codexAnswer -match '^[Yy]') {
        Copy-Item $srcClaudeMd $dstCodex -Force
        Write-Host "Updated Codex AGENTS.md"
    } else {
        Write-Host "Skipped Codex AGENTS.md - left untouched"
    }
}

# Settings: seed only if missing, so per-machine tweaks are never clobbered.
$settings = Join-Path $claudeHome "settings.json"
if (-not (Test-Path $settings)) {
    $settingsTemplate = Get-Content (Join-Path $vault ".claude\global\settings.json") -Raw
    if (-not ($settingsTemplate.Contains("__SECONDBRAIN_VAULT__") -and $settingsTemplate.Contains("__PYTHON__"))) {
        throw "Settings template is missing a placeholder"
    }
    $vaultForHook = $vault.Replace('\', '/')
    $configuredSettings = $settingsTemplate.Replace("__SECONDBRAIN_VAULT__", $vaultForHook).Replace("__PYTHON__", "python")
    $configuredSettings | ConvertFrom-Json | Out-Null
    [System.IO.File]::WriteAllText($settings, $configuredSettings, (New-Object System.Text.UTF8Encoding $false))
    Write-Host "Seeded settings.json"
} else {
    Write-Host "settings.json already exists - left untouched (canonical copy: .claude\global\settings.json)"
}

# Slash commands, global skills and agents, and the harness map: show changes before replacing a customized copy.
$installs = foreach ($pair in @(@(".claude\commands", "commands"), @(".claude\global\skills", "skills"), @(".claude\global\agents", "agents"))) {
    $root = Join-Path $vault $pair[0]
    foreach ($file in (Get-ChildItem -LiteralPath $root -File -Recurse | Sort-Object FullName)) {
        @{ Source = $file; Destination = Join-Path $claudeHome (Join-Path $pair[1] $file.FullName.Substring($root.Length + 1)) }
    }
}
$installs += @{ Source = Get-Item (Join-Path $vault ".claude\global\HARNESS.md"); Destination = Join-Path $claudeHome "HARNESS.md" }
foreach ($item in $installs) {
    $command = $item.Source
    $destination = $item.Destination
    New-Item -ItemType Directory -Force (Split-Path $destination -Parent) | Out-Null
    if (Test-Path -LiteralPath $destination) {
        $sourceHash = (Get-FileHash -LiteralPath $command.FullName -ErrorAction Stop).Hash
        $destinationHash = (Get-FileHash -LiteralPath $destination -ErrorAction Stop).Hash
        if ($sourceHash -eq $destinationHash) { continue }
        git --no-pager diff --no-index -- $destination $command.FullName
        if ($LASTEXITCODE -gt 1) { throw "Could not compare $destination" }
        $commandAnswer = Read-Host "Overwrite $destination with the vault copy? (y/N)"
        if ($commandAnswer -notmatch '^(y|yes)$') {
            Write-Host "Skipped $destination - left untouched"
            continue
        }
        if (((Get-FileHash -LiteralPath $command.FullName -ErrorAction Stop).Hash -ne $sourceHash) -or
            ((Get-FileHash -LiteralPath $destination -ErrorAction Stop).Hash -ne $destinationHash)) {
            throw "Command changed during confirmation; rerun setup to review it again: $destination"
        }
    }
    Copy-Item -LiteralPath $command.FullName -Destination $destination -Force -ErrorAction Stop
}

# Vault git hooks
git -C $vault config core.hooksPath .githooks

Write-Host "Done. Check the messages above for anything skipped. Target: $claudeHome"

# Global CLAUDE.md expects the vault at $HOME/SecondBrain.
if ($vault -ne (Join-Path $env:USERPROFILE "SecondBrain")) {
    Write-Warning "Global CLAUDE.md expects the vault at $env:USERPROFILE\SecondBrain, but this checkout is '$vault' - move it there."
}
