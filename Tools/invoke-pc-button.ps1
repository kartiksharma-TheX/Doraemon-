# Invoke a named Windows UI Automation button from the PC launch check.
# This file is run by Windows PowerShell so UIAutomationClient is available in PowerShell Core runners too.
param([string]$WindowHandle, [string]$Name = 'New game')

Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes

# PowerShell 7 passes the handle to Windows PowerShell 5.1 as decimal text.
# Parse it explicitly instead of asking the 5.1 binder to convert it to IntPtr.
$windowHandle = [IntPtr]::new([long]$WindowHandle)
$deadline = [DateTime]::UtcNow.AddSeconds(30)
$diagnostic = "handle=$WindowHandle; no attempt completed"
$lastError = 'No attempt completed.'
do {
  $window = $null
  $button = $null
  $invoke = $null
  try {
    $window = [System.Windows.Automation.AutomationElement]::FromHandle($windowHandle)
    if ($null -eq $window) {
      $diagnostic = "handle=$WindowHandle; FromHandle returned null"
      $lastError = 'The window element was null.'
    } else {
      $diagnostic = "handle=$WindowHandle; root='$($window.Current.Name)'; rootControlType='$($window.Current.ControlType)'"
      $condition = New-Object System.Windows.Automation.PropertyCondition([System.Windows.Automation.AutomationElement]::NameProperty, $Name)
      $button = $window.FindFirst([System.Windows.Automation.TreeScope]::Descendants, $condition)
      if ($null -ne $button) {
        $invoke = $button.GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern)
        $diagnostic += "; matchedButton='$($button.Current.Name)'; invokePattern=$($null -ne $invoke)"
        if ($null -ne $invoke) {
          $invoke.Invoke()
          Write-Output "Activated $Name by name through Windows UI Automation."
          exit 0
        }
        $lastError = 'The matching element has no InvokePattern.'
      } else {
        $lastError = 'No descendant matched the requested name.'
        $descendants = $window.FindAll([System.Windows.Automation.TreeScope]::Descendants, [System.Windows.Automation.Condition]::TrueCondition)
        $names = @($descendants | ForEach-Object { $_.Current.Name } | Select-Object -First 12)
        $diagnostic += "; descendants=$($descendants.Count); names='$($names -join ', ')'"
      }
    }
  } catch {
    $lastError = $_.Exception.ToString()
    $diagnostic += "; exception=$lastError"
  }
  Start-Sleep -Milliseconds 250
} while ([DateTime]::UtcNow -lt $deadline)

Write-Error "No invokable UI Automation button named '$Name' was found. Diagnostic: $diagnostic; $lastError"
exit 1
