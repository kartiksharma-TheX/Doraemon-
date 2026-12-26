# Invoke a named Windows UI Automation button from the PC launch check.
# This file is run by Windows PowerShell so UIAutomationClient is available in PowerShell Core runners too.
param([string]$WindowHandle, [string]$Name = 'New game')

Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes

# PowerShell 7 passes the handle to Windows PowerShell 5.1 as decimal text.
# Parse it explicitly instead of asking the 5.1 binder to convert it to IntPtr.
$windowHandle = [IntPtr]::new([long]$WindowHandle)
$deadline = [DateTime]::UtcNow.AddSeconds(30)
do {
  try {
    $window = [System.Windows.Automation.AutomationElement]::FromHandle($windowHandle)
    $condition = New-Object System.Windows.Automation.PropertyCondition([System.Windows.Automation.AutomationElement]::NameProperty, $Name)
    $button = $window.FindFirst([System.Windows.Automation.TreeScope]::Descendants, $condition)
    if ($null -ne $button) {
      $invoke = $button.GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern)
      if ($null -ne $invoke) {
        $invoke.Invoke()
        Write-Output "Activated $Name by name through Windows UI Automation."
        exit 0
      }
    }
  } catch {
    # The title may still be laying out its accessibility hierarchy; retry briefly.
  }
  Start-Sleep -Milliseconds 250
} while ([DateTime]::UtcNow -lt $deadline)

Write-Error "No invokable UI Automation button named '$Name' was found."
exit 1
