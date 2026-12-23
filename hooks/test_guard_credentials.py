"""Checks the credentials guard (guard_credentials.py) against sample shell commands: each must be
refused or allowed as listed. None of them is run. Run after any change to the guard:
python test_guard_credentials.py [another copy of the guard]"""
import json, subprocess, sys, pathlib
from concurrent.futures import ThreadPoolExecutor
H = pathlib.Path.home().as_posix()
hook = sys.argv[1] if len(sys.argv) > 1 else f"{H}/.claude/hooks/guard_credentials.py"
W = "C:/xampp/htdocs"
cases = [  # (command, cwd, expect_block)
 ("cd ~/.claude && grep -rn 'max' --include=*.md . | head", W, True),
 ("grep -rn foo ~/.claude", W, True),
 ("grep -rn foo", H + "/.claude", True),
 ("grep -rn foo --exclude=.credentials.json ~/.claude", W, False),
 ("grep -rn foo ~/.claude/skills", W, False),
 ("cd ~/.claude && grep -rn foo skills .docs", W, False),
 ("cat ~/.claude/.credentials.json", W, True),
 (r"Get-Content $env:USERPROFILE\.claude\*", W, True),
 ("rg foo ~/.claude", W, False),
 ("rg --hidden foo ~/.claude", W, True),
 ("rg --hidden -g '!.credentials.json' foo ~/.claude", W, False),
 ("Get-ChildItem -Recurse ~/.claude | Select-String token", W, True),
 ("Get-ChildItem -Recurse ~/.claude -Filter *.md", W, False),
 ("find ~/.claude -type f -exec cat {} +", W, True),
 ("find ~/.claude/agents -name '*.md'", W, False),
 ("cd ~/.claude/agents && ls && cat opus-high-executor.md", W, False),
 ("grep -rn foo src/", W, False),
 ("git status", H, False),
 ("cd ~/.claude && find skills/asdev-web-audit -name '*.pyc' | head -3", W, False),
 ("find ~/.claude/* -type f -exec cat {} +", W, True),
 ("grep -rl secret /c/Users/aleks", W, True),
 ("cd ~/.claude && ls -A; ls -A .docs | head -3", W, False),
 ("ls -AR ~/.claude | xargs cat", W, True),
 (r"dir /s %USERPROFILE%\.claude | findstr x", W, True),
 ("Get-ChildItem ~/.claude | Select-Object Name", W, False),

 # Names the file, or a wildcard that reaches it (2026-12-23).
 ("cp ~/.claude/.cred* /tmp/x", W, True),
 (r"type C:\Users\aleks\.claude\.cred*", W, True),
 ("cat ~/.claude/{.credentials.json,settings.json}", W, True),
 ("cp ~/.claude/*credentials.json /tmp/x", W, True),
 ("python -c \"print(open('.CREDENTIALS.JSON').read())\"", W, True),
 # Text that only looks like it: every one of these was refused before 2026-12-23.
 ("grep -rn 'api.cred.never' core/lang", W, False),
 ("php -r \"echo t('sync.cred_sum');\"", W, False),
 ("printf '.cred-owner{color:red}' > a.css", W, False),
 ("grep -n 'mapi.credentials' notes.md", W, False),
 ("node -e 'client.credentials.id'", W, False),
 (r"grep -rn '\.cred.*{' css", W, False),
 ("ls config/google-credentials.json", W, False),
 # A recursive search that does not open its part of the command.
 ("(cd ~/.claude && grep -rn foo .)", W, True),
 ("timeout 60 grep -rn foo ~/.claude", W, True),
 ("LC_ALL=C grep -rn foo ~/.claude", W, True),
 ("n=$(grep -rn foo ~/.claude | wc -l)", W, True),
 ("echo \"$(grep -rn foo ~/.claude)\"", W, True),
 ("n=`grep -rn foo ~/.claude`", W, True),
 ("if grep -rn foo ~/.claude; then echo x; fi", W, True),
 ("if ! grep -rnq foo ~/.claude; then echo x; fi", W, True),
 ("gci ~/.claude -r | sls token", W, True),
 ("$n = gci ~/.claude -Rec | sls token", W, True),
 ("foreach ($f in gci -r ~/.claude) { gc $f }", W, True),
 ("grep -rn 'foo(' ~/.claude", W, True),
 ("cat $(find ~/.claude -type f)", W, True),
 ("find ~/.claude -type f | while read f; do cat \"$f\"; done", W, True),
 ("find ~/.claude -name '*.json' | xargs grep token", W, True),
 ("find ~/.claude -not -name '*.md' | xargs grep token", W, True),
 # A search for file names, and brackets or quotes around harmless work.
 ("find ~/.claude -name crlf.py | head", W, False),
 ("find ~/.claude -maxdepth 2 -type d | grep skills | head -5", W, False),
 ("f=$(find ~/.claude -name 'a*.jsonl' | head -1); tail -3 \"$f\"", W, False),
 ("ls -R ~/.claude | head -40", W, False),
 ("cd ~/.claude && grep -rn 'foo(' skills", W, False),
 ("(cd ~/.claude/skills && grep -rn foo .)", W, False),
 ("timeout 60 grep -rn foo src", W, False),
 ("git commit -m 'never run grep -rn foo ~/.claude'", W, False),
]


def run(case):
    cmd, cwd, _ = case
    return subprocess.run([sys.executable, hook], capture_output=True, text=True,
                          input=json.dumps({"tool_name": "Bash", "tool_input": {"command": cmd}, "cwd": cwd}))


bad = 0
with ThreadPoolExecutor(6) as pool:
    for (cmd, cwd, exp), r in zip(cases, pool.map(run, cases)):
        got = '"deny"' in r.stdout
        if got != exp or r.returncode or r.stderr:
            bad += 1; print("FAIL", "should block" if exp else "should pass", r.returncode, cmd, r.stderr[-300:])
print(f"{len(cases)-bad}/{len(cases)} ok")
sys.exit(bool(bad))
