# Install ona-dev-environment as a local Cowork plugin on Windows.
#
# Copies this folder into Cowork's persistent .remote-plugins directory under
# %APPDATA%\Claude\local-agent-mode-sessions\.remote-plugins\plugin_ona-dev-environment\
# Cowork picks up plugins from that directory at app start.
#
# Run from PowerShell (not cmd.exe). Default behaviour:
#   1. Validates the plugin manifest exists at .claude-plugin/plugin.json
#   2. Strips __pycache__ caches from the copy
#   3. Copies into the plugins directory
#   4. Reports the destination
#
# Usage:
#   .\install-local.ps1                       # install with auto-detected path
#   .\install-local.ps1 -Force                # overwrite existing install
#   .\install-local.ps1 -Target "C:\path"     # install to an explicit plugins directory
#   .\install-local.ps1 -Uninstall            # remove an existing install
#
# After install, restart Cowork (close and reopen the desktop app) so the
# plugin is loaded.

[CmdletBinding()]
param(
    [string]$Target,
    [switch]$Force,
    [switch]$Uninstall
)

$ErrorActionPreference = "Stop"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$PluginName = "ona-dev-environment"
$PluginDirName = "plugin_$PluginName"

function Find-CoworkPluginsDir {
    $base = Join-Path $env:APPDATA "Claude\local-agent-mode-sessions\.remote-plugins"
    if (-not (Test-Path $base)) {
        # Try to create it — Cowork creates this dir on first remote-plugin install
        New-Item -ItemType Directory -Path $base -Force | Out-Null
        Write-Host "Created plugins directory: $base"
    }
    return $base
}

if ($Target) {
    $PluginsDir = $Target
} else {
    $PluginsDir = Find-CoworkPluginsDir
}
$Dest = Join-Path $PluginsDir $PluginDirName

Write-Host "Cowork plugins folder: $PluginsDir"
Write-Host "Destination:           $Dest"

if ($Uninstall) {
    if (Test-Path $Dest) {
        Remove-Item -Recurse -Force $Dest
        Write-Host "Removed $Dest"
    } else {
        Write-Host "Nothing to uninstall — $Dest does not exist."
    }
    exit 0
}

# Source sanity check — verify plugin manifest is intact
$Manifest = Join-Path $ScriptDir ".claude-plugin\plugin.json"
if (-not (Test-Path $Manifest)) {
    throw "plugin.json not found at $Manifest. Run install-local.ps1 from the ona-dev-environment-plugin folder."
}
$ManifestText = Get-Content $Manifest -Raw
if ($ManifestText -notmatch '"name"\s*:\s*"ona-dev-environment"') {
    throw "plugin.json does not declare 'name': 'ona-dev-environment'. Refusing to install."
}

if (Test-Path $Dest) {
    if (-not $Force) {
        throw "$Dest already exists. Re-run with -Force to overwrite, or -Uninstall first."
    }
    Write-Host "Removing existing install (because -Force)..."
    Remove-Item -Recurse -Force $Dest
}

# Build a clean copy in a temp staging area so we can strip pycache before copying
$Staging = Join-Path $env:TEMP ("ona-dev-plugin-staging-" + [guid]::NewGuid().ToString())
New-Item -ItemType Directory -Path $Staging | Out-Null
try {
    # Copy everything except install-local.ps1 itself, .git, .DS_Store, *.zip, dist
    Get-ChildItem $ScriptDir -Force | Where-Object {
        $_.Name -notin @("install-local.ps1", ".git", ".DS_Store", "dist", "ona-dev-environment-plugin.zip")
    } | ForEach-Object {
        Copy-Item -Recurse -Force -Path $_.FullName -Destination $Staging
    }

    # Strip pycache and *.pyc anywhere in the staging tree
    Get-ChildItem $Staging -Recurse -Force -Directory -Filter "__pycache__" -ErrorAction SilentlyContinue |
        Remove-Item -Recurse -Force -ErrorAction SilentlyContinue
    Get-ChildItem $Staging -Recurse -Force -File -Filter "*.pyc" -ErrorAction SilentlyContinue |
        Remove-Item -Force -ErrorAction SilentlyContinue

    # Move staging into final destination
    New-Item -ItemType Directory -Path $Dest | Out-Null
    Get-ChildItem $Staging -Force | ForEach-Object {
        Copy-Item -Recurse -Force -Path $_.FullName -Destination $Dest
    }
} finally {
    Remove-Item -Recurse -Force $Staging -ErrorAction SilentlyContinue
}

Write-Host ""
Write-Host "Installed plugin '$PluginName' to:"
Write-Host "  $Dest"
Write-Host ""
Write-Host "Next steps:"
Write-Host '  1. If not already set: setx ONA_TOKEN "<your-pat>"'
Write-Host '  2. Close and reopen the Cowork desktop app so the new plugin loads.'
Write-Host '  3. Try a prompt like:  "spin up an Ona environment from https://github.com/octocat/Hello-World"'
