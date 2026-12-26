# GRINDLINE installer helper (0.7.13). Guards empty shortcut TargetPath before Split-Path.
param(
    [Parameter(Mandatory = $true)][ValidateSet('copy', 'shortcuts')][string]$Step,
    [Parameter(Mandatory = $true)][string]$Source,
    [Parameter(Mandatory = $true)][string]$Dest
)
$ErrorActionPreference = 'Stop'
$Source = [IO.Path]::GetFullPath($Source.TrimEnd('\', '"', ' '))
$Dest = [IO.Path]::GetFullPath($Dest.TrimEnd('\', '"', ' '))
$PlayerFiles = @('grindline_settings.json')
$PlayerDirs = @('saves')
$Shell = New-Object -ComObject WScript.Shell

function Get-ShortcutFolders {
    $sm = Join-Path ([Environment]::GetFolderPath('Programs')) 'Simulacrum Studios'
    @([Environment]::GetFolderPath('Desktop'), $sm, [Environment]::GetFolderPath('Programs')) |
        Where-Object { $_ -and (Test-Path -LiteralPath $_) } | Select-Object -Unique
}

function Get-GrindlineShortcuts {
    foreach ($dir in Get-ShortcutFolders) {
        foreach ($f in Get-ChildItem -LiteralPath $dir -Filter '*.lnk' -File -ErrorAction SilentlyContinue) {
            try { $lnk = $Shell.CreateShortcut($f.FullName) } catch { continue }
            $t = [string]$lnk.TargetPath
            if ([string]::IsNullOrWhiteSpace($t)) { continue }
            $leaf = Split-Path $t -Leaf
            $isGame = ($leaf -like 'Play-Grindline*.cmd') -or ($leaf -ieq 'GRINDLINE.cmd') -or ($leaf -like 'grindline*.py') -or
                      (($leaf -eq 'Install-Game.cmd') -and ((Split-Path $t -Parent) -like '*grindline*'))
            if ($isGame) {
                [pscustomobject]@{ Path = $f.FullName; Target = $t; Folder = (Split-Path $t -Parent); Leaf = $leaf; Link = $lnk }
            }
        }
    }
}

function Copy-PlayerData([string]$from, [string]$to) {
    $n = 0
    foreach ($name in $PlayerFiles) {
        $s = Join-Path $from $name; $d = Join-Path $to $name
        if ((Test-Path -LiteralPath $s -PathType Leaf) -and -not (Test-Path -LiteralPath $d)) { Copy-Item -LiteralPath $s -Destination $d; $n++ }
    }
    foreach ($name in $PlayerDirs) {
        $sd = Join-Path $from $name
        if (-not (Test-Path -LiteralPath $sd -PathType Container)) { continue }
        foreach ($f in Get-ChildItem -LiteralPath $sd -Recurse -File) {
            $rel = $f.FullName.Substring($sd.Length).TrimStart('\')
            $d = Join-Path (Join-Path $to $name) $rel
            if (-not (Test-Path -LiteralPath $d)) {
                New-Item -ItemType Directory -Force -Path (Split-Path $d -Parent) | Out-Null
                Copy-Item -LiteralPath $f.FullName -Destination $d; $n++
            }
        }
    }
    return $n
}

if ($Step -eq 'copy') {
    New-Item -ItemType Directory -Force -Path $Dest | Out-Null
    if ($Source -ine $Dest) {
        $copied = 0
        foreach ($f in Get-ChildItem -LiteralPath $Source -Recurse -File) {
            $rel = $f.FullName.Substring($Source.Length).TrimStart('\')
            $top = ($rel -split '\\')[0]
            if ($PlayerDirs -contains $top -or $PlayerFiles -contains $rel -or $rel -like '*__pycache__*') { continue }
            $d = Join-Path $Dest $rel
            New-Item -ItemType Directory -Force -Path (Split-Path $d -Parent) | Out-Null
            Copy-Item -LiteralPath $f.FullName -Destination $d -Force
            $copied++
        }
        Write-Host "  Copied $copied game files to $Dest (your saves there are kept)."
        # 0.7.16: code files left over from an older copy must not load into the new build (on 12-21 a stray
        # grindline_bubble.py from the afternoon drew a cream sheet over every menu). Any .py in the game folder
        # or grindline_libhelp that this build does not ship is MOVED to _Delete\stale_code_<time> (never
        # deleted: one place for the owner to empty). Saves, settings, art, audio and tools are not touched.
        # 0.7.16 r2 (NetRunner): the sweep trusts the source to be the whole build. Run from a folder that holds
        # only some files it would set most of the game aside. So it runs only when the source has its
        # MANIFEST_*.txt and every .py file that manifest names.
        $whole = $false
        try {
            $man = Get-ChildItem -LiteralPath $Source -Filter 'MANIFEST_*.txt' -File -ErrorAction SilentlyContinue | Select-Object -First 1
            if ($man) {
                $whole = $true
                $named = 0
                foreach ($ln in Get-Content -LiteralPath $man.FullName) {
                    $two = ($ln.Trim() -split '\s+', 2)
                    if ($two.Count -lt 2) { continue }
                    $relm = $two[1].Trim()
                    if ($relm -notlike '*.py') { continue }
                    $named++
                    if (-not (Test-Path -LiteralPath (Join-Path $Source ($relm -replace '/', '\')) -PathType Leaf)) { $whole = $false; break }
                }
                if ($named -lt 20) { $whole = $false }
            }
        } catch { $whole = $false }
        if (-not $whole) {
            Write-Host "  This folder is not a whole build (no manifest, or files the manifest names are missing), so old code files were left where they are."
        }
        if ($whole) { try {
            $stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
            $moved = 0
            foreach ($sub in @('', 'grindline_libhelp')) {
                $dd = if ($sub) { Join-Path $Dest $sub } else { $Dest }
                $sd = if ($sub) { Join-Path $Source $sub } else { $Source }
                if (-not (Test-Path -LiteralPath $dd -PathType Container)) { continue }
                foreach ($f in Get-ChildItem -LiteralPath $dd -Filter '*.py' -File -ErrorAction SilentlyContinue) {
                    if (Test-Path -LiteralPath (Join-Path $sd $f.Name) -PathType Leaf) { continue }
                    $bin = Join-Path $env:USERPROFILE ("Downloads\_Delete\GRINDLINE_$stamp\old_code")     # 0.8.2: one place to empty (Doc, NetRunner)
                    if ($sub) { $bin = Join-Path $bin $sub }
                    New-Item -ItemType Directory -Force -Path $bin | Out-Null
                    Move-Item -LiteralPath $f.FullName -Destination (Join-Path $bin $f.Name) -Force
                    $moved++
                }
            }
            if ($moved -gt 0) { Write-Host "  Moved $moved code files from an older copy to Downloads\_Delete\GRINDLINE_$stamp\old_code (nothing was deleted)." }
        } catch {
            Write-Host "  Could not set aside old code files: $($_.Exception.Message). The install continues."
        } }
        foreach ($oldCmd in Get-ChildItem -LiteralPath $Dest -Filter 'Play-Grindline*.cmd' -File -ErrorAction SilentlyContinue) {
            # 0.8.1 (Doc's ruling, 12-22): an installer moves, it never deletes. One place for Michael to empty.
            try {
                $away = Join-Path $env:USERPROFILE ('Downloads\_Delete\GRINDLINE_' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
                New-Item -ItemType Directory -Force -Path $away -ErrorAction Stop | Out-Null
                Move-Item -LiteralPath $oldCmd.FullName -Destination (Join-Path $away $oldCmd.Name) -Force -ErrorAction Stop
                Write-Host "  Moved the old $($oldCmd.Name) to $away."
            } catch { Write-Host "  Left the old $($oldCmd.Name) where it is." }
        }
        # 0.8.1: the game is in place by now. An old launcher or save that Windows holds on to must not turn that into "could not copy".
        try { Copy-PlayerData $Source $Dest | Out-Null } catch { Write-Host "  A save in this folder could not be copied: $($_.Exception.Message)" }
    }
    try {
    $old = @(Get-GrindlineShortcuts | ForEach-Object { $_.Folder } | Where-Object { $_ -and ($_ -ine $Dest) -and (Test-Path -LiteralPath $_) } | Select-Object -Unique)
    foreach ($o in $old) { Copy-PlayerData $o $Dest | Out-Null }
    } catch { Write-Host "  Could not look through an older copy for saves: $($_.Exception.Message). The game itself is copied." }
    exit 0
}

if ($Step -eq 'shortcuts') {
    $ico = Join-Path $Dest 'grindline.ico'
    $sm = Join-Path ([Environment]::GetFolderPath('Programs')) 'Simulacrum Studios'
    New-Item -ItemType Directory -Force -Path $sm | Out-Null
    function Set-Lnk([string]$path, [string]$cmd, [string]$desc) {
        $s = $Shell.CreateShortcut($path)
        $s.TargetPath = (Join-Path $Dest $cmd)
        $s.WorkingDirectory = $Dest
        if (Test-Path -LiteralPath $ico) { $s.IconLocation = $ico }
        $s.Description = $desc
        $s.Save()
    }
    foreach ($d in @([Environment]::GetFolderPath('Desktop'), $sm)) {
        Set-Lnk (Join-Path $d 'GRINDLINE.lnk') 'GRINDLINE.cmd' 'GRINDLINE - Crosstown Tabletop Edition'
    }
    foreach ($l in Get-GrindlineShortcuts) { try {
        if ($l.Folder -ieq $Dest -and (Test-Path -LiteralPath $l.Target)) { continue }
        $leaf = $l.Leaf
        if ($leaf -eq 'Install-Game.cmd' -or $leaf -like 'Play-Grindline*.cmd' -or -not (Test-Path -LiteralPath (Join-Path $Dest $leaf))) { $leaf = 'GRINDLINE.cmd' }
        $l.Link.TargetPath = (Join-Path $Dest $leaf)
        $l.Link.WorkingDirectory = $Dest
        if (Test-Path -LiteralPath $ico) { $l.Link.IconLocation = $ico }
        $l.Link.Save()
    } catch { Write-Host "  An older shortcut still points at the old copy: $($_.Exception.Message)" } }
    exit 0
}
