# Opens the Claude desktop app of the target user. Copied to %ProgramData%\ClaudeSandbox by the installer and
# started hidden in Windows PowerShell as the target user by Start-ClaudeTerminal.ps1 -Desktop.
# Runs in Windows PowerShell 5.1, where the Appx cmdlets are native.
[CmdletBinding(PositionalBinding = $false)]
param([Parameter(ValueFromRemainingArguments)][string[]]$UnknownArguments)

$culture = [Globalization.CultureInfo]::GetCultureInfo('en-US')
[Threading.Thread]::CurrentThread.CurrentUICulture = $culture
[Threading.Thread]::CurrentThread.CurrentCulture = $culture
$ErrorActionPreference = 'Stop'

$familyName = 'Claude_pzs8sxrjxfjjc'

function Show-DesktopError {
    # Runs hidden, a dialog is the only way to make a failure visible.
    param([string]$Message)
    Add-Type -AssemblyName System.Windows.Forms
    $null = [System.Windows.Forms.MessageBox]::Show($Message, 'Claude Desktop', 'OK', 'Error')
}

if ($UnknownArguments) { exit 1 }

$package = $null
try {
    $package = Get-AppxPackage -Name 'Claude' | Where-Object { $_.PackageFamilyName -eq $familyName } | Sort-Object -Property Version -Descending | Select-Object -First 1
} catch { }
if (-not $package) {
    Show-DesktopError "The Claude desktop app is not registered for $env:USERNAME. Sign in once with this account, or run the installation again."
    exit 1
}

$appId = $null
try {
    $manifest = Get-AppxPackageManifest -Package $package.PackageFullName
    $appId = @($manifest.Package.Applications.Application)[0].Id
} catch { }
if (-not $appId) {
    Show-DesktopError 'The manifest of the Claude desktop app could not be read. Repair or reinstall the app.'
    exit 1
}

# First the execution alias of the package, the same way Windows Terminal starts for this account. It keeps the
# package identity. explorer.exe shell:AppsFolder would hand the start over to the explorer of the signed-in account.
$alias = Join-Path $env:LOCALAPPDATA 'Microsoft\WindowsApps\claude-desktop.exe'
if (Test-Path -LiteralPath $alias) {
    try {
        Start-Process -FilePath $alias -WorkingDirectory $env:USERPROFILE -ErrorAction Stop
        exit 0
    } catch { }
}

# Otherwise IApplicationActivationManager, as the Start menu does.
Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
namespace ClaudeSandbox {
    [ComImport, Guid("2e941141-7f97-4756-ba1d-9decde894a3d"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
    interface IApplicationActivationManager {
        void ActivateApplication([MarshalAs(UnmanagedType.LPWStr)] string appUserModelId, [MarshalAs(UnmanagedType.LPWStr)] string arguments, int options, out uint processId);
    }
    [ComImport, Guid("45BA127D-10A8-46EA-8AB7-56EA9078943C")]
    class ApplicationActivationManager { }
    public static class DesktopActivator {
        public static uint Activate(string appUserModelId) {
            var manager = (IApplicationActivationManager)new ApplicationActivationManager();
            uint processId;
            manager.ActivateApplication(appUserModelId, null, 0, out processId);
            return processId;
        }
    }
}
'@

try {
    $null = [ClaudeSandbox.DesktopActivator]::Activate("$familyName!$appId")
    exit 0
} catch {
    $code = '0x{0:X8}' -f $_.Exception.GetBaseException().HResult
    Show-DesktopError "The Claude desktop app could not be started ($code). Signing in once with $env:USERNAME usually completes the app registration."
    exit 1
}
