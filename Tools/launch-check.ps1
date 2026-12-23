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

$game = Start-Process $Exe -PassThru -ArgumentList '-screen-fullscreen', '0', '-screen-width', '960', '-screen-height', '540', '-logFile', "`"$log`""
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
[Win]::SetCursorPos($p.X + 100, $p.Y + 268) | Out-Null # New game
Start-Sleep 5
[Win]::mouse_event(2, 0, 0, 0, [IntPtr]::Zero); Start-Sleep 5; [Win]::mouse_event(4, 0, 0, 0, [IntPtr]::Zero)
Start-Sleep 120
Shot '2-new-game'
if ($game.HasExited) { Finish 1 'The game reached the title screen and then closed.' }
Finish 0 ("Launched. " + (Select-String 'NIGHTPOST READY.*' $log | Select-Object -First 1).Matches[0].Value)
