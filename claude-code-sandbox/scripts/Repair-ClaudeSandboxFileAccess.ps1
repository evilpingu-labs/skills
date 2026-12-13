# Runs as the target user, never as administrator. Resets the ACL of the target user's own files and folders
# below -Root that lost the rights of their folder, so your account can open them again.
# This happens when a tool writes to %TEMP% and then moves the result into the Git folder: on the same volume
# a move keeps the ACL of the temp folder, which only lists the target user, SYSTEM and Administrators.
# As the target user, icacls can only change what the target user owns, so a planted hard link to a foreign
# file fails instead of opening that file up. Reparse points are not followed.
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$Root,
    [switch]$WhatIf
)

$ErrorActionPreference = 'Stop'
$identity = [Security.Principal.WindowsIdentity]::GetCurrent()
$config = Get-Content -LiteralPath (Join-Path $env:ProgramData 'ClaudeSandbox\config.json') -Raw | ConvertFrom-Json
if ($identity.User.Value -ne $config.TargetSid) {
    throw 'Run this as the target user in the Claude terminal, not as your own account or from an elevated shell.'
}
$me = $identity.User
$icacls = Join-Path $env:SystemRoot 'System32\icacls.exe'
# CREATOR OWNER and CREATOR GROUP are replaced on inheritance, they never show up on the child.
$creatorSids = @('S-1-3-0', 'S-1-3-1')
$fixed = 0
$skipped = 0

foreach ($item in Get-ChildItem -LiteralPath $Root -Recurse -Force -Attributes !ReparsePoint -ErrorAction SilentlyContinue) {
    try {
        $acl = Get-Acl -LiteralPath $item.FullName
        if ($acl.GetOwner([Security.Principal.SecurityIdentifier]) -ne $me) { continue }
        $isDirectory = $item -is [IO.DirectoryInfo]
        $parentPath = if ($isDirectory) { $item.Parent.FullName } else { $item.DirectoryName }
        $flag = if ($isDirectory) { [Security.AccessControl.InheritanceFlags]::ContainerInherit } else { [Security.AccessControl.InheritanceFlags]::ObjectInherit }
        $expected = @((Get-Acl -LiteralPath $parentPath).GetAccessRules($true, $true, [Security.Principal.SecurityIdentifier]) |
            Where-Object { ($_.InheritanceFlags -band $flag) -and $creatorSids -notcontains $_.IdentityReference.Value } |
            ForEach-Object { $_.IdentityReference.Value } | Select-Object -Unique)
        $present = @($acl.GetAccessRules($true, $true, [Security.Principal.SecurityIdentifier]) | ForEach-Object { $_.IdentityReference.Value })
        $missing = @($expected | Where-Object { $present -notcontains $_ })
        if (-not $acl.AreAccessRulesProtected -and $missing.Count -eq 0) { continue }
        if ($WhatIf) { Write-Output "Would reset: $($item.FullName)"; continue }
        & $icacls $item.FullName /reset /Q | Out-Null
        if ($LASTEXITCODE -eq 0) { $fixed++; Write-Output "Reset: $($item.FullName)" }
        else { $skipped++; Write-Warning "icacls failed ($LASTEXITCODE): $($item.FullName)" }
    } catch {
        $skipped++
        Write-Warning "Skipped: $($item.FullName) ($($_.Exception.Message))"
    }
}
if (-not $WhatIf) { Write-Output "$fixed reset, $skipped skipped." }
