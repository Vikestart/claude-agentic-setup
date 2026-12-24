# Moving to the new laptop

Made 2026-12-23 from a check of the old PC. Go from top to bottom and tick as you go.

**The idea:** copy two large folders whole, to the same place on the new laptop, instead of picking out files.
`C:\xampp` holds every project, its database and the web server's settings. `.claude` holds the chats, settings and
notes. This also brings what GitHub never has: `.env` files, media, unfinished work and signing keys.

**You need:**

- An external drive with 100 GB free (the copy is about 77 GB), formatted as NTFS or exFAT. FAT32 cannot hold the
  largest chat (13 GB). The copy contains passwords and keys, so turn on BitLocker for the drive.
- A new laptop with Windows 11 and at least 150 GB free. **Its user folder must have the same name as here,
  `aleks`.** Chats, settings and test tools have that path written in them. Check this first: it is hard to change later.

## 1. On the old PC

- [ ] Let the project chats finish, then tell the setup chat **"I'm moving now"**. It asks each project chat to commit
  and push, makes a fresh copy of the databases, and notes the state of every project to compare with afterwards. It also
  asks them to publish any canvas you still need, or save it in the project folder, and to note the links: drafts in the
  Temp folder are not copied. Published canvases are in your Claude account and need no copying.
- [ ] TSWDB has three site copies (18 GB together). If its chat has told you which can go, decide that first. If not, copy all.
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
robocopy "$HOME\.claude" "$D\home\.claude" $o /XF .credentials.json /XD "$HOME\.claude\file-history"
foreach ($f in '.ssh', '.tilspire-release', 'tilspire-updates', 'tilspire-packages', 'tilspire-history-backup-2026-10-21', 'tilspire-com-backup-1.18.0-to-1.19.0', 'nebulingo-wt', 'Documents') { robocopy "$HOME\$f" "$D\home\$f" $o }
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
- [ ] Open a new PowerShell window and check that `python --version` and `git --version` both answer.

## 3. On the new laptop: put everything in place

- [ ] Quit Claude. In an **ordinary** PowerShell window (change `E:` again):

```powershell
$D = 'E:\move'
$o = '/E','/MT:16','/R:1','/W:1','/NFL','/NDL','/NP'
robocopy "$D\xampp" C:\xampp $o
robocopy "$D\home" $HOME $o
foreach ($f in 'mysql84', 'mysql97', 'tswdb-dumps') { robocopy "$D\c\$f" "C:\$f" $o }
robocopy "$D\filezilla" "$env:APPDATA\FileZilla" $o
```

- [ ] FAILED must be 0 here too.
- [ ] In PowerShell **as administrator**. This adds the local site names, trusts your own local certificates, allows long file
  names, and starts the web server and the database:

```powershell
$D = 'E:\move'
@('') + (Get-Content "$D\hosts.txt" | Where-Object { $_ -match '^\s*127\.0\.0\.1\s+\S+\.localhost' }) | Add-Content C:\Windows\System32\drivers\etc\hosts
Get-ChildItem C:\xampp\certs\*.crt, C:\xampp\apache\conf\ssl.crt\server.crt | Import-Certificate -CertStoreLocation Cert:\LocalMachine\Root
Set-ItemProperty HKLM:\SYSTEM\CurrentControlSet\Control\FileSystem LongPathsEnabled 1
C:\xampp\apache\bin\httpd.exe -k install -n "Apache2.4"
C:\xampp\mysql\bin\mysqld.exe --install mysql --defaults-file=C:\xampp\mysql\bin\my.ini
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
  - compares every project and database with the notes from step 1;
  - opens each local site;
  - tests the connection to each server and that Tilspire's release signing works;
  - looks at the weekly packing of old chats, as you wanted.
- [ ] Old chats: open a project and type `/resume`. The app may not show them all, because its own list of chats has no
  documented way to move. The chat files come along either way, and a new chat carries on from the project's
  working documents.
- [ ] `builder` is on Opus here too, since the copy brings it. It goes back to Sonnet on 4 January.

## 5. The old PC

- [ ] From now on, work only on the new laptop. Two PCs would drift apart.
- [ ] Keep the old PC as it is for two weeks, and until each project has had one release from the new laptop.
- [ ] Then: remove it from Tailscale, sign out of 1Password, iCloud, OneDrive and Edge, and reset Windows with "Remove everything".
- [ ] Erase the `move` folder on the external drive.

## Left behind on purpose

- Claude's login file: you sign in again instead.
- `file-history` (4 GB): undo copies for old chats.
- Temporary files, caches, and the sign-ins of Codex, Gemini and Google Cloud.
- Crash-dump tools (`symbols`).
