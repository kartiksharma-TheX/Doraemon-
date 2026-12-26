# Starts the PC version, waits for the title screen, then starts a new game. Takes screenshots on the way.
# The build server has no graphics card, so Windows draws in software: very slow, but the same shaders.
# Usage: launch-check.ps1 Nightpost.exe output-folder
param([string]$Exe, [string]$Out)
New-Item -ItemType Directory -Force $Out | Out-Null
$log = Join-Path (Resolve-Path $Out) 'player.log'
Add-Type -AssemblyName System.Drawing, System.Windows.Forms
Add-Type 'using System; using System.Runtime.InteropServices; public static class Win {
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
  [DllImport("user32.dll")] public static extern void mouse_event(uint f, uint x, uint y, uint d, IntPtr e);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ClientToScreen(IntPtr h, ref P p);
  [DllImport("user32.dll")] public static extern void keybd_event(byte key, byte scan, uint f, IntPtr e);
  public struct P { public int X, Y; } }'

function Shot($name) {
  $b = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
  $i = New-Object System.Drawing.Bitmap $b.Width, $b.Height
  [System.Drawing.Graphics]::FromImage($i).CopyFromScreen(0, 0, 0, 0, $i.Size)
  $i.Save((Join-Path (Resolve-Path $Out) "$name.png"))
}
function Finish($code, $text) {
  if (!$game.HasExited) { $game.Kill() }
  if (Test-Path $log) { Get-Content $log | Select-Object -First 60 | Set-Content "$Out/unity.txt"; Add-Content "$Out/unity.txt" '...'; Get-Content $log | Select-Object -Last 90 | Add-Content "$Out/unity.txt"; Get-Content "$Out/unity.txt" }
  Set-Content "$Out/result.txt" $text
  if ($code) { Write-Host "::error title=The PC version did not launch::$text" }
  exit $code
}

$game = Start-Process $Exe -PassThru -ArgumentList '-launch-check', '-screen-fullscreen', '0', '-screen-width', '960', '-screen-height', '540', '-logFile', "`"$log`""
$ready = $false
foreach ($i in 1..180) {
  Start-Sleep 5
  if ((Test-Path $log) -and (Select-String -Quiet 'NIGHTPOST READY' $log)) { $ready = $true; break }
  if ($game.HasExited) { Finish 1 "The game closed before the title screen, exit code $($game.ExitCode)." }
}
if (!$ready) { Shot '1-title'; Finish 1 'No title screen after 15 minutes.' }
Start-Sleep 60
Shot '1-title'
$game.Refresh()
$p = New-Object Win+P
[Win]::SetForegroundWindow($game.MainWindowHandle) | Out-Null
[Win]::ClientToScreen($game.MainWindowHandle, [ref]$p) | Out-Null
function Click($x, $y) {
  [Win]::SetCursorPos($p.X + $x, $p.Y + $y) | Out-Null; Start-Sleep 5
  [Win]::mouse_event(2, 0, 0, 0, [IntPtr]::Zero); Start-Sleep 5; [Win]::mouse_event(4, 0, 0, 0, [IntPtr]::Zero)
}
function Turn($by) { foreach ($i in 1..20) { [Win]::mouse_event(1, [uint32]$by, 0, 0, [IntPtr]::Zero); Start-Sleep -Milliseconds 300 } }
# The title is UI Toolkit: activate its named accessibility button, not a pixel that moves when the title wraps.
& powershell.exe -NoProfile -NonInteractive -File (Join-Path $PSScriptRoot 'invoke-pc-button.ps1') $game.MainWindowHandle 'New game'
if ($LASTEXITCODE -ne 0) { Finish 1 'The New game button could not be activated by name.' }
# The opening plays through by itself. It ends with a line in the log, so nothing below depends on how fast this machine is.
$cut = $null
foreach ($i in 1..300) {
  $cut = Select-String 'NIGHTPOST CUTSCENE cs01 END.*' $log | Select-Object -First 1
  if ($cut) { break }
  if ($game.HasExited) { Finish 1 'The game closed during the opening.' }
  if ($i % 6 -eq 1) { Shot ('1-opening-{0:000}' -f $i) }
  Start-Sleep 5
}
if (!$cut) { Finish 1 'The opening did not finish.' }
$cut = $cut.Matches[0].Value
Start-Sleep 60; Shot '2-new-game'
Click 90 346; Start-Sleep 30; Shot '3-street' # Go on
Turn 25; Start-Sleep 20; Shot '4-turned'
[Win]::keybd_event(0x57, 0x11, 0, [IntPtr]::Zero); Start-Sleep 20; [Win]::keybd_event(0x57, 0x11, 2, [IntPtr]::Zero) # W
Start-Sleep 20; Shot '5-walked'
Turn 40; Start-Sleep 20; Shot '6-turned-again'
if ($game.HasExited) { Finish 1 'The game reached the title screen and then closed.' }
$title = (Select-String 'NIGHTPOST READY.*' $log | Select-Object -First 1).Matches[0].Value

# The tour: a second start, where the game walks through every sky by itself and logs each stop.
$game.Kill(); Start-Sleep 5
Copy-Item $log "$Out/play.log"; Remove-Item $log
$game = Start-Process $Exe -PassThru -ArgumentList '-tour', '-screen-fullscreen', '0', '-screen-width', '960', '-screen-height', '540', '-logFile', "`"$log`""
$seen = 0; $name = ''; $stops = @()
foreach ($i in 1..2400) {
  Start-Sleep 1
  if ($game.HasExited) { Finish 1 "The game closed during the tour, after: $name" }
  if (!(Test-Path $log)) { continue }
  $stops = @(Select-String 'NIGHTPOST TOUR (\S+)(.*)' $log)
  if ($stops.Count -le $seen) { continue }
  $seen = $stops.Count; $name = $stops[-1].Matches[0].Groups[1].Value
  if ($name -eq 'END') { break }
  Start-Sleep 2; Shot ('tour-{0:00}-{1}' -f $seen, $name)
}
if ($name -ne 'END') { Finish 1 "The tour did not finish. Last stop: $name" }
$sound = ($stops | Where-Object { $_.Matches[0].Groups[2].Value } | ForEach-Object { $_.Matches[0].Groups[1].Value + $_.Matches[0].Groups[2].Value }) -join ', '
Finish 0 "Launched. $title. $cut. Tour finished, $($seen - 1) stops. $sound"
