# SPDX-License-Identifier: BSD-3-Clause
# Copyright (c) 2026 The H Project Contributors
#
# Build and install hbench (hlbench.exe, hlbench-gui.exe, and benchmark suite
# data) on Windows via PowerShell, add the bin directory to the user PATH, and
# create a Start Menu shortcut for hlbench-gui.
#
# Remote usage:
#   irm https://raw.githubusercontent.com/hlangdev/hbench/main/scripts/install.ps1 | iex
# Local checkout usage:
#   .\scripts\install.ps1 -Local [-Prefix DIR] [-Offline] [-NoPath]

[CmdletBinding()]
param(
    [string]$Prefix = "",
    [switch]$Local,
    [switch]$Offline,
    [switch]$NoPath
)

$ErrorActionPreference = "Stop"

$RepoUrl = if ($env:HBENCH_REPO) { $env:HBENCH_REPO } else { "https://github.com/hlangdev/hbench.git" }
$ZipUrl = if ($env:HBENCH_ZIP) { $env:HBENCH_ZIP } else { "https://github.com/hlangdev/hbench/archive/refs/heads/main.zip" }
$HInstallUrl = "https://h-lang.dev/install.ps1"

if ([string]::IsNullOrWhiteSpace($Prefix)) {
    $Prefix = if ($env:HBENCH_PREFIX) {
        $env:HBENCH_PREFIX
    } elseif ($env:LOCALAPPDATA) {
        Join-Path $env:LOCALAPPDATA "hbench"
    } else {
        Join-Path $env:USERPROFILE ".local\hbench"
    }
}

function Add-SessionPath {
    param([string]$Dir)
    if ($Dir -and (Test-Path $Dir) -and -not (($env:Path -split ";") -contains $Dir)) {
        $env:Path = "$Dir;$env:Path"
    }
}

Add-SessionPath (Join-Path $Prefix "bin")
if ($env:LOCALAPPDATA) {
    Add-SessionPath (Join-Path $env:LOCALAPPDATA "h-lang\bin")
    Add-SessionPath (Join-Path $env:LOCALAPPDATA "h\bin")
}
if ($env:USERPROFILE) {
    Add-SessionPath (Join-Path $env:USERPROFILE ".local\bin")
}

if (-not (Get-Command hlc -ErrorAction SilentlyContinue)) {
    if ($Offline) {
        throw "hbench install: 'hlc' not found on PATH (and -Offline was set)."
    }
    Write-Host "Installing H toolchain (hlc)..."
    Invoke-Expression (Invoke-RestMethod -Uri $HInstallUrl)
    if ($env:LOCALAPPDATA) {
        Add-SessionPath (Join-Path $env:LOCALAPPDATA "h-lang\bin")
        Add-SessionPath (Join-Path $env:LOCALAPPDATA "h\bin")
    }
    if ($env:USERPROFILE) {
        Add-SessionPath (Join-Path $env:USERPROFILE ".local\bin")
    }
    $userPath = [Environment]::GetEnvironmentVariable("Path", "User")
    if ($userPath) {
        foreach ($p in ($userPath -split ";")) { Add-SessionPath $p }
    }
    if (-not (Get-Command hlc -ErrorAction SilentlyContinue)) {
        throw "hbench install: 'hlc' still not found after installing H."
    }
}

$ScriptDir = if ($PSScriptRoot) { $PSScriptRoot } else { "" }
$RootCand = if ($ScriptDir) { Split-Path -Parent $ScriptDir } else { "" }
$TmpDir = ""

try {
    $isLocalRepo = $false
    if ($RootCand -and (Test-Path (Join-Path $RootCand "h.toml")) `
        -and (Test-Path (Join-Path $RootCand "src\main.hln")) `
        -and (Test-Path (Join-Path $RootCand "benchmarks"))) {
        $isLocalRepo = $true
    }

    if ($Local -or $isLocalRepo) {
        if (-not $isLocalRepo) {
            throw "hbench install: -Local was set, but repository root was not found."
        }
        $SrcDir = $RootCand
    } else {
        $TmpDir = Join-Path ([System.IO.Path]::GetTempPath()) ("hbench-install-" + [System.Guid]::NewGuid().ToString("N"))
        New-Item -ItemType Directory -Path $TmpDir -Force | Out-Null
        if (Get-Command git -ErrorAction SilentlyContinue) {
            Write-Host "Cloning hbench from $RepoUrl..."
            & git clone --depth 1 $RepoUrl (Join-Path $TmpDir "hbench")
            if ($LASTEXITCODE -ne 0) { throw "git clone failed with exit code $LASTEXITCODE" }
            $SrcDir = Join-Path $TmpDir "hbench"
        } else {
            Write-Host "Downloading hbench source archive..."
            $ZipPath = Join-Path $TmpDir "hbench.zip"
            Invoke-WebRequest -Uri $ZipUrl -OutFile $ZipPath -UseBasicParsing
            Expand-Archive -Path $ZipPath -DestinationPath $TmpDir -Force
            $SrcDir = Join-Path $TmpDir "hbench-main"
        }
    }

    $HllibsDir = $env:HLLIBS_DIR
    if (-not $HllibsDir -or -not (Test-Path (Join-Path $HllibsDir "hlgui\src"))) {
        $Sibling = Join-Path (Split-Path -Parent $SrcDir) "hllibs"
        if (Test-Path (Join-Path $Sibling "hlgui\src")) {
            $HllibsDir = $Sibling
        } else {
            if (-not $Offline -and (Get-Command hlpkg -ErrorAction SilentlyContinue) -and (Test-Path (Join-Path $SrcDir "h.lock"))) {
                Push-Location $SrcDir
                try {
                    & hlpkg sync --locked 2>$null
                    if ($LASTEXITCODE -ne 0) { & hlpkg sync 2>$null }
                } finally {
                    Pop-Location
                }
            }
            $CacheRoots = @()
            if ($env:XDG_CACHE_HOME) { $CacheRoots += (Join-Path $env:XDG_CACHE_HOME "h\pkg") }
            if ($env:LOCALAPPDATA) { $CacheRoots += (Join-Path $env:LOCALAPPDATA "h\pkg") }
            if ($env:USERPROFILE) { $CacheRoots += (Join-Path $env:USERPROFILE ".cache\h\pkg") }
            foreach ($cr in $CacheRoots) {
                if (Test-Path $cr) {
                    $cands = Get-ChildItem -Path $cr -Directory -Filter "hllibs-*" -ErrorAction SilentlyContinue
                    foreach ($c in $cands) {
                        if ((Test-Path (Join-Path $c.FullName "hlgui\src")) `
                            -and (Test-Path (Join-Path $c.FullName "hlgraphics\src")) `
                            -and (Test-Path (Join-Path $c.FullName "hlwin\src"))) {
                            $HllibsDir = $c.FullName
                            break
                        }
                    }
                }
                if ($HllibsDir) { break }
            }
        }
    }

    if (-not $HllibsDir -or -not (Test-Path (Join-Path $HllibsDir "hlgui\src"))) {
        throw "hbench install: unable to locate hllibs dependencies (tried ..\hllibs and hlpkg cache)."
    }

    $BuildDir = Join-Path $SrcDir "build"
    $IncDir = Join-Path $BuildDir ".inc"
    New-Item -ItemType Directory -Path $IncDir -Force | Out-Null

    foreach ($mod in @("hlgui", "hlgraphics", "hlwin")) {
        $dst = Join-Path $IncDir $mod
        $src = Join-Path $HllibsDir "$mod\src"
        if (Test-Path $dst) {
            Remove-Item -Path $dst -Recurse -Force
        }
        try {
            New-Item -ItemType Junction -Path $dst -Target $src | Out-Null
        } catch {
            Copy-Item -Path $src -Destination $dst -Recurse -Force
        }
    }

    $IncArgs = @(
        "-I", (Join-Path $SrcDir "src"),
        "-I", $IncDir,
        "-I", (Join-Path $HllibsDir "hlgui\src"),
        "-I", (Join-Path $HllibsDir "hlgraphics\src"),
        "-I", (Join-Path $HllibsDir "hlwin\src")
    )

    Write-Host "Building hlbench.exe and hlbench-gui.exe..."
    $CliOut = Join-Path $BuildDir "hlbench.exe"
    $GuiOut = Join-Path $BuildDir "hlbench-gui.exe"

    & hlc -O2 @IncArgs (Join-Path $SrcDir "src\main.hln") -o $CliOut
    if ($LASTEXITCODE -ne 0) { throw "hlc failed building hlbench.exe (exit $LASTEXITCODE)" }

    & hlc -O2 @IncArgs (Join-Path $SrcDir "src\gui_main.hln") -o $GuiOut
    if ($LASTEXITCODE -ne 0) { throw "hlc failed building hlbench-gui.exe (exit $LASTEXITCODE)" }

    $BinDir = Join-Path $Prefix "bin"
    $ShareDir = Join-Path $Prefix "share\hbench"
    New-Item -ItemType Directory -Path $BinDir -Force | Out-Null
    New-Item -ItemType Directory -Path $ShareDir -Force | Out-Null

    Copy-Item -Path $CliOut -Destination (Join-Path $BinDir "hlbench.exe") -Force
    Copy-Item -Path $GuiOut -Destination (Join-Path $BinDir "hlbench-gui.exe") -Force

    $BenchDst = Join-Path $ShareDir "benchmarks"
    if (Test-Path $BenchDst) { Remove-Item -Path $BenchDst -Recurse -Force }
    Copy-Item -Path (Join-Path $SrcDir "benchmarks") -Destination $BenchDst -Recurse -Force

    $ConcSrc = Join-Path $SrcDir "conciseness"
    if (Test-Path $ConcSrc) {
        $ConcDst = Join-Path $ShareDir "conciseness"
        if (Test-Path $ConcDst) { Remove-Item -Path $ConcDst -Recurse -Force }
        Copy-Item -Path $ConcSrc -Destination $ConcDst -Recurse -Force
    }

    if (-not $NoPath) {
        $CurrentUserPath = [Environment]::GetEnvironmentVariable("Path", "User")
        $Entries = if ($CurrentUserPath) { $CurrentUserPath -split ";" | Where-Object { $_ -ne "" } } else { @() }
        if (-not ($Entries -contains $BinDir)) {
            $NewPath = ($Entries + $BinDir) -join ";"
            [Environment]::SetEnvironmentVariable("Path", $NewPath, "User")
            Write-Host "Added $BinDir to user PATH (open a new terminal to pick it up)."
        }
        Add-SessionPath $BinDir
    }

    if ($env:APPDATA) {
        try {
            $StartMenuDir = Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs"
            if (Test-Path $StartMenuDir) {
                $ShortcutPath = Join-Path $StartMenuDir "hbench.lnk"
                $WshShell = New-Object -ComObject WScript.Shell
                $Shortcut = $WshShell.CreateShortcut($ShortcutPath)
                $Shortcut.TargetPath = Join-Path $BinDir "hlbench-gui.exe"
                $Shortcut.WorkingDirectory = $ShareDir
                $Shortcut.Description = "Cross-Language Benchmark Explorer"
                $Shortcut.Save()
                Write-Host "Start Menu shortcut created at $ShortcutPath"
            }
        } catch {
            Write-Warning "Could not create Start Menu shortcut: $_"
        }
    }

    Write-Host "Installed hlbench.exe and hlbench-gui.exe to $BinDir"
    Write-Host "Installed benchmark suite data to $BenchDst"
} finally {
    if ($TmpDir -and (Test-Path $TmpDir)) {
        Remove-Item -Path $TmpDir -Recurse -Force -ErrorAction SilentlyContinue
    }
}
