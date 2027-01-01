"""Tests for the shared-setup tooling: run `python install/test_setup.py`.

Everything that touches a home folder runs in a scratch one (USERPROFILE/HOME pointed at a temp
folder holding a copy of this repo), so the real ~/.claude is never changed.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "install"))

import install  # noqa: E402

FRAGMENT = json.loads((REPO / "settings" / "shared-settings.json").read_text(encoding="utf-8"))


def run(argv, home=None, cwd=None, extra_env=None):
    env = dict(os.environ)
    if home is not None:
        env.update(USERPROFILE=str(home), HOME=str(home))
    env.pop("SETUP_INSTALL_FAULT", None)
    env.update(extra_env or {})
    return subprocess.run(argv, cwd=cwd, env=env, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=300)


def scratch_home(testcase) -> Path:
    """A temp home whose ~/.claude holds a copy of this repo, minus git history and private parts."""
    home = Path(tempfile.mkdtemp(prefix="setup-test-"))
    testcase.addCleanup(shutil.rmtree, home, ignore_errors=True)
    shutil.copytree(REPO, home / ".claude" / "claude-agentic-setup",
                    ignore=shutil.ignore_patterns(".git", "__pycache__", "local", ".sandbox"))
    run(["git", "init", "-q"], cwd=home / ".claude" / "claude-agentic-setup")
    return home


class SettingsMerge(unittest.TestCase):
    def test_merge_adds_everything_once(self):
        merged, changes, _ = install.merge_settings({"theme": "dark"}, FRAGMENT, {})
        self.assertTrue(changes)
        self.assertEqual(merged["theme"], "dark")
        for entry in FRAGMENT["add"]["permissions.deny"]:
            self.assertIn(entry, merged["permissions"]["deny"])
        again, changes2, _ = install.merge_settings(merged, FRAGMENT, FRAGMENT["set"])
        self.assertEqual(changes2, [])
        self.assertEqual(again, merged)

    def test_a_personal_override_is_kept(self):
        mine = {"workflowSizeGuideline": "large"}
        merged, changes, overrides = install.merge_settings(mine, FRAGMENT, FRAGMENT["set"])
        self.assertEqual(merged["workflowSizeGuideline"], "large")
        self.assertTrue(any("workflowSizeGuideline" in o for o in overrides))

    def test_a_changed_shared_value_lands(self):
        fragment = json.loads(json.dumps(FRAGMENT))
        fragment["set"]["workflowSizeGuideline"] = "large"
        merged, changes, _ = install.merge_settings({"workflowSizeGuideline": FRAGMENT["set"]["workflowSizeGuideline"]},
                                                    fragment, FRAGMENT["set"])
        self.assertEqual(merged["workflowSizeGuideline"], "large")
        self.assertIn("updated workflowSizeGuideline", changes)

    def test_unset_removes_only_the_value_the_setup_wrote(self):
        fragment = {"unset": {"autoCompactWindow": 400000}}
        merged, changes, _ = install.merge_settings({"autoCompactWindow": 400000, "theme": "dark"}, fragment, {})
        self.assertEqual(merged, {"theme": "dark"})
        self.assertIn("unset autoCompactWindow", changes)
        mine, changes2, _ = install.merge_settings({"autoCompactWindow": 700000}, fragment, {})
        self.assertEqual(mine, {"autoCompactWindow": 700000}, "a personal value must stay")
        self.assertEqual(changes2, [])

    def test_a_hook_already_there_in_another_spelling_is_not_added_twice(self):
        mine = {"hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [
            {"type": "command", "command": 'python "C:/Users/p/.claude/hooks/guard_credentials.py"'}]}]}}
        merged, _, _ = install.merge_settings(mine, FRAGMENT, {})
        commands = [h["command"] for g in merged["hooks"]["PreToolUse"] for h in g["hooks"]]
        self.assertEqual(sum("guard_credentials.py" in c for c in commands), 1, f"guard added twice: {commands}")

    def test_an_unreadable_hook_command_fails_closed(self):
        fragment = {"add": {"hooks": {"PreToolUse": [{"matcher": "*", "command": "python ~/.claude/hooks/x.py",
                                                     "timeout": 5}]}}}
        with self.assertRaises(install.Stop, msg="unreadable hook form was not refused"):
            install.hook_scripts(fragment)

    def test_retire_removes_only_what_it_names(self):
        hook = FRAGMENT["add"]["hooks"]["PreToolUse"][0]
        base, _, _ = install.merge_settings({"permissions": {"allow": ["Bash(ours)", "Bash(mine)"]}}, FRAGMENT, {})
        fragment = {"retire": {"permissions.allow": ["Bash(ours)"], "hooks": {"PreToolUse": [hook]}}}
        merged, _, _ = install.merge_settings(base, fragment, {})
        self.assertEqual(merged["permissions"]["allow"], ["Bash(mine)"])
        self.assertNotIn("PreToolUse", merged["hooks"])


def front(path: Path) -> dict:
    head = path.read_text(encoding="utf-8").split("---")[1]
    return {k: v.strip() for k, v in (line.split(":", 1) for line in head.strip().splitlines() if ":" in line)}


class Instructions(unittest.TestCase):
    AGENTS = {r + e for r in ("builder", "reviewer", "designer") for e in ("", "-high")} | {"reviewer-ultra"}
    # These were 17 kB in every chat and 84 kB of skills before the cut of 2026-12-23, grown one good
    # reason at a time. A new rule replaces an old one; raise a number only when the owner agrees.
    BUDGET_KB = {
        "CLAUDE.shared.md": 3,
        **{f"agents/{name}.md": 1.5 for name in ("builder", "builder-high", "reviewer", "reviewer-high",
                                              "designer", "designer-high", "reviewer-ultra")},
        "skills/asdev-release/SKILL.md": 4,
        "skills/asdev-web-audit/SKILL.md": 4,
        "skills/asdev-blueprints/SKILL.md": 15,
    }

    def test_they_stay_short(self):
        skills = {p.relative_to(REPO).as_posix() for p in (REPO / "skills").glob("*/SKILL.md")}
        self.assertLessEqual(skills, set(self.BUDGET_KB), "a skill without a budget")
        for rel, kb in self.BUDGET_KB.items():
            with self.subTest(rel):
                size = (REPO / rel).stat().st_size
                self.assertLessEqual(size, kb * 1024, f"{rel} is {size} bytes, budget {kb} kB")

    def test_agents_carry_the_tools_their_role_needs(self):
        # Without `tools:` an agent inherits every tool, and re-reads all their definitions each turn.
        for name in sorted(self.AGENTS):
            with self.subTest(name):
                tools = {t.strip() for t in front(REPO / "agents" / f"{name}.md")["tools"].split(",")}
                self.assertFalse(tools & {"Agent", "Task"}, "an agent starts agents of its own")
                role = name.removesuffix("-high").removesuffix("-ultra")
                self.assertEqual({"Edit", "Write"} <= tools, role != "reviewer")
                self.assertFalse({"Edit", "Write"} & tools and role == "reviewer", "the reviewer can edit")
                self.assertEqual("Artifact" in tools, role == "designer")

    def test_ultra_reviewer_differs_only_in_model(self):
        def rest(name):
            lines = (REPO / "agents" / f"{name}.md").read_text(encoding="utf-8").splitlines()
            return [s for s in lines if not s.startswith(("name:", "description:", "model:"))]
        self.assertEqual(rest("reviewer-high"), rest("reviewer-ultra"))
        self.assertEqual(front(REPO / "agents" / "reviewer-ultra.md")["model"], "fable")

    def test_high_agents_differ_only_in_model_and_effort(self):
        def rest(name):
            lines = (REPO / "agents" / f"{name}.md").read_text(encoding="utf-8").splitlines()
            return [s for s in lines if not s.startswith(("name:", "description:", "model:", "effort:"))]
        for role in ("builder", "reviewer", "designer"):
            with self.subTest(role):
                self.assertEqual(rest(role), rest(f"{role}-high"))
                self.assertEqual(front(REPO / "agents" / f"{role}-high.md")["effort"],
                                 "medium" if role == "builder" else "high")
                self.assertEqual(front(REPO / "agents" / f"{role}-high.md")["model"], "opus")
                self.assertEqual(front(REPO / "agents" / f"{role}.md")["model"],
                                 "sonnet" if role == "builder" else "opus")


class GitBash(unittest.TestCase):
    def test_found_from_the_git_a_hook_sees(self):
        root = Path(tempfile.mkdtemp(prefix="setup-gitbash-"))
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        git = root / "Git" / "mingw64" / "libexec" / "git-core" / "git.exe"
        bash = root / "Git" / "bin" / "bash.exe"
        for f in (git, bash):
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(b"")
        env = {k: v for k, v in os.environ.items() if k != "CLAUDE_CODE_GIT_BASH_PATH"}
        with mock.patch.dict(os.environ, env, clear=True), mock.patch.object(install.os, "name", "nt"), \
                mock.patch.object(install.shutil, "which", return_value=str(git)):
            self.assertEqual(install.find_bash(), str(bash), "Git Bash not found from a hook's git.exe")


class PreCommit(unittest.TestCase):
    def setUp(self):
        self.repo = Path(tempfile.mkdtemp(prefix="setup-precommit-"))
        self.addCleanup(shutil.rmtree, self.repo, ignore_errors=True)
        run(["git", "init", "-q"], cwd=self.repo)

    def stage(self, path, text):
        target = self.repo / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
        run(["git", "add", "-f", path], cwd=self.repo)
        return run([sys.executable, str(REPO / "install" / "precommit.py")], cwd=self.repo)

    def test_clean_docs_that_name_token_prefixes_pass(self):
        r = self.stage("README.md", "Scans for `sk-ant-`, `ghp_` and `AKIA` prefixes.\n")
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_a_token_shaped_string_is_refused(self):
        fake = "gh" + "p_" + "A1b2" * 9  # built here, so no token-shaped text sits in this file
        r = self.stage("README.md", f"token = {fake}\n")
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("looks like a GitHub token", r.stdout)

    def test_a_local_overlay_is_refused(self):
        r = self.stage("skills/asdev-web-audit/local/projects.md", "private\n")
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("private folder", r.stdout)


class Verify(unittest.TestCase):
    def test_every_test_file_runs(self):
        import verify
        listed = {Path(argv[-1]).name for _, argv, _ in verify.checks([])}
        for folder in (verify.AUDIT, verify.HOME / "hooks"):
            for suite in folder.glob("test_*.py"):
                self.assertIn(suite.name, listed)

    def test_exit_zero_without_its_summary_is_not_a_pass(self):
        import verify
        self.assertEqual(verify.last_line("3/3 ok\n", r"^\d+/\d+ ok"), ("3/3 ok", True))
        self.assertFalse(verify.last_line("Traceback\n", r"^\d+/\d+ ok")[1])
        self.assertTrue(verify.last_line("anything\n", "")[1])


class Installer(unittest.TestCase):
    def installer(self, home):
        return [sys.executable, str(home / ".claude" / "claude-agentic-setup" / "install" / "install.py")]

    def seed(self, home):
        claude = home / ".claude"
        (claude / "agents").mkdir(parents=True)
        (claude / "agents" / "my-agent.md").write_text("mine\n", encoding="utf-8")
        (claude / "hooks").mkdir()
        (claude / "hooks" / "my_hook.py").write_text("print('mine')\n", encoding="utf-8")
        (claude / "CLAUDE.md").write_text("my own rules\n", encoding="utf-8")
        (claude / "settings.json").write_text(json.dumps({"theme": "dark", "workflowSizeGuideline": "large"}),
                                              encoding="utf-8")

    def test_fresh_machine_install_rerun_check_and_uninstall(self):
        home = scratch_home(self)
        self.seed(home)
        claude, repo = home / ".claude", home / ".claude" / "claude-agentic-setup"

        # A skill the repo no longer has (only its private overlay is left), and a link of their own.
        gone_skill, own = repo / "skills" / "asdev-gone", home / "own-skill"
        (gone_skill / "local").mkdir(parents=True)
        own.mkdir()
        (claude / "skills").mkdir()
        install.make_link(claude / "skills" / "asdev-gone", gone_skill)
        install.make_link(claude / "skills" / "own-skill", own)

        first = run(self.installer(home), home=home)
        self.assertEqual(first.returncode, 0, first.stdout + first.stderr)
        for link in ("agents", "hooks", ".docs", "skills/asdev-web-audit"):
            self.assertTrue(install.is_link(claude / link), link)
        self.assertFalse(install.is_link(claude / "skills" / "asdev-gone"), "a removed skill keeps its link")
        self.assertTrue((gone_skill / "local").is_dir())
        self.assertTrue(install.is_link(claude / "skills" / "own-skill"), "a person's own link was removed")
        self.assertEqual((claude / "CLAUDE.md").read_bytes(), install.STUB)
        self.assertEqual((claude / "CLAUDE.personal.md").read_text(encoding="utf-8"), "my own rules\n")
        self.assertTrue((repo / "agents" / "my-agent.md").is_file())
        self.assertTrue((repo / "hooks" / "my_hook.py").is_file())
        ignored = run(["git", "status", "--porcelain", "--ignored"], cwd=repo).stdout
        self.assertIn("!! agents/my-agent.md", ignored)
        self.assertIn("!! hooks/my_hook.py", ignored)
        settings = json.loads((claude / "settings.json").read_text(encoding="utf-8"))
        self.assertEqual(settings["theme"], "dark")
        self.assertEqual(settings["workflowSizeGuideline"], "large")
        self.assertIn(FRAGMENT["add"]["permissions.deny"][0], settings["permissions"]["deny"])
        backups = list((claude / "backups").glob("pre-install-*"))
        self.assertEqual(len(backups), 1)
        self.assertTrue((backups[0] / "agents" / "my-agent.md").is_file())

        second = run(self.installer(home), home=home)
        self.assertIn("everything was already in place", second.stdout, second.stdout)
        checked = run(self.installer(home) + ["--check"], home=home)
        self.assertEqual(checked.returncode, 0, checked.stdout)

        audit = run([sys.executable, str(claude / "skills" / "asdev-web-audit" / "scripts" / "security_audit.py"),
                     "--path", str(claude / "skills" / "asdev-web-audit")], home=home)
        self.assertEqual(audit.returncode, 0, "the scanner flagged its own folder " + audit.stdout[-800:])

        gone = run(self.installer(home) + ["--uninstall"], home=home)
        self.assertEqual(gone.returncode, 0, gone.stdout + gone.stderr)
        for link in ("agents", "hooks", ".docs", "skills/asdev-web-audit"):
            self.assertFalse(install.is_link(claude / link), link)
            self.assertTrue((claude / link).is_dir(), link)
        self.assertTrue((claude / "agents" / "my-agent.md").is_file())
        self.assertEqual((claude / "CLAUDE.md").read_bytes(), (repo / "CLAUDE.shared.md").read_bytes())

    def test_every_pull_hook_applies_the_setup(self):
        # Run as git runs them: two once passed a flag the installer no longer had, and only a pull showed it.
        home = scratch_home(self)
        self.seed(home)
        repo = home / ".claude" / "claude-agentic-setup"
        for hook, args in (("post-merge", ["0"]), ("post-rewrite", ["rebase"]), ("post-checkout", ["a", "b", "1"])):
            r = run([install.find_bash(), f"githooks/{hook}", *args], home=home, cwd=repo)
            self.assertEqual(r.returncode, 0, hook + r.stdout + r.stderr)
            checked = run(self.installer(home) + ["--check"], home=home)
            self.assertEqual(checked.returncode, 0, hook + checked.stdout)

    def test_a_failed_swap_puts_the_original_back(self):
        home = scratch_home(self)
        self.seed(home)
        claude = home / ".claude"
        r = run(self.installer(home), home=home, extra_env={"SETUP_INSTALL_FAULT": "after-backup"})
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("injected fault", r.stderr)
        self.assertTrue((claude / "agents").is_dir() and not install.is_link(claude / "agents"),
                        "agents folder was not put back")
        self.assertEqual((claude / "agents" / "my-agent.md").read_text(encoding="utf-8"), "mine\n")
        self.assertFalse((claude / "agents.install-tmp").exists())

    def test_foreign_files_stop_the_install_before_any_change(self):
        home = scratch_home(self)
        self.seed(home)
        claude = home / ".claude"
        (claude / ".docs").mkdir()
        (claude / ".docs" / "notes.md").write_text("mine\n", encoding="utf-8")
        r = run(self.installer(home), home=home)
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn(".docs holds files the repo does not have", r.stdout)
        self.assertFalse(install.is_link(claude / "agents"))
        self.assertEqual((claude / "CLAUDE.md").read_text(encoding="utf-8"), "my own rules\n")


if __name__ == "__main__":
    unittest.main(verbosity=1)
