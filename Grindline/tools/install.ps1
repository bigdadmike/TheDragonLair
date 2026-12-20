# GRINDLINE installer helper (0.7.4). Install-Game.cmd runs this; you don't need to run it yourself.
#   -Step copy       copies the game from where it was unzipped into the install folder,
#                    keeping the player's saves and settings, and brings saves over from an older install
#   -Step shortcuts  points the Desktop and Start menu GRINDLINE shortcuts at the install folder,
#                    including any older GRINDLINE shortcut that still points at another copy
param(
    [Parameter(Mandatory = $true)][ValidateSet('copy', 'shortcuts')][string]$Step,
    [Parameter(Mandatory = $true)][string]$Source,
    [Parameter(Mandatory = $true)][string]$Dest
)
$ErrorActionPreference = 'Stop'
$Source = [IO.Path]::GetFullPath($Source.TrimEnd('\', '"', ' '))
$Dest = [IO.Path]::GetFullPath($Dest.TrimEnd('\', '"', ' '))
$PlayerFiles = @('grindline_settings.json')          # files in the game folder that belong to the player
$PlayerDirs = @('saves')                              # folders in the game folder that belong to the player
$Shell = New-Object -ComObject WScript.Shell

function Get-ShortcutFolders {
    $sm = Join-Path ([Environment]::GetFolderPath('Programs')) 'Simulacrum Studios'
    @([Environment]::GetFolderPath('Desktop'), $sm, [Environment]::GetFolderPath('Programs')) |
        Where-Object { $_ -and (Test-Path -LiteralPath $_) } | Select-Object -Unique
}

function Get-GrindlineShortcuts {
    # Every .lnk on the Desktop or in the Start menu whose target is a GRINDLINE launcher or script
    foreach ($dir in Get-ShortcutFolders) {
        foreach ($f in Get-ChildItem -LiteralPath $dir -Filter '*.lnk' -File -ErrorAction SilentlyContinue) {
            try { $lnk = $Shell.CreateShortcut($f.FullName) } catch { continue }
            $t = [string]$lnk.TargetPath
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
    # Copies saves and settings from an older install, never replacing what the new folder already has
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
    if ($Source -ieq $Dest) {
        Write-Host "     The game is already in $Dest."
    } else {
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
        Write-Host "     Copied $copied game files to $Dest (your saves there are kept)."
        # 0.7.4: one launcher (GRINDLINE.cmd). Retire the older Play-*.cmd launchers this installer put here.
        foreach ($oldCmd in Get-ChildItem -LiteralPath $Dest -Filter 'Play-Grindline*.cmd' -File -ErrorAction SilentlyContinue) {
            Remove-Item -LiteralPath $oldCmd.FullName -Force
            Write-Host "     Retired the old launcher $($oldCmd.Name) (GRINDLINE.cmd does it all now)."
        }
        $moved = Copy-PlayerData $Source $Dest
        if ($moved) { Write-Host "     Brought over $moved save or settings file(s) from $Source." }
    }
    # Saves from an older install that a GRINDLINE shortcut still points at
    $old = @(Get-GrindlineShortcuts | ForEach-Object { $_.Folder } | Where-Object { $_ -and ($_ -ine $Dest) -and (Test-Path -LiteralPath $_) } | Select-Object -Unique)
    foreach ($o in $old) {
        $moved = Copy-PlayerData $o $Dest
        Write-Host "     Older copy found at $o ($moved save or settings file(s) brought over; that folder is left as it was)."
    }
    # The 3D town's building kit (Ninth Lamp 3D kit). The game looks in <game>\NinthLamp3D and next to the game folder.
    $destParent = Split-Path $Dest -Parent
    $haveKit = @((Join-Path $Dest 'NinthLamp3D'), (Join-Path $destParent 'NinthLamp3D'),
                 (Join-Path $destParent 'NinthLamp3D_frame\NinthLamp3D')) |
               Where-Object { Test-Path -LiteralPath (Join-Path $_ 'kit\kit.json') }
    if ($haveKit) {
        Write-Host "     3D town kit: $(@($haveKit)[0])"
    } else {
        $kitSrc = @()
        foreach ($b in @($old + $Source)) {
            if (-not $b) { continue }
            $p1 = Split-Path $b -Parent
            $kitSrc += @((Join-Path $p1 'NinthLamp3D'), (Join-Path $p1 'NinthLamp3D_frame\NinthLamp3D'))
            if ($p1) { $p2 = Split-Path $p1 -Parent; if ($p2) { $kitSrc += @((Join-Path $p2 'NinthLamp3D'), (Join-Path $p2 'Fun\NinthLamp3D')) } }
        }
        $d = $Source
        for ($i = 0; $i -lt 6 -and $d; $i++) {
            $d = Split-Path $d -Parent
            if ($d) { $kitSrc += (Join-Path $d 'Drops\GRINDLINE\phase3\NinthLamp3D_frame\NinthLamp3D') }
        }
        foreach ($g in @('G:\My Drive\#SS', 'G:\#SS', (Join-Path $env:USERPROFILE 'My Drive\#SS'))) {
            $kitSrc += (Join-Path $g 'Drops\GRINDLINE\phase3\NinthLamp3D_frame\NinthLamp3D')
        }
        $found = $kitSrc | Where-Object { $_ -and (Test-Path -LiteralPath (Join-Path $_ 'kit\kit.json')) } | Select-Object -First 1
        if ($found) {
            $kd = Join-Path $Dest 'NinthLamp3D'
            $n = 0
            foreach ($f in Get-ChildItem -LiteralPath $found -Recurse -File) {
                if ($f.FullName -like '*__pycache__*') { continue }
                $rel = $f.FullName.Substring($found.Length).TrimStart('\')
                $t = Join-Path $kd $rel
                New-Item -ItemType Directory -Force -Path (Split-Path $t -Parent) | Out-Null
                Copy-Item -LiteralPath $f.FullName -Destination $t -Force
                $n++
            }
            Write-Host "     3D town kit copied from $found ($n files)."
        } else {
            Write-Host "     3D town kit not found on this PC, so the town uses its simpler built-in pieces."
        }
    }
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
    # 1) the standard shortcuts (CreateShortcut + Save replaces an existing one of the same name)
    foreach ($d in @([Environment]::GetFolderPath('Desktop'), $sm)) {
        Set-Lnk (Join-Path $d 'GRINDLINE.lnk') 'GRINDLINE.cmd' 'GRINDLINE - Crosstown Tabletop Edition'
    }
    # 0.7.4: multiplayer, seasons and expansions are picked on the title screen, so the extra shortcut goes
    $mpl = Join-Path $sm 'GRINDLINE Multiplayer.lnk'
    if (Test-Path -LiteralPath $mpl) { Remove-Item -LiteralPath $mpl -Force; Write-Host "     Removed the old GRINDLINE Multiplayer shortcut (pick players on the title screen)." }
    # 2) any other GRINDLINE shortcut that still points at an older copy
    $fixed = 0
    foreach ($l in Get-GrindlineShortcuts) {
        if ($l.Folder -ieq $Dest -and (Test-Path -LiteralPath $l.Target)) { continue }
        $leaf = $l.Leaf
        if ($leaf -eq 'Install-Game.cmd' -or $leaf -like 'Play-Grindline*.cmd' -or -not (Test-Path -LiteralPath (Join-Path $Dest $leaf))) { $leaf = 'GRINDLINE.cmd' }
        $l.Link.TargetPath = (Join-Path $Dest $leaf)
        $l.Link.WorkingDirectory = $Dest
        if (Test-Path -LiteralPath $ico) { $l.Link.IconLocation = $ico }
        $l.Link.Save()
        $fixed++
        Write-Host "     Repointed $(Split-Path $l.Path -Leaf) (it opened $($l.Folder))."
    }
    Write-Host "     Desktop and Start menu shortcuts now open $Dest."
    exit 0
}
