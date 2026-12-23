#!/bin/sh
# Canonical asdev-web-audit gate on the exact staged index (install as .git/hooks/pre-commit, chmod +x).
# Delegates to the one scanner copy; never copy scanners into a project.
# Bypass deliberately, and only after proving zero NEW findings with audit_delta.py, with:
#   git commit --no-verify   (say so in the commit message)
sh ~/.claude/skills/asdev-web-audit/scripts/run_audit.sh --staged || {
  echo ""
  echo "Commit blocked by audit findings above (git commit --no-verify to bypass)."
  exit 1
}
