# Moving to the new laptop

Made 2026-12-23 from a check of the old PC. Go from top to bottom and tick as you go.

**Where it stands (2026-12-26, about 20:40, written on the new laptop, an MSI Katana with user folder `Aleksander`):** steps 1 to 3 are done.
- Checked: all repos match the commits noted before the copy, and GitHub (`xampp-pulse`'s `main` is a few commits ahead of GitHub's `main`; they are on `staging` there);
  4,434 tables counted, 4,421 the same, the rest only visit counters and login attempts; every local site opens; Apache and MariaDB
  start with Windows; Nebulingo's 37 working copies are repaired. One dead entry is left in its list (`wt_release`, a temporary folder).
- Done in step 4: Tilspire's signing password opens the key (the owner ran it); the `chrome-devtools-mcp` plugin; Pulse's recorder; `launch.json` in Nebulingo (41 dead previews out, 2 kept) and Tilspire (1 out, 1 kept), the old
  ones are in `~/before-move-2026-12-26`.
- All four SSH names sign in (2026-12-26). Use Windows' own `C:\Windows\System32\OpenSSH\ssh.exe`, tested with 1Password's agent.
- Left in step 4: the packing of old chats. Nebulingo needs no `.tmp` links: its test runners make them.
- All seven project chats checked for files that only the old PC has (2026-12-26): none known, but astole's `contrast.py` and `contrast1.py`
  (can be rewritten). Folder sizes on both PCs agree; OneDrive is the same size here; iCloud is synced on the old PC (owner).
- **The owner is wiping the old PC (2026-12-26);** it is off Tailscale and signed out of 1Password and Claude. TSWDB's site files now come from the
  live server only: clean nothing up there before that copy is made and checked. Since then (2026-12-27) Tilspire's whole suite has run and its three test servers answered.
- TEMP reaches programs as `C:\Users\ALEKSA~1\...`: tests that compare paths, or pass it to `php -d` unquoted, fail until it is expanded.
- This laptop's own earlier settings are in `~/before-move-2026-12-26`, with four FileZilla sites the old PC did not have.
- The setup's own tests: two fail only because of the user name (`test_guard_credentials` has `aleks` in it; `test_owner_tasks` meets `ALEKSA~1`).

**The idea:** copy `C:\xampp` whole over the home network (owner, 2026-12-26), to the same place on the new laptop. It holds every project, its database and the web
server's settings, and what GitHub never has: `.env` files, media and unfinished work. The Claude setup comes from GitHub
instead (owner, 2026-12-24); only its few private files are copied. **The old chats stay on the old PC**, and new chats
carry on from each project's working documents.

**You need:**

- Both laptops on, plugged in and on the same home network. Wi-Fi works; a network cable to the router, on one or both, is
  much faster.
- A new laptop with Windows 11 and at least 100 GB free (the copy is about 25 GB). **The user folder should be called `aleks`**, as here: Framvis needs
  it, and it saves the repairs in step 4. To see the name, type `$HOME` in PowerShell before you install anything. With a
  Microsoft account Windows picks the name itself. If it is another one, tell the chat in step 4.

## 1. The copy

### On the new laptop: get ready to receive

- [x] In Settings > System > Power, set sleep to **Never** when plugged in, until the copy is done.
- [x] Open PowerShell **as administrator**. Make a temporary user for the copy. It asks for a password twice: make up one of 10 to 14
  characters. Nothing shows while you type. Run this line alone:

```powershell
net user mover * /add
```

- [x] In the same window, paste this. It opens two folders to that user only, encrypted and only from your home network, and shows
  this laptop's address:

```powershell
New-Item -ItemType Directory -Force C:\xampp, C:\move | Out-Null
foreach ($f in 'xampp', 'move') { icacls "C:\$f" /grant 'mover:(OI)(CI)M'; New-SmbShare -Name $f -Path "C:\$f" -FullAccess mover -EncryptData $true }
New-NetFirewallRule -DisplayName 'Laptop move' -Direction Inbound -Protocol TCP -LocalPort 445 -RemoteAddress LocalSubnet -Action Allow | Out-Null
Get-NetIPConfiguration | Where-Object { $_.IPv4DefaultGateway } | ForEach-Object { "Address: $($_.IPv4Address.IPAddress)" }
```

- [x] Write the address down. It looks like `192.168.1.23`.

### On the old PC: copy

- [x] The project chats have saved and pushed their work and written up what only they knew (2026-12-26).
- [x] The databases are backed up, and the state of every project is noted, both in `C:\xampp\move`. They come along in the copy.
- [x] The three old TSWDB site folders stay behind (owner, 2026-12-26): `tswdb`, `tswdb_legacy` and `tswdb_migrate`, 16.6 GB. The
  owner fetches the sites from the live server later. Their databases come along, and so do the small files Git does not have
  (settings, one SQL file), in `C:\xampp\move\tswdb-small` and `C:\xampp\move`. The active repos `tswdb-classic` and
  `tswdb-theme` are copied as usual.
- [x] Give no chat new work from here on. If one did change something, tell the setup chat before you copy.
- [x] Restart the PC. Do not open Claude; if it opens by itself, quit it from the icons by the clock.
- [x] In PowerShell **as administrator**, stop the web server and the database:

```powershell
net stop Apache2.4; net stop mysql
```

- [x] In an **ordinary** PowerShell window, sign in to the new laptop. Put its address in place of `192.168.1.23`, and type the
  password of `mover` when asked. Run this line alone:

```powershell
$N = '192.168.1.23'; net use "\\$N\IPC$" /user:$N\mover *
```

- [x] In the **same** window, paste this. Expect one to several hours over Wi-Fi.

```powershell
$D = "\\$N\move"
$o = '/E','/XJ','/MT:16','/R:5','/W:5','/NFL','/NDL','/NP'
robocopy C:\xampp "\\$N\xampp" $o /XD C:\xampp\htdocs\tswdb C:\xampp\htdocs\tswdb_legacy C:\xampp\htdocs\tswdb_migrate
robocopy "$HOME\.claude" "$D\home\.claude" CLAUDE.personal.md settings.json /R:5 /W:5 /NFL /NDL /NP
foreach ($s in 'asdev-blueprints', 'asdev-web-audit') { robocopy "$HOME\.claude\claude-agentic-setup\skills\$s\local" "$D\home\.claude\claude-agentic-setup\skills\$s\local" $o }
Get-ChildItem "$HOME\.claude\projects\*\memory" -Directory | ForEach-Object { robocopy $_.FullName "$D\home\.claude\projects\$($_.Parent.Name)\memory" $o }
foreach ($f in '.ssh', '.tilspire-release', 'tilspire-updates', 'tilspire-packages', 'tilspire-history-backup-2026-10-21', 'tilspire-com-backup-1.18.0-to-1.19.0', 'nebulingo-wt', '.cache\puppeteer', 'Documents') { robocopy "$HOME\$f" "$D\home\$f" $o }
foreach ($f in 'mysql84', 'mysql97', 'tswdb-dumps') { robocopy "C:\$f" "$D\c\$f" $o }
robocopy "$env:APPDATA\FileZilla" "$D\filezilla" $o
Copy-Item C:\Windows\System32\drivers\etc\hosts "$D\hosts.txt"
Copy-Item "$HOME\.gitconfig" "$D\home\.gitconfig"
Copy-Item "$HOME\.claude\claude-agentic-setup\.docs\new-laptop.md" "$D\new-laptop.md"
```

- [x] Each part ends with a small table. The **FAILED** column must be 0 everywhere. If it is not, run the same lines
  again: they only copy what is missing.
- [x] If the network drops or a laptop restarts, stop the web server and the database again if they run, sign in again, and run
  the same lines.
- [ ] Look through Downloads and the desktop yourself. OneDrive brings its own folders.

## 2. On the new laptop: programs and sign-ins

- [x] In PowerShell, install what the projects need:

```powershell
foreach ($p in 'Git.Git', 'GitHub.cli', 'GitHub.GitHubDesktop', 'OpenJS.NodeJS.24', 'Python.Python.3.12', 'Microsoft.VCRedist.2015+.x64', 'Microsoft.VisualStudioCode', 'AgileBits.1Password', 'AgileBits.1Password.CLI', 'Tailscale.Tailscale', 'Anthropic.Claude') { winget install --exact --id $p }
```

- [x] By hand: FileZilla. **Do not install XAMPP**: it comes with the copy.
- [ ] Only if you still use them: Chrome, Notepad++, WinRAR, VLC, AutoFirma, iCloud, Spotify, Jabra Direct, Razer Synapse,
  Cyberduck, cloudflared, Google Cloud SDK, Antigravity, DeepSeek Harness, TreeSize.
- [ ] Sign in to Claude, 1Password, Edge, OneDrive, Tailscale and GitHub (`gh auth login`). In 1Password, turn on the SSH
  agent under Settings > Developer: the servers get their keys from it. In Edge, check that "Claude in Chrome" is there.
- [x] Open a new PowerShell window and check that `python --version` and `git --version` both answer. Then install the one
  Python package Tilspire's tools need:

```powershell
python -m pip install pillow
```

## 3. On the new laptop: put everything in place

- [x] Quit Claude. In an **ordinary** PowerShell window, get the Claude setup from GitHub. Do this before the copy below,
  which puts your private files into it:

```powershell
git clone https://github.com/Vikestart/claude-agentic-setup.git "$HOME\.claude\claude-agentic-setup"
```

- [x] In PowerShell **as administrator**, close the door again. `C:\xampp` becomes yours, and the temporary user goes:

```powershell
Remove-SmbShare xampp, move -Force
Remove-NetFirewallRule -DisplayName 'Laptop move'
icacls C:\xampp /setowner (whoami) /T /C /Q
foreach ($f in 'xampp', 'move') { icacls "C:\$f" /remove mover }
net user mover /delete
```

- [x] In the ordinary window. `C:\xampp` is already in place; this moves the rest to where it belongs:

```powershell
$D = 'C:\move'
$o = '/E','/MT:16','/R:1','/W:1','/NFL','/NDL','/NP'
robocopy "$D\home" $HOME $o
foreach ($f in 'mysql84', 'mysql97', 'tswdb-dumps') { robocopy "$D\c\$f" "C:\$f" $o }
robocopy "$D\filezilla" "$env:APPDATA\FileZilla" $o
```

- [x] FAILED must be 0 here too.
- [x] In the same window, make two folder links again. The copy skips them on purpose, because it would turn them into
  separate real folders. (TSWDB's chat makes the two in `tswdb_migrate` when it sets that up again.)

```powershell
$h = 'C:\xampp\htdocs'
New-Item -ItemType Junction -Path "$h\tswdb_legacy_migrate\site\themes\tswdb" -Target "$h\tswdb-theme"
New-Item -ItemType Junction -Path "$h\nebulingo-s0\.tmp" -Target "$h\nebulingo\.tmp"
```

- [x] In PowerShell **as administrator**. This adds the local site names, trusts your own local certificates, allows long file
  names, lets every window find `php`, and starts the web server and the database:

```powershell
$D = 'C:\move'
$h = 'C:\Windows\System32\drivers\etc\hosts'; $have = (Get-Content $h) -replace '\s+', ' '
@('') + (Get-Content "$D\hosts.txt" | Where-Object { $_ -match '^\s*127\.0\.0\.1\s+\S+\.localhost' -and ($_ -replace '\s+', ' ') -notin $have }) | Add-Content $h
Get-ChildItem C:\xampp\certs\*.crt, C:\xampp\apache\conf\ssl.crt\server.crt | Import-Certificate -CertStoreLocation Cert:\LocalMachine\Root
Set-ItemProperty HKLM:\SYSTEM\CurrentControlSet\Control\FileSystem LongPathsEnabled 1
C:\xampp\apache\bin\httpd.exe -k install -n "Apache2.4"
C:\xampp\mysql\bin\mysqld.exe --install mysql --defaults-file=C:\xampp\mysql\bin\my.ini
[Environment]::SetEnvironmentVariable('Path', [Environment]::GetEnvironmentVariable('Path', 'Machine') + ';C:\xampp\php', 'Machine')
net start mysql; net start Apache2.4
```

- [x] In an ordinary window, connect the Claude setup. It ran once on 2026-12-26; run it again after the copy above, which replaces
  `settings.json`:

```powershell
python "$HOME\.claude\claude-agentic-setup\install\install.py"
```

## 4. Check it together

- [ ] Open Claude, start a chat in the `claude-agentic-setup` folder and write: **"I'm on the new laptop, carry on with
  new-laptop.md"**. The chat then:
  - runs the setup's own checks;
  - compares every project and database with the notes in `C:\xampp\move` (`project-state.txt`, made by `project-state.sh`, and
    `table-rows.txt`; the backups are in `db`);
  - opens each local site;
  - tests the connection to each server and that Tilspire's release signing works;
  - checks that the `chrome-devtools-mcp` plugin is there;
  - looks at the weekly packing of old chats, as you wanted.
- [ ] Only if the user folder is not called `aleks`, the chat also settles this with Framvis, and repairs what has the old path written in it:
  - Nebulingo's working copies in `nebulingo-wt`: `git worktree repair` with their new paths;
  - `.claude/launch.json` in Nebulingo and Tilspire.
- [ ] The chat also makes the `.tmp` folder links in Nebulingo's working copies (`nebulingo-wt`) again, to
  `C:\xampp\htdocs\nebulingo\.tmp`, in the copies still in use.
- [ ] The chat also installs Xampp Pulse's recorder (`php bin\recorder.php install` in `xampp-pulse`), and settles it with you if git
  refuses the copied folders ("dubious ownership"). In Pulse, switch the links for Folder, VS Code and Terminal on again.
- [ ] The virus scanner's exclusions do not come along. If tests run much slower than here, ask the chat which there were.

## 5. Start the projects again

One new chat per project, opened in its folder. The old chats do not come along; these files say where each one stands.

- [ ] **TSWDB, first:** folder `C:\xampp\htdocs\tswdb-classic`. Write: "Read .docs/handover.md, and start with the urgent item
  in .docs/owner-task.md that waits for my yes. The folders tswdb, tswdb_legacy and tswdb_migrate were left on the old PC on purpose; their settings
  are in C:\xampp\move\tswdb-small."
- [ ] **Nebulingo:** `C:\xampp\htdocs\nebulingo`. "Read .docs/handover.md and carry on."
- [ ] **Tilspire:** `C:\xampp\htdocs\tilspire`. "Read .docs/handover.md and carry on." Try the chat test page on your phone early:
  other work waits for it.
- [ ] **Tilspire's free Pro licence offer:** `C:\xampp\htdocs\tilspire-license`. "Read .docs/handover.md and carry on."
- [ ] **Framvis:** `C:\xampp\htdocs\framvis`. "Read .docs/task.md, from Start here, and carry on." Two questions wait for you there.
- [ ] **Xampp Pulse:** `C:\xampp\htdocs\xampp-pulse-next`. "Read .docs/handover.md and carry on."
- astole is retired. Its notes are in `C:\xampp\htdocs\astole\.docs\handover.md`.

## 6. The old PC

- [ ] From now on, work only on the new laptop. Two PCs would drift apart.
- [ ] Keep the old PC as it is for two weeks, and until each project has had one release from the new laptop.
- [ ] Then: remove it from Tailscale, sign out of 1Password, iCloud, OneDrive and Edge, and reset Windows with "Remove everything".
- [ ] On the new laptop, delete `C:\move` once everything in step 4 is ticked. It holds passwords and keys. Turn sleep on again too.

## Left behind on purpose

- Claude's login file: you sign in again instead.
- The rest of `.claude`: old chats, their undo copies and caches. They are on the old PC until you erase it.
- Temporary files, caches, and the sign-ins of Codex, Gemini and Google Cloud.
- Crash-dump tools (`symbols`).
