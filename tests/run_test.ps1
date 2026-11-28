# Runs the G4HoodieDev harness in the installed game, flat (-nohmd) in a window, with the built G4Hoodie content
# plugin (G4Hoodie\Mods\G4Hoodie) installed for the run as GML\plugins\G4Hoodie\Mods\G4Hoodie (GML mirrors it into
# <game>\Geronimo\Mods). The player's SaveGames, every GML config and the plugins folder are snapshotted first and
# put back after the game is closed (hash-verified). Other plugins' Mods folders (Myrne is 3.5 GB) are left out of
# the snapshot: a test never changes them. Captures and the log go to -Out.
# Run it plainly (never pipe it into Select-Object -First: that stops the script before the restore).
param([int]$Timeout = 240, [string]$Out = "$PSScriptRoot\..\build\shots")
$ErrorActionPreference = "Stop"
$g = "C:\Program Files (x86)\Steam\steamapps\common\GERONIMO\Geronimo\Binaries\Win64"
$saves = "$env:LOCALAPPDATA\Geronimo\Saved\SaveGames"
$build = Resolve-Path "$PSScriptRoot\..\build"
$mods = Resolve-Path "$PSScriptRoot\..\Mods"
$snap = Join-Path $env:TEMP ("g4hoodie_snap_" + (Get-Date -Format yyyyMMdd_HHmmss))
if (Get-Process -Name "Geronimo*" -ErrorAction SilentlyContinue) { "Geronimo is running - not launching"; exit 1 }
New-Item -ItemType Directory -Force $Out | Out-Null
$Out = (Resolve-Path $Out).Path
Get-ChildItem $Out -Filter *.png -ErrorAction SilentlyContinue | Remove-Item -Force

$hash = { param($p) Get-ChildItem $p -File -Recurse | Where-Object { $_.FullName -notmatch '\\plugins\\[^\\]+\\Mods\\' } | Sort-Object FullName | ForEach-Object { $_.FullName.Substring($p.Length) + ':' + (Get-FileHash $_.FullName -Algorithm MD5).Hash } }
robocopy $saves "$snap\SaveGames" /MIR /NJH /NJS /NFL /NDL /NP | Out-Null
robocopy "$g\GML\config" "$snap\config" /MIR /NJH /NJS /NFL /NDL /NP | Out-Null
robocopy "$g\GML\plugins" "$snap\plugins" /MIR /XD Mods /R:2 /W:1 /NJH /NJS /NFL /NDL /NP | Out-Null
$before = (& $hash $saves) + (& $hash "$g\GML\config") + (& $hash "$g\GML\plugins")
$wasInstalled = Test-Path "$g\GML\plugins\G4Hoodie"
$appid = -not (Test-Path "$g\steam_appid.txt")
$doorstop = "$g\doorstop_config.ini"
$doorstopBefore = [IO.File]::ReadAllBytes($doorstop)
"snapshot: $snap"

$log = "$g\GML\LogOutput.log"
$t0 = Get-Date
try {
    foreach ($p in "G4Hoodie", "G4HoodieDev") { New-Item -ItemType Directory -Force "$g\GML\plugins\$p" | Out-Null }
    robocopy $mods "$g\GML\plugins\G4Hoodie\Mods" /MIR /NJH /NJS /NFL /NDL /NP | Out-Null
    # the fabric override (outfit arrays with the hoodie slice + DA_MaterialData_Characters); GML mounts it from Paks
    robocopy (Resolve-Path "$PSScriptRoot\..\Paks").Path "$g\GML\plugins\G4Hoodie\Paks" /MIR /NJH /NJS /NFL /NDL /NP | Out-Null
    Copy-Item "$build\tests\G4HoodieDev\G4HoodieDev.dll" "$g\GML\plugins\G4HoodieDev\"
    Set-Content "$g\GML\config\com.remarrow.g4hoodiedev.cfg" "[Test]`r`nShotDir = $Out`r`n"
    if ($appid) { Set-Content "$g\steam_appid.txt" "2019620" -NoNewline }
    $ds = [Text.Encoding]::UTF8.GetString($doorstopBefore)
    if ($ds -match '(?m)^enabled\s*=\s*false') { [IO.File]::WriteAllText($doorstop, ($ds -replace '(?m)^enabled\s*=\s*false', 'enabled = true')); "GML was switched off: on for this run" }
    Start-Process -FilePath "$g\Geronimo-Win64-Shipping.exe" -ArgumentList "-nohmd -windowed -ResX=1280 -ResY=720" | Out-Null
    $deadline = $t0.AddSeconds($Timeout)
    while ((Get-Date) -lt $deadline) {
        Start-Sleep 3
        if ((Test-Path $log) -and (Get-Item $log).LastWriteTime -gt $t0 -and (Select-String -Path $log -Pattern "DEV TEST COMPLETE" -Quiet)) { "harness finished after $([int]((Get-Date) - $t0).TotalSeconds) s"; break }
        if (-not (Get-Process -Name "Geronimo-Win64-Shipping" -ErrorAction SilentlyContinue) -and ((Get-Date) - $t0).TotalSeconds -gt 30) { "THE GAME EXITED"; break }
    }
    if ((Get-Date) -ge $deadline) { "TIMEOUT after $Timeout s" }
} finally {
    Get-Process -Name "Geronimo*" -ErrorAction SilentlyContinue | Stop-Process -Force
    for ($i = 0; $i -lt 30 -and (Get-Process -Name "Geronimo*" -ErrorAction SilentlyContinue); $i++) { Start-Sleep 1 }
    Start-Sleep 4
    if (Test-Path $log) { Copy-Item $log "$Out\LogOutput.log" -Force }
    if ($appid) { Remove-Item "$g\steam_appid.txt" -ErrorAction SilentlyContinue }
    [IO.File]::WriteAllBytes($doorstop, $doorstopBefore)
    robocopy "$snap\SaveGames" $saves /MIR /NJH /NJS /NFL /NDL /NP | Out-Null
    robocopy "$snap\config" "$g\GML\config" /MIR /NJH /NJS /NFL /NDL /NP | Out-Null
    # plugins: restore everything but other plugins' Mods (never touched); drop the test's own folders
    robocopy "$snap\plugins" "$g\GML\plugins" /MIR /XD Mods /R:2 /W:1 /NJH /NJS /NFL /NDL /NP | Out-Null
    if (-not $wasInstalled) { Remove-Item -Recurse -Force "$g\GML\plugins\G4Hoodie" -ErrorAction SilentlyContinue }
    Remove-Item -Recurse -Force "$g\GML\plugins\G4HoodieDev" -ErrorAction SilentlyContinue
    $after = (& $hash $saves) + (& $hash "$g\GML\config") + (& $hash "$g\GML\plugins")
    if (Compare-Object $before $after) { "RESTORE MISMATCH - snapshot kept at $snap" } else { "saves, configs and plugins restored (hash verified)" }
    "game Mods\G4Hoodie left by GML's mirror: $(Test-Path "$g\..\..\Mods\G4Hoodie") (GML removes it on the next launch)"
}
