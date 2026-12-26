# Moving to the new laptop

Made 2026-12-23 from a check of the old PC. Go from top to bottom and tick as you go.

**The idea:** copy `C:\xampp` whole, to the same place on the new laptop. It holds every project, its database and the web
server's settings, and what GitHub never has: `.env` files, media and unfinished work. The Claude setup comes from GitHub
instead (owner, 2026-12-24); only its few private files are copied. **The old chats stay on the old PC**, and new chats
carry on from each project's working documents.

**You need:**

- An external drive with 100 GB free (the copy needs less), formatted as NTFS or exFAT. The copy contains passwords and keys, so turn on BitLocker for the drive.
- A new laptop with Windows 11 and at least 150 GB free. **The user folder should be called `aleks`**, as here: Framvis needs
  it, and it saves the repairs in step 4. To see the name, type `$HOME` in PowerShell before you install anything. With a
  Microsoft account Windows picks the name itself. If it is another one, tell the chat in step 4.

## 1. On the old PC

- [x] The project chats have saved and pushed their work and written up what only they knew (2026-12-26).
- [x] The databases are backed up, and the state of every project is noted, both in `C:\xampp\move`. They come along in the copy.
- [x] All three TSWDB site copies come along.
- [ ] Give no chat new work from here on. If one did change something, tell the setup chat before you copy.
- [ ] Restart the PC. Do not open Claude; if it opens by itself, quit it from the icons by the clock.
- [ ] In PowerShell **as administrator**, stop the web server and the database:

```powershell
net stop Apache2.4; net stop mysql
```

- [ ] In an **ordinary** PowerShell window, paste this. Change `E:` to the drive's letter. It can take an hour or more.

```powershell
$D = 'E:\move'
$o = '/E','/XJ','/MT:16','/R:1','/W:1','/NFL','/NDL','/NP'
robocopy C:\xampp "$D\xampp" $o
robocopy "$HOME\.claude" "$D\home\.claude" CLAUDE.personal.md settings.json /R:1 /W:1 /NFL /NDL /NP
foreach ($s in 'asdev-blueprints', 'asdev-web-audit') { robocopy "$HOME\.claude\claude-agentic-setup\skills\$s\local" "$D\home\.claude\claude-agentic-setup\skills\$s\local" $o }
Get-ChildItem "$HOME\.claude\projects\*\memory" -Directory | ForEach-Object { robocopy $_.FullName "$D\home\.claude\projects\$($_.Parent.Name)\memory" $o }
foreach ($f in '.ssh', '.tilspire-release', 'tilspire-updates', 'tilspire-packages', 'tilspire-history-backup-2026-10-21', 'tilspire-com-backup-1.18.0-to-1.19.0', 'nebulingo-wt', '.cache\puppeteer', 'Documents') { robocopy "$HOME\$f" "$D\home\$f" $o }
foreach ($f in 'mysql84', 'mysql97', 'tswdb-dumps') { robocopy "C:\$f" "$D\c\$f" $o }
robocopy "$env:APPDATA\FileZilla" "$D\filezilla" $o
Copy-Item C:\Windows\System32\drivers\etc\hosts "$D\hosts.txt"
Copy-Item "$HOME\.gitconfig" "$D\home\.gitconfig"
Copy-Item "$HOME\.claude\claude-agentic-setup\.docs\new-laptop.md" "$D\new-laptop.md"
```

- [ ] Each part ends with a small table. The **FAILED** column must be 0 everywhere. If it is not, run the same lines
  again: they only copy what is missing.
- [ ] Look through Downloads and the desktop yourself. OneDrive brings its own folders.

## 2. On the new laptop: programs and sign-ins

- [ ] In PowerShell, install what the projects need:

```powershell
foreach ($p in 'Git.Git', 'GitHub.cli', 'GitHub.GitHubDesktop', 'OpenJS.NodeJS.24', 'Python.Python.3.12', 'Microsoft.VCRedist.2015+.x64', 'Microsoft.VisualStudioCode', 'AgileBits.1Password', 'AgileBits.1Password.CLI', 'Tailscale.Tailscale', 'Anthropic.Claude') { winget install --exact --id $p }
```

- [ ] By hand: FileZilla. **Do not install XAMPP**: it comes with the copy.
- [ ] Only if you still use them: Chrome, Notepad++, WinRAR, VLC, AutoFirma, iCloud, Spotify, Jabra Direct, Razer Synapse,
  Cyberduck, cloudflared, Google Cloud SDK, Antigravity, DeepSeek Harness, TreeSize.
- [ ] Sign in to Claude, 1Password, Edge, OneDrive, Tailscale and GitHub (`gh auth login`). In 1Password, turn on the SSH
  agent under Settings > Developer: the servers get their keys from it. In Edge, check that "Claude in Chrome" is there.
- [ ] Open a new PowerShell window and check that `python --version` and `git --version` both answer. Then install the one
  Python package Tilspire's tools need:

```powershell
python -m pip install pillow
```

## 3. On the new laptop: put everything in place

- [ ] Quit Claude. In an **ordinary** PowerShell window, get the Claude setup from GitHub. Do this before the copy below,
  which puts your private files into it:

```powershell
git clone https://github.com/Vikestart/claude-agentic-setup.git "$HOME\.claude\claude-agentic-setup"
```

- [ ] In the same window (change `E:` again):

```powershell
$D = 'E:\move'
$o = '/E','/MT:16','/R:1','/W:1','/NFL','/NDL','/NP'
robocopy "$D\xampp" C:\xampp $o
robocopy "$D\home" $HOME $o
foreach ($f in 'mysql84', 'mysql97', 'tswdb-dumps') { robocopy "$D\c\$f" "C:\$f" $o }
robocopy "$D\filezilla" "$env:APPDATA\FileZilla" $o
```

- [ ] FAILED must be 0 here too.
- [ ] In the same window, make the four folder links again. The copy skips them on purpose, because it would turn them into
  separate real folders:

```powershell
$h = 'C:\xampp\htdocs'
New-Item -ItemType Junction -Path "$h\tswdb_migrate\site\themes\tswdb" -Target "$h\tswdb-theme"
New-Item -ItemType Junction -Path "$h\tswdb_migrate\site\themes\tswdb-classic" -Target "$h\tswdb-classic\legends"
New-Item -ItemType Junction -Path "$h\tswdb_legacy_migrate\site\themes\tswdb" -Target "$h\tswdb-theme"
New-Item -ItemType Junction -Path "$h\nebulingo-s0\.tmp" -Target "$h\nebulingo\.tmp"
```

- [ ] In PowerShell **as administrator**. This adds the local site names, trusts your own local certificates, allows long file
  names, lets every window find `php`, and starts the web server and the database:

```powershell
$D = 'E:\move'
@('') + (Get-Content "$D\hosts.txt" | Where-Object { $_ -match '^\s*127\.0\.0\.1\s+\S+\.localhost' }) | Add-Content C:\Windows\System32\drivers\etc\hosts
Get-ChildItem C:\xampp\certs\*.crt, C:\xampp\apache\conf\ssl.crt\server.crt | Import-Certificate -CertStoreLocation Cert:\LocalMachine\Root
Set-ItemProperty HKLM:\SYSTEM\CurrentControlSet\Control\FileSystem LongPathsEnabled 1
C:\xampp\apache\bin\httpd.exe -k install -n "Apache2.4"
C:\xampp\mysql\bin\mysqld.exe --install mysql --defaults-file=C:\xampp\mysql\bin\my.ini
[Environment]::SetEnvironmentVariable('Path', [Environment]::GetEnvironmentVariable('Path', 'Machine') + ';C:\xampp\php', 'Machine')
net start mysql; net start Apache2.4
```

- [ ] In an ordinary window, connect the Claude setup:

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
  in .docs/owner-task.md that waits for my yes."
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
- [ ] Erase the `move` folder on the external drive.

## Left behind on purpose

- Claude's login file: you sign in again instead.
- The rest of `.claude`: old chats, their undo copies and caches. They are on the old PC until you erase it.
- Temporary files, caches, and the sign-ins of Codex, Gemini and Google Cloud.
- Crash-dump tools (`symbols`).
