# claude-code-sandbox

Runs Claude Code under a restricted Windows account (default name `claude-code`):

- No administrator rights, no other groups than Users.
- Access only to Windows folders, its own profile, a `claude` folder (full control), your Git folder (read and write) and detected toolchains (read). Other volumes and non-Windows folders on the system drive are locked, including the profiles of other accounts. Removable storage is blocked by policy.
- A desktop link opens a terminal as that account in the `claude` folder, without a password prompt.
- Optional: the Claude desktop app for that account, with a second desktop link, **Claude Desktop**, that opens it as that account. The script asks, default No.
- A firewall rule blocks Claude for **your own** account, so Claude only reaches the network from the restricted account. This includes the Claude desktop app.

Works on any Windows 10 or 11, with or without Claude, Git or PowerShell 7 installed. No drive letters or paths are assumed. Instructions for Claude: [SKILL.md](SKILL.md).

> **Status:** The scripts were checked for syntax, the non-admin paths and the logic that works without administrator rights. They were **never run with administrator rights**. Do the trial run below first.

## Before you start

1. End every process of the target user, including a Claude session that runs as this user. The script lists them and ends them only after you confirm.
2. Do the [trial run](#trial-run-on-a-vhdx).
3. If the repository is inside the folder that the target user can write to, the script offers to copy itself to `%ProgramData%\ClaudeSandbox\install\` and continue from there.

## Install

Open a normal terminal and run this. It uses absolute paths on purpose: a bare `pwsh` starts the first file found through PATH, and PATH may contain folders that others can write to. `-NoProfile` keeps your profile from running elevated.

With PowerShell 7 installed:

```powershell
Start-Process "$env:ProgramFiles\PowerShell\7\pwsh.exe" -Verb RunAs -ArgumentList '-NoProfile','-ExecutionPolicy','Bypass','-File','"<Repo>\claude-code-sandbox\scripts\Install-ClaudeSandbox.ps1"'
```

Without PowerShell 7, the script installs it with winget and restarts itself:

```powershell
Start-Process "$env:SystemRoot\System32\WindowsPowerShell\v1.0\powershell.exe" -Verb RunAs -ArgumentList '-NoProfile','-ExecutionPolicy','Bypass','-File','"<Repo>\claude-code-sandbox\scripts\Install-ClaudeSandbox.ps1"'
```

The script asks for the volume of the `claude` folder and for your Git folder. All questions come before the long phases. Checking every object on a large volume can take hours, progress stays visible, and an interrupted run can simply be repeated. The window waits for Enter at the end and shows the exit code and log path.

Below each step the script says what really happened, and at the end it lists everything that changed in this run:

```text
== Setting up user 'claude-code'
   unchanged  User 'claude-code' already exists, it was not created.
   unchanged  The stored password is still valid.
== Creating the desktop link
   changed    Desktop link created: C:\Users\you\Desktop\Claude Terminal.lnk
```

`changed` means the script changed something, `unchanged` that it was already in place, `skipped` that it was left out, such as the check of every object with `-SkipAclScan`.

For repeat runs and uninstalling, use the copy in `%ProgramData%\ClaudeSandbox\install\`.

| Parameter | Meaning |
|---|---|
| `-UserName` | Name of the target user, default `claude-code` |
| `-ClaudeDrive` | Volume of the `claude` folder, for example `D:` |
| `-GitPath` | Git folder. It may not exist yet |
| `-Volumes` | Only these volumes, separated by `;`. Saved, and the tasks respect it |
| `-AllowPath` | Extra read access, separated by `;` |
| `-RemoveAllowPath` | Takes back an `-AllowPath`, separated by `;` |
| `-SkipAclScan` | Skips checking every object on a repeat run and keeps the last result, see below |
| `-DesktopApp` | Installs the Claude desktop app for the target user without asking |
| `-SkipDesktopApp` | Leaves the Claude desktop app out without asking and removes the **Claude Desktop** link. An app already installed for the target user stays |
| `-AclTestOnly` | Trial run, see below |
| `-WhatIf` | Lists the steps only. This does not test any permission |

**Repeat run without the long check.** `-SkipAclScan` still sets grants, locks and everything else, it only skips checking every object. A volume keeps the status of its last check, and the exit code stays `0` if that was clean. Use it when only something like a new version or a changed setting has to be applied.

- A volume without an earlier check becomes `Unverified`, exit code `1`.
- A folder that just lost its release is always checked, because it may still hold files of the target user.
- An allow set later deep inside a locked tree stays undetected until a run without this switch. The first run and repeat runs after larger changes should not use it.

Lists use `;` because `pwsh -File` passes `a,b` as one string.

**Exit codes:** `0` all selected volumes are `Protected` or `ProtectedWithExceptions`. `1` `Incomplete`, `Unverified` or a failed self-test. `2` otherwise fine, but a volume is `Locked` or `NoAcls`, or the firewall block is not set.

After the run, double-click **Claude Terminal**, run `claude` and sign in. Sign in to GitHub on the first push.

The link opens Windows Terminal if it is available for the target user. Packages are registered per account, usually at the first interactive sign-in, so the installation registers an installed Windows Terminal for the target user and adds `wt` to its PATH. If Windows Terminal is not installed or cannot be registered, a plain console window opens instead. The script does not install Windows Terminal itself. Signing in once with the target account usually fixes a failed registration.

## Claude desktop app

The desktop app is optional. The first run asks whether to install it, default No, and later runs keep that answer. `-DesktopApp` or `-SkipDesktopApp` change it without asking. Without the app, you only get **Claude Terminal**.

If chosen, the installation makes the Claude desktop app available for the target user and puts **Claude Desktop** on your desktop. A double-click opens the app as the target user, without a password prompt, with its own sign-in and data in that account's profile. Sign in there once.

A standard user cannot install the app itself: the MSIX registers a Windows service for Cowork. So the script works as administrator:

1. If the app is already registered for the target user, nothing changes.
2. If the package is already on the machine, for example for your own account, the target user registers it. No download.
3. Otherwise the script downloads the official MSIX from `claude.ai` into a folder only administrators can read, checks its signature for `Anthropic, PBC`, provisions it machine-wide with `Add-AppxProvisionedPackage`, and deletes the file. The target user then registers it.
4. As soon as the target user has the app, the provisioning is removed again, so other accounts, yours included, do not get it at their next sign-in.

If the target user cannot register the app itself, the script warns and keeps the provisioning. Sign in once with that account through switch user, which registers it, sign out, and run the script again with `-SkipAclScan`.

The link starts the app through its execution alias `claude-desktop.exe`, the same way Windows Terminal starts for the target user, and otherwise through the Windows activation API. The app updates itself.

The firewall blocks the desktop app and its helper programs for **your own** account, also a copy you installed yourself. The program files are shared by all accounts, the rules only apply to yours. After an update, the new version stays unblocked for your account until the next check, up to 15 minutes. Cowork needs the Windows feature Virtual Machine Platform, which the script does not enable.

**Profile keeper.** Both links first start a hidden, idle Windows PowerShell as the target user, once per Windows session. Secondary Logon unloads the target user's profile when the last process it started ends. With packaged apps, a system service keeps parts of that registry open, the unload fails halfway, and every later start fails with Windows error 5 or gets a temporary profile until you sign out. The idle process keeps the profile loaded and ends when you sign out. The installation leaves it running: it holds no files, and ending it would unload the profile halfway, so the later steps of the run as the target user would fail.

Show the stored password in your own terminal, not in Claude:

```powershell
& "$env:LOCALAPPDATA\ClaudeSandbox\Start-ClaudeTerminal.ps1" -ShowPassword
```

## Updates

Install, Grant and Uninstall compare a hash over all scripts with the public repository and with what is installed. There is no version number to maintain, every change counts. Line endings and a BOM are ignored, so a Windows clone matches the repository. The files from `https://github.com/EvilPingu/skills` are only hashed. Nothing from them is run, because that would be fetched code with administrator rights. Without network that part of the check is skipped silently.

| Situation | What happens |
|---|---|
| The scripts differ from the repository | A warning with the steps below, the script continues. They may be older or have local changes |
| The scripts match the repository, the installation differs | A note. An installation run brings everything up to date |
| The scripts differ from both, or the repository cannot be reached and the installation differs | A warning and a question, default No. A hash cannot tell which is newer, and older scripts do not know newer settings, such as later releases, and could lose them |

To update, in a normal terminal:

```powershell
git -C "<Repo>" pull
```

Without a clone: `git clone https://github.com/EvilPingu/skills.git`. Then start `Install-ClaudeSandbox.ps1` from the clone as shown under [Install](#install), not from `%ProgramData%\ClaudeSandbox\install\`, which holds the old scripts. Your settings and releases are kept, and the script offers to copy the new ones to the install folder. Add `-SkipAclScan` if only the scripts changed. Installations from before this check show their hash as `unknown` until the next run.

## Release more folders later

`Grant-ClaudeSandboxPath.ps1` adds or removes single folders without a full installation run. It applies at once, also in an open Claude terminal, and tests the result as the target user. Run it elevated from the account that did the installation. From the repository it offers to update `%ProgramData%\ClaudeSandbox\install\` first, which also brings the scheduled tasks up to date.

```powershell
Start-Process "$env:ProgramFiles\PowerShell\7\pwsh.exe" -Verb RunAs -ArgumentList '-NoProfile','-ExecutionPolicy','Bypass','-File','"<Repo>\claude-code-sandbox\scripts\Grant-ClaudeSandboxPath.ps1"'
```

Without parameters it shows the current releases and asks for the folder and the access.

**Examples.** Open an elevated terminal without your profile, as shown in the [trial run](#trial-run-on-a-vhdx), and set the script path once. The folder names are examples:

```powershell
$grant = "$env:ProgramData\ClaudeSandbox\install\Grant-ClaudeSandboxPath.ps1"
```

The copy in `install\` only has the script after a first start from the repository, or after an installation run with this version. The window waits for Enter after each call.

Show what is released:

```powershell
& $grant -List
```

Let Claude read a tools folder:

```powershell
& $grant -Path 'D:\Tools' -Access Read
```

Let Claude work in two project folders. Several folders are separated by `;`:

```powershell
& $grant -Path 'D:\Projects\app;D:\Projects\web' -Access Write
```

Change a read release to read and write, or back. Name the same folder again:

```powershell
& $grant -Path 'D:\Tools' -Access Write
& $grant -Path 'D:\Tools' -Access Read
```

Let Claude read everything below a parent of your Git folder, for example `E:\work` with the Git folder `E:\work\git`. The Git folder stays writable:

```powershell
& $grant -Path 'E:\work' -Access Read
```

Replace two releases with their common parent. The script lists both and asks before they become part of it:

```powershell
& $grant -Path 'D:\Projects' -Access Write
```

Lock a folder again. A release inside it stays reachable:

```powershell
& $grant -Path 'D:\Tools' -Remove
```

Lock one subfolder of a release, for example `D:\Projects\private`. Remove the outer release first, then release the folders next to it:

```powershell
& $grant -Path 'D:\Projects' -Remove
& $grant -Path 'D:\Projects\app;D:\Projects\web' -Access Write
```

Preview a change without applying it:

```powershell
& $grant -Path 'D:\Tools' -Access Write -WhatIf
```

The same checks as in the installation apply: no volume roots, no Windows folders, no profiles of other accounts, and `Write` not below `AppData` in your own profile. A folder inside your own profile needs a confirmation. `-Access Write` makes a folder a writable tree like the Git folder: administrator and SYSTEM do not change anything below its top folder afterwards. `-Remove` takes back such a release and locks the folder again, including a check of every object in it. It only works for folders released this way, or with `-AllowPath`. The Git and `claude` folders change with a new installation run.

**Folders that contain or sit inside other releases:**

| Case | Result |
|---|---|
| `Read` on a parent of the Git folder or another release | Allowed. The whole tree becomes readable, the folders inside keep their rights |
| `Write` on a parent of a read or write release | Allowed after a confirmation. The folders inside become part of it and lose their own entry |
| `Write` on a parent of the Git or `claude` folder | Refused. The target user could swap those folders. Use `Read`, or release the folders next to them |
| `-Remove` on a parent | The parent is locked again, a release inside stays reachable and the parent can be traversed and listed, but not changed |
| `-Remove` on a folder inside a release that stays | Refused, it would stay reachable through the outer release. Single subfolders of a release cannot be locked |

To lock a subfolder of a release: remove the outer release, then release the folders you want next to the locked one.

## Trial run on a VHDX

This changes only a small virtual disk and a test user. No scheduled task stays behind, and your real volumes, Git folder, firewall and desktop link are not touched.

All steps need an elevated terminal of your own signed-in administrator account. Open it without your profile:

```powershell
Start-Process "$env:ProgramFiles\PowerShell\7\pwsh.exe" -Verb RunAs -ArgumentList '-NoProfile','-ExecutionPolicy','Bypass'
```

1. Create the disk. Paste this as a whole into PowerShell, it feeds the commands to `diskpart`. Use a free drive letter instead of `V` here and in the steps below:

   ```powershell
   if (Test-Path V:\) { throw 'V: is already in use. Pick another letter.' }
   $vhdx = Join-Path $env:TEMP 'sandbox-test.vhdx'
   $commands = Join-Path $env:TEMP 'sandbox-test-diskpart.txt'
   @("create vdisk file=`"$vhdx`" maximum=512 type=expandable", "select vdisk file=`"$vhdx`"", 'attach vdisk', 'create partition primary', 'format fs=ntfs quick', 'assign letter=V') | Set-Content -LiteralPath $commands -Encoding ascii
   & "$env:SystemRoot\System32\diskpart.exe" /s $commands
   Test-Path V:\
   ```

   The last line must print `True`.

2. Prepare test data. The junction target has to be on another volume than the VHDX:

   ```powershell
   New-Item -ItemType Directory V:\work\repos\git, V:\work\tools\bin, V:\work\outer\inner, V:\work\sibling, V:\noinherit, V:\adminblocked, C:\sandbox-junction-target | Out-Null
   icacls V:\work /grant '*S-1-5-32-545:(OI)(CI)(M)'
   icacls V:\noinherit /inheritance:r /grant '*S-1-5-11:(OI)(CI)(M)' '*S-1-5-32-544:(OI)(CI)(F)'
   Set-Content C:\sandbox-junction-target\file.txt 'x'
   New-Item -ItemType Junction -Path V:\work\repos\git\link -Target C:\sandbox-junction-target | Out-Null
   # Admins may not read this folder: shows whether SeBackupPrivilege works with the commands used.
   icacls V:\adminblocked /inheritance:r /grant '*S-1-5-18:(OI)(CI)(F)'
   ```

3. Run the trial. It also runs Check, Root and Scan once as SYSTEM:

   ```powershell
   & "$env:ProgramFiles\PowerShell\7\pwsh.exe" -NoProfile -ExecutionPolicy Bypass -File "<Repo>\claude-code-sandbox\scripts\Install-ClaudeSandbox.ps1" -AclTestOnly -Volumes V: -UserName claude-sandbox-test -GitPath V:\work\repos\git -AllowPath "V:\work\tools\bin;V:\work\outer;V:\work\outer\inner"
   ```

   Expected: `git` writable, `bin`, `outer` and `inner` readable, `sibling` and `noinherit` locked, the ACL of the junction target unchanged, exit code `0`.

4. Remove it, run from `%ProgramData%\ClaudeSandbox\install\` if the script moved itself there:

   ```powershell
   & "$env:ProgramFiles\PowerShell\7\pwsh.exe" -NoProfile -ExecutionPolicy Bypass -File "<Script folder>\Uninstall-ClaudeSandbox.ps1" -AclTestOnly -Volumes V: -UserName claude-sandbox-test
   ```

5. Delete the test data:

   ```powershell
   $vhdx = Join-Path $env:TEMP 'sandbox-test.vhdx'
   $commands = Join-Path $env:TEMP 'sandbox-test-diskpart.txt'
   @("select vdisk file=`"$vhdx`"", 'detach vdisk') | Set-Content -LiteralPath $commands -Encoding ascii
   & "$env:SystemRoot\System32\diskpart.exe" /s $commands
   Remove-Item -LiteralPath $vhdx, $commands, C:\sandbox-junction-target -Recurse -Force
   ```

## Security model

**Locks.** A deny on the volume root is not enough: an explicit allow on a subfolder beats an inherited deny, and folders without inheritance are never reached. So each volume goes through two phases: set the deny on the root, then check every object. An object gets its own deny if it does not inherit, has an explicit allow for a SID of the user's token, or lacks the inherited deny. Objects owned by the target user move to Administrators, because an owner can always change the ACL.

**Three classes:**

| Class | Scope | Rule |
|---|---|---|
| Untouched | Windows folders on the system drive and their content | No entries. The drive root only gets a deny on creating items |
| Profile root on the system drive | The folder itself is unchanged | Own profile free, other profiles locked |
| Releases | Claude, Git, toolchains and `-AllowPath` elsewhere, Windows folders on other volumes | Allow plus parent rules, which end at the first ancestor that is untouched, the own profile or itself a release |

**Parent paths and volume roots** can be traversed, listed and read (including their ACL), but nothing can be created, renamed or deleted in them. Node runs `lstat` on every path component, and esbuild (Angular, Vite) opens every ancestor directory with `GENERIC_READ`, which includes reading the ACL and extended attributes, and aborts with `Cannot read directory "../../..": Access is denied` if one is not listable. So the target user sees the names of the items directly inside these folders, but not their content. Installations from before this rule are brought up to date by the Check and Root tasks.

**Writable trees.** Inside the Git and `claude` folders, administrator and SYSTEM only ever change the top folder and only read below it. The target user could otherwise place a junction to the sandbox's own scripts and have them opened up for it. The scripts never use `icacls /T`. Subfolders without inheritance there are only reported. For the same reason the grant for your account on the target user's temp folder and the repair of moved files (see "Files your account cannot open") run as the target user.

**Password.** Random, 32 letters and digits, stored with DPAPI for your account in `%LOCALAPPDATA%\ClaudeSandbox\credential.xml`.

**Firewall.** Before any rule is added, a copy of `curl.exe` is tested under both accounts. Rules are only created if it is blocked for you and passes for the target user. Without that proof the status says so, and no rules exist. Rules cover Claude from the native installer, Chocolatey, npm, WinGet, the VS Code extension and PATH.

**Scheduled tasks, all as SYSTEM.** They start nothing through PATH.

| Task | When | Does |
|---|---|---|
| `ClaudeSandbox-Check` | At logon, every 15 minutes | Firewall rules for new Claude versions, detects unlocked volumes and new folders |
| `ClaudeSandbox-Root` | Started by Check | Phase 1 on those |
| `ClaudeSandbox-Scan` | Daily and when needed | Phase 2, at most daily for an `Incomplete` volume, three attempts |

## Volume status

| Status | Meaning |
|---|---|
| `Protected` | Every object was checked |
| `ProtectedWithExceptions` | Some objects stayed unreadable even with backup rights. The list is in an admin-only log |
| `Incomplete` | Interrupted, or permissions could not be written |
| `Unverified` | The check of every object has not run |
| `Locked` | Locked or offline, permissions could not be set |
| `NoAcls` | FAT or exFAT, cannot be protected |

The terminal shows warnings for everything except the first two.

## Git

The target user trusts your Git folder through `safe.directory`. Your own account does not: Git refuses repositories owned by the target user, and that is what stops hooks placed there. The script asks per repository, default No. Repositories created later need it by hand, only if you trust them:

```powershell
git config --global --add safe.directory E:/path/to/repo
```

Use the exact spelling of the path, with forward slashes.

## Files your account cannot open

Files the target user creates directly in the Git folder inherit its rights, your account included. Many tools work differently: they write to `%TEMP%` first and then move the file into place, for example `mv` from `/tmp` in Git Bash. On the same volume a move keeps the ACL of the temp folder, and that only lists the target user, SYSTEM and Administrators. Your account can then neither read nor change the file. A Git folder on another volume than the target user's profile is not affected, because a move across volumes is a copy.

The installation grants your account `Modify` on the target user's temp folder, as the target user. Files moved from there keep that entry. Files moved from other places in its profile are not covered.

Files that are already affected: run this in the Claude terminal, as the target user, not from an elevated shell. `-WhatIf` only lists them:

```powershell
& "$env:ProgramData\ClaudeSandbox\Repair-ClaudeSandboxFileAccess.ps1" -Root E:\path\to\git -WhatIf
& "$env:ProgramData\ClaudeSandbox\Repair-ClaudeSandboxFileAccess.ps1" -Root E:\path\to\git
```

It resets the ACL of every file and folder owned by the target user that is protected or lacks an entry its folder passes on, and it does not follow reparse points. It deliberately runs without admin rights: the target user can only reset what it owns, so a hard link it planted to a foreign file fails instead of opening that file up.

## Uninstall

Run from `%ProgramData%\ClaudeSandbox\install\`:

```powershell
Start-Process "$env:ProgramFiles\PowerShell\7\pwsh.exe" -Verb RunAs -ArgumentList '-NoProfile','-ExecutionPolicy','Bypass','-File',"`"$env:ProgramData\ClaudeSandbox\install\Uninstall-ClaudeSandbox.ps1`""
```

Tasks stop first, then entries of the target user, firewall rules, policy, both links, a provisioning of the desktop app left by the script, and the sandbox folders are removed. Deleting the user is a separate question, default No; if it stays, its password file and its desktop app stay too. If it is deleted, its desktop app is removed first.

Not reverted: ownership moved to Administrators (the script saves the list as `ClaudeSandbox-ownership-*.log` in your profile). Subfolders without inheritance in the Git and `claude` folders keep their entries.

## Residual risks

- **Shared desktop.** The target user runs on your desktop. Windows separates windows by integrity level, not by user. It could probably send input to your windows, read the clipboard and take screenshots. This setup cannot solve that.
- **Shared repositories.** What the target user places in a repository, such as hooks or scripts, can run under your account when you work there.
- **The password.** Any process under your account can decrypt it. That is the price of starting without a prompt.
- **Network.** The target user keeps full network access, including LAN, localhost services and UNC paths. Shares it can reach are not covered by any of this.
- **Firewall gaps.** Not blocked for your account: programs Claude starts, such as `git` or `curl`, and the Cowork service `CoworkVMService`, which runs as SYSTEM for all accounts. New Claude versions, of the CLI and of the desktop app, stay unblocked until the next check, up to 15 minutes.
- **Desktop app.** Its package installs the Cowork service `CoworkVMService`, which runs as SYSTEM. It is not tested whether folders shared into the Cowork VM are opened with the rights of the target user, so the deny rules of this sandbox may not apply there. The app runs on your desktop like the terminal, with the same limits of a shared desktop.
- **Unlocked volumes** stay open for up to 15 minutes plus the duration of Phase 1. A volume can also wait for the ones before it.
- **Deep changes.** An allow set later deep inside a protected tree is only found by a new installation run.
- **Script origin.** Installing from the repository takes over earlier manipulation of the scripts. The copy to `install\` only protects from then on.
- **Running processes** of the target user keep old groups and open handles until they end.
- **Profile keeper.** The installation does not end a process whose program and command line match the keeper exactly. A process of the target user that rewrites its own command line in memory can pass as the keeper and survive the run with old groups.
- **Shadow copies** keep old permissions and may be readable for normal users. The script lists them and deletes them only if you agree.
- **`System Volume Information` and `$RECYCLE.BIN`** keep only the deny from the root, their content is not checked one by one.
- **Removable storage** is blocked by a per-user policy, which Windows Home may not evaluate.

Sign-in to Claude and GitHub is done by you on the first start, inside the target account.
