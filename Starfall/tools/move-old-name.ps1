# move-old-name.ps1  -  Simulacrum Studios.  Install-Game.cmd runs this after the new shortcuts are made.
# This game had another name. Its old launcher, icon and shortcuts are MOVED to Downloads\_Delete\<game>_<date>.
# Nothing is ever deleted, and saves are never touched: only the names listed in Install-Game.cmd are looked for.
$ErrorActionPreference = 'Stop'
$bin = Join-Path $env:USERPROFILE ('Downloads\_Delete\' + $env:GAME + '_' + (Get-Date -Format 'yyyy-MM-dd'))
$old = @($env:OLDFILES -split '\|' | Where-Object { $_ })
$script:moved = @()
$script:stuck = @()

function Move-Aside($path, $name) {
    if (-not (Test-Path -LiteralPath $path -PathType Leaf)) { return }
    try {
        if (-not (Test-Path -LiteralPath $bin)) { New-Item -ItemType Directory -Force -Path $bin | Out-Null }
        $to = Join-Path $bin $name
        $n = 2
        while (Test-Path -LiteralPath $to) {
            $to = Join-Path $bin ('{0} ({1}){2}' -f [IO.Path]::GetFileNameWithoutExtension($name), $n, [IO.Path]::GetExtension($name))
            $n++
        }
        Move-Item -LiteralPath $path -Destination $to
        $script:moved += $name
    } catch { $script:stuck += $name }
}

foreach ($f in $old) { Move-Aside (Join-Path $env:HERE $f) $f }

$shell = New-Object -ComObject WScript.Shell
$places = @(
    @('Desktop', [Environment]::GetFolderPath('Desktop')),
    @('Start', (Join-Path ([Environment]::GetFolderPath('Programs')) 'Simulacrum Studios'))
)
foreach ($p in $places) {
    $link = Join-Path $p[1] ($env:OLD1 + '.lnk')
    if (-not (Test-Path -LiteralPath $link -PathType Leaf)) { continue }
    # only a shortcut to our own old launcher: another maker may have a game with the same name
    try { $target = Split-Path -Leaf $shell.CreateShortcut($link).TargetPath } catch { $target = '' }
    if ($old -contains $target) { Move-Aside $link ($env:OLD1 + ' (' + $p[0] + ' shortcut).lnk') }
}

if ($script:moved.Count) { Write-Host ('   Moved to ' + $bin + ': ' + ($script:moved -join ', ')) }
if ($script:stuck.Count) { Write-Host ('   Left where they were, Windows would not move them: ' + ($script:stuck -join ', ')) }
exit 0
