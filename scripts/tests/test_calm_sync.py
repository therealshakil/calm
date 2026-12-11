#!/usr/bin/env python3
"""Stdlib unit tests for calm-sync (Spec 009, R1 through R13)."""

import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SYNC_SCRIPT = os.path.join(REPO_ROOT, ".agents", "skills", "calm-sync", "scripts", "sync.py")

spec = importlib.util.spec_from_file_location("calm_sync", SYNC_SCRIPT)
calm_sync = importlib.util.module_from_spec(spec)
spec.loader.exec_module(calm_sync)


def _git(repo, *args):
    env = dict(os.environ)
    env["GIT_CONFIG_GLOBAL"] = "/dev/null"
    env["GIT_CONFIG_NOSYSTEM"] = "1"
    proc = subprocess.run(
        ["git", "-C", repo, *args],
        capture_output=True,
        text=True,
        env=env,
        check=True,
    )
    return proc.stdout.strip()


def _init_repo(path):
    os.makedirs(path, exist_ok=True)
    _git(path, "init", "-q")
    _git(path, "config", "user.email", "test@calm.local")
    _git(path, "config", "user.name", "Calm Test")
    _git(path, "config", "commit.gpgsign", "false")


def _write(repo, rel, content):
    full = os.path.join(repo, rel)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8") as fh:
        fh.write(content)


def _commit_all(repo, msg):
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", msg)


class CalmSyncTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="calm-sync-test-")
        self.upstream = os.path.join(self.tmp.name, "upstream")
        self.adopter = os.path.join(self.tmp.name, "adopter")
        _init_repo(self.upstream)
        _init_repo(self.adopter)

        # Initial upstream commit
        _write(self.upstream, "CONSTITUTION.md", "# Constitution v1\n")
        _write(self.upstream, "AGENTS.md", "# Working calm\n")
        _write(self.upstream, "CLAUDE.md", "@AGENTS.md\n")
        _write(self.upstream, "docs/calm-language.md", "# Voice\n")
        _write(self.upstream, "docs/specs/cli-conventions.md", "# CLI\n")
        _write(self.upstream, "docs/specs/old-removed.md", "# Old\n")
        _write(self.upstream, "tokens.css", "/* calm tokens v1 */\n:root { --calm-bg: #F7F4EC; }\n")
        _write(
            self.upstream,
            "ADOPTING.md",
            "# Adopting\n- CONSTITUTION.md\n- AGENTS.md\n- CLAUDE.md\n- docs/calm-language.md\n"
            "- docs/specs/cli-conventions.md\n- tokens.css\n- CALMED.md\n",
        )
        _write(self.upstream, "CALMED.md", "# Calmed\n")
        _write(
            self.upstream,
            "docs/inherited-surface.md",
            "# Inherited surface\n\n| path | role | note |\n| --- | --- | --- |\n"
            "| `CONSTITUTION.md` | link | Articles |\n"
            "| `AGENTS.md` | link | Rules |\n"
            "| `docs/calm-language.md` | link | Voice |\n"
            "| `docs/specs/cli-conventions.md` | link | CLI |\n"
            "| `tokens.css` | copy | Tokens |\n"
            "| `ADOPTING.md` | kit | Guide |\n"
            "| `CALMED.md` | kit | Registry |\n",
        )
        _commit_all(self.upstream, "init upstream surface")

    def tearDown(self):
        self.tmp.cleanup()

    def _run_cli(self, *args):
        proc = subprocess.run(
            [sys.executable, SYNC_SCRIPT, *args],
            capture_output=True,
            text=True,
        )
        return proc.returncode, json.loads(proc.stdout)

    def test_in_step_and_content_only_non_event(self):
        """R7, R9: content-only edit in linked CONSTITUTION.md is a non-event."""
        _write(
            self.adopter,
            "AGENTS.md",
            "# Adopter\n- github.com/therealshakil/calm -> CONSTITUTION.md\n- docs/calm-language.md\n",
        )
        _write(self.adopter, "tokens.css", "/* calm tokens v1 */\n:root { --calm-bg: #F7F4EC; }\n")
        _commit_all(self.adopter, "init adopter")

        # Content-only upstream update (like Amendment 5)
        _write(self.upstream, "CONSTITUTION.md", "# Constitution v2\nArticle XI added.\n")
        _commit_all(self.upstream, "amendment 5: article XI")

        rc, out = self._run_cli("--adopter", self.adopter, "--upstream", self.upstream)
        self.assertEqual(rc, 0)
        self.assertEqual(out["status"], "in_step")
        self.assertEqual(out["proposed_links"], [])
        self.assertEqual(out["proposed_copies"], [])
        self.assertEqual(out["unsafe"], [])

    def test_renamed_link_dry_run_then_apply(self):
        """R1, R2, R4, R5: renamed link proposed in dry-run, written only on --apply without commit."""
        orig_agents = (
            "# Working calm — calm-demo\n"
            "- github.com/therealshakil/calm -> docs/specs/cli-conventions.md.\n"
            "- CONSTITUTION.md\n"
        )
        _write(self.adopter, "AGENTS.md", orig_agents)
        _commit_all(self.adopter, "init adopter")
        head_before = _git(self.adopter, "rev-parse", "HEAD")

        # Rename upstream file
        _git(self.upstream, "mv", "docs/specs/cli-conventions.md", "docs/specs/007-cli-conventions.md")
        _commit_all(self.upstream, "spec: number 007-cli-conventions")

        # Default dry-run: proposes change, does not write
        rc, out = self._run_cli("--adopter", self.adopter, "--upstream", self.upstream)
        self.assertEqual(rc, 0)
        self.assertEqual(out["status"], "drift")
        self.assertEqual(out["mode"], "dry-run")
        self.assertEqual(len(out["proposed_links"]), 1)
        self.assertEqual(out["proposed_links"][0]["from"], "docs/specs/cli-conventions.md")
        self.assertEqual(out["proposed_links"][0]["to"], "docs/specs/007-cli-conventions.md")
        self.assertTrue(out["proposed_links"][0]["commits"])
        with open(os.path.join(self.adopter, "AGENTS.md"), encoding="utf-8") as fh:
            self.assertEqual(fh.read(), orig_agents)

        # --apply: writes to working tree only, never commits
        rc, out = self._run_cli("--adopter", self.adopter, "--upstream", self.upstream, "--apply")
        self.assertEqual(rc, 0)
        self.assertEqual(out["status"], "applied")
        with open(os.path.join(self.adopter, "AGENTS.md"), encoding="utf-8") as fh:
            updated = fh.read()
        self.assertIn("docs/specs/007-cli-conventions.md.", updated)
        self.assertNotIn("docs/specs/cli-conventions.md", updated)
        self.assertEqual(_git(self.adopter, "rev-parse", "HEAD"), head_before)

    def test_chained_multi_hop_rename(self):
        """R2: traces multi-hop renames cleanly."""
        _write(self.adopter, "AGENTS.md", "- docs/specs/cli-conventions.md\n")
        _commit_all(self.adopter, "init")

        _git(self.upstream, "mv", "docs/specs/cli-conventions.md", "docs/specs/007-cli.md")
        _commit_all(self.upstream, "rename 1")
        _git(self.upstream, "mv", "docs/specs/007-cli.md", "docs/specs/007-cli-conventions.md")
        _commit_all(self.upstream, "rename 2")

        rc, out = self._run_cli("--adopter", self.adopter, "--upstream", self.upstream)
        self.assertEqual(rc, 0)
        self.assertEqual(out["proposed_links"][0]["to"], "docs/specs/007-cli-conventions.md")
        self.assertEqual(len(out["proposed_links"][0]["commits"]), 2)

    def test_removed_link_flagged_never_written(self):
        """R2, R11: removed upstream file is flagged and left untouched."""
        orig = "- docs/specs/old-removed.md\n"
        _write(self.adopter, "AGENTS.md", orig)
        _commit_all(self.adopter, "init")

        _git(self.upstream, "rm", "docs/specs/old-removed.md")
        _commit_all(self.upstream, "retire old-removed")

        rc, out = self._run_cli("--adopter", self.adopter, "--upstream", self.upstream, "--apply")
        self.assertEqual(rc, 0)
        self.assertEqual(out["status"], "drift")
        self.assertEqual(out["unsafe"][0]["kind"], "link_removed")
        with open(os.path.join(self.adopter, "AGENTS.md"), encoding="utf-8") as fh:
            self.assertEqual(fh.read(), orig)

    def test_dirty_pointer_guard(self):
        """R2, R11: dirty local AGENTS.md is never overwritten even with --apply."""
        _write(self.adopter, "AGENTS.md", "- docs/specs/cli-conventions.md\n")
        _commit_all(self.adopter, "init")

        _git(self.upstream, "mv", "docs/specs/cli-conventions.md", "docs/specs/007-cli-conventions.md")
        _commit_all(self.upstream, "rename")

        # Make uncommitted edit in adopter's AGENTS.md
        dirty_content = "- docs/specs/cli-conventions.md\n- local wip note\n"
        _write(self.adopter, "AGENTS.md", dirty_content)

        rc, out = self._run_cli("--adopter", self.adopter, "--upstream", self.upstream, "--apply")
        self.assertEqual(rc, 0)
        self.assertEqual(out["unsafe"][0]["kind"], "link_rename_blocked")
        with open(os.path.join(self.adopter, "AGENTS.md"), encoding="utf-8") as fh:
            self.assertEqual(fh.read(), dirty_content)

    def test_legacy_claude_md_unmigrated(self):
        """R1, R13: legacy CLAUDE.md-only adopter is repaired in place, never migrated to AGENTS.md."""
        _write(
            self.adopter,
            "CLAUDE.md",
            "# Legacy adopter\n- CLAUDE.md\n- docs/specs/cli-conventions.md\n",
        )
        _commit_all(self.adopter, "init legacy")

        _git(self.upstream, "mv", "docs/specs/cli-conventions.md", "docs/specs/007-cli-conventions.md")
        _commit_all(self.upstream, "rename")

        rc, out = self._run_cli("--adopter", self.adopter, "--upstream", self.upstream, "--apply")
        self.assertEqual(rc, 0)
        self.assertEqual(out["pointer_file"], "CLAUDE.md")
        self.assertEqual(out["status"], "applied")
        self.assertFalse(os.path.exists(os.path.join(self.adopter, "AGENTS.md")))
        with open(os.path.join(self.adopter, "CLAUDE.md"), encoding="utf-8") as fh:
            text = fh.read()
        self.assertIn("docs/specs/007-cli-conventions.md", text)
        self.assertIn("- CLAUDE.md", text)

    def test_built_on_calm_unchosen_layers_and_our_own_ignored(self):
        """R8 (Option A): unchosen layers, absent tokens.css, and ## Our own are never flagged."""
        _write(
            self.adopter,
            "AGENTS.md",
            "# Built on calm\n## Taken from calm\n- docs/calm-language.md\n\n"
            "## Our own\n- docs/specs/cli-conventions.md here\n",
        )
        _commit_all(self.adopter, "init built-on-calm")

        _git(self.upstream, "mv", "docs/specs/cli-conventions.md", "docs/specs/007-cli-conventions.md")
        _commit_all(self.upstream, "rename")

        rc, out = self._run_cli("--adopter", self.adopter, "--upstream", self.upstream)
        self.assertEqual(rc, 0)
        self.assertEqual(out["status"], "in_step")

    def test_stale_copy_dry_run_and_apply(self):
        """R3, R4, R5: clean stale tokens.css matching upstream history is refreshed only on --apply."""
        _write(self.adopter, "AGENTS.md", "- CONSTITUTION.md\n")
        _write(self.adopter, "tokens.css", "/* calm tokens v1 */\n:root { --calm-bg: #F7F4EC; }\n")
        _commit_all(self.adopter, "init adopter with v1 tokens")
        head_before = _git(self.adopter, "rev-parse", "HEAD")

        v2 = "/* calm tokens v2 */\n:root { --calm-bg: #F7F4EC; --calm-accent: #B5612F; }\n"
        _write(self.upstream, "tokens.css", v2)
        _commit_all(self.upstream, "tokens: add clay accent")

        # Dry-run proposes, does not overwrite
        rc, out = self._run_cli("--adopter", self.adopter, "--upstream", self.upstream)
        self.assertEqual(rc, 0)
        self.assertEqual(out["status"], "drift")
        self.assertEqual(len(out["proposed_copies"]), 1)
        self.assertTrue(out["proposed_copies"][0]["commits"])
        with open(os.path.join(self.adopter, "tokens.css"), encoding="utf-8") as fh:
            self.assertIn("v1", fh.read())

        # Apply refreshes working tree only
        rc, out = self._run_cli("--adopter", self.adopter, "--upstream", self.upstream, "--apply")
        self.assertEqual(rc, 0)
        self.assertEqual(out["status"], "applied")
        with open(os.path.join(self.adopter, "tokens.css"), encoding="utf-8") as fh:
            self.assertEqual(fh.read(), v2)
        self.assertEqual(_git(self.adopter, "rev-parse", "HEAD"), head_before)

    def test_copy_ours_marker_exempt(self):
        """R8: calm-sync: ours marker prevents overwrite and reports in_step."""
        custom = "/* calm-sync: ours: kids colour palette */\n:root { --calm-bg: #FFF0F5; }\n"
        _write(self.adopter, "tokens.css", custom)
        _commit_all(self.adopter, "init custom tokens")

        _write(self.upstream, "tokens.css", "/* calm tokens v2 */\n")
        _commit_all(self.upstream, "update tokens")

        rc, out = self._run_cli("--adopter", self.adopter, "--upstream", self.upstream, "--apply")
        self.assertEqual(rc, 0)
        self.assertEqual(out["status"], "in_step")
        self.assertEqual(len(out["exempt"]), 1)
        with open(os.path.join(self.adopter, "tokens.css"), encoding="utf-8") as fh:
            self.assertEqual(fh.read(), custom)

    def test_copy_unmarked_hand_edit_not_overwritten(self):
        """R3, R11: unmarked local hand-edit on tokens.css is reported unsafe and left untouched."""
        hand = "/* hand tweaked */\n:root { --calm-bg: #123456; }\n"
        _write(self.adopter, "tokens.css", hand)
        _commit_all(self.adopter, "hand edit")

        rc, out = self._run_cli("--adopter", self.adopter, "--upstream", self.upstream, "--apply")
        self.assertEqual(rc, 0)
        self.assertEqual(out["status"], "drift")
        self.assertEqual(out["unsafe"][0]["kind"], "copy_local_edits")
        with open(os.path.join(self.adopter, "tokens.css"), encoding="utf-8") as fh:
            self.assertEqual(fh.read(), hand)

    def test_copy_dirty_guard(self):
        """R3, R11: uncommitted edits in tokens.css block overwrite."""
        _write(self.adopter, "tokens.css", "/* calm tokens v1 */\n:root { --calm-bg: #F7F4EC; }\n")
        _commit_all(self.adopter, "init")
        _write(self.upstream, "tokens.css", "/* calm tokens v2 */\n")
        _commit_all(self.upstream, "update")

        # Dirty local file (even if matching v1 with trailing newline change or edits)
        dirty = "/* calm tokens v1 */\n:root { --calm-bg: #F7F4EC; }\n/* wip */\n"
        _write(self.adopter, "tokens.css", dirty)

        rc, out = self._run_cli("--adopter", self.adopter, "--upstream", self.upstream, "--apply")
        self.assertEqual(rc, 0)
        self.assertEqual(out["unsafe"][0]["kind"], "copy_dirty")
        with open(os.path.join(self.adopter, "tokens.css"), encoding="utf-8") as fh:
            self.assertEqual(fh.read(), dirty)

    def test_unreachable_upstream(self):
        """R11: missing upstream reports error cleanly and touches nothing."""
        rc, out = self._run_cli("--adopter", self.adopter, "--upstream", os.path.join(self.tmp.name, "nope"))
        self.assertEqual(rc, 1)
        self.assertEqual(out["status"], "error")

    def test_check_upstream_r12_and_downstream_isolation(self):
        """R12: --check-upstream catches ADOPTING.md drift; downstream sync ignores it."""
        # Real calm repo is in step
        rc, real_out = self._run_cli("--check-upstream", "--upstream", REPO_ROOT)
        self.assertEqual(rc, 0)
        self.assertEqual(real_out["status"], "in_step")

        # Introduce drift in fixture ADOPTING.md (adds docs/specs/old-removed.md not in manifest, drops tokens.css)
        _write(
            self.upstream,
            "ADOPTING.md",
            "# Adopting\n- CONSTITUTION.md\n- AGENTS.md\n- docs/calm-language.md\n"
            "- docs/specs/cli-conventions.md\n- docs/specs/old-removed.md\n",
        )
        _commit_all(self.upstream, "drift adopting")

        rc, up_out = self._run_cli("--check-upstream", "--upstream", self.upstream)
        self.assertEqual(rc, 0)
        self.assertEqual(up_out["status"], "drift")
        self.assertIn("docs/specs/old-removed.md", up_out["missing_from_manifest"])
        self.assertIn("tokens.css", up_out["missing_from_adopting"])

        # Downstream adopter whose own surface is clean still reports in_step (Articles IV, VI)
        _write(self.adopter, "AGENTS.md", "- CONSTITUTION.md\n")
        _commit_all(self.adopter, "init clean adopter")
        rc, down_out = self._run_cli("--adopter", self.adopter, "--upstream", self.upstream)
        self.assertEqual(rc, 0)
        self.assertEqual(down_out["status"], "in_step")

    def test_untracked_files_blocked(self):
        """R2, R3, R11: untracked AGENTS.md or tokens.css count as uncommitted local work."""
        _write(self.adopter, "README.md", "# Adopter\n")
        _commit_all(self.adopter, "init")

        _git(self.upstream, "mv", "docs/specs/cli-conventions.md", "docs/specs/007-cli-conventions.md")
        _write(self.upstream, "tokens.css", "/* calm tokens v2 */\n")
        _commit_all(self.upstream, "rename and update tokens")

        # Leave AGENTS.md and tokens.css untracked in adopter
        untracked_agents = "- docs/specs/cli-conventions.md\n"
        untracked_tokens = "/* calm tokens v1 */\n:root { --calm-bg: #F7F4EC; }\n"
        _write(self.adopter, "AGENTS.md", untracked_agents)
        _write(self.adopter, "tokens.css", untracked_tokens)

        rc, out = self._run_cli("--adopter", self.adopter, "--upstream", self.upstream, "--apply")
        self.assertEqual(rc, 0)
        kinds = {u["kind"] for u in out["unsafe"]}
        self.assertIn("link_rename_blocked", kinds)
        self.assertIn("copy_dirty", kinds)
        with open(os.path.join(self.adopter, "AGENTS.md"), encoding="utf-8") as fh:
            self.assertEqual(fh.read(), untracked_agents)
        with open(os.path.join(self.adopter, "tokens.css"), encoding="utf-8") as fh:
            self.assertEqual(fh.read(), untracked_tokens)

    def test_unreadable_pointer_reported_unsafe(self):
        """R11: non-UTF-8 pointer file reports pointer_unreadable instead of silent in_step."""
        with open(os.path.join(self.adopter, "AGENTS.md"), "wb") as fh:
            fh.write(b"\xff\xfe\x00invalid utf-8")
        _commit_all(self.adopter, "binary pointer")

        rc, out = self._run_cli("--adopter", self.adopter, "--upstream", self.upstream)
        self.assertEqual(rc, 0)
        self.assertEqual(out["status"], "drift")
        self.assertEqual(out["unsafe"][0]["kind"], "pointer_unreadable")

    def test_symlink_pointer_and_copy_never_overwritten(self):
        """Article VII: --apply never writes through symlinks on pointer or copied files."""
        ext_dir = os.path.join(self.tmp.name, "external")
        os.makedirs(ext_dir, exist_ok=True)
        ext_agents = os.path.join(ext_dir, "AGENTS.md")
        ext_tokens = os.path.join(ext_dir, "tokens.css")
        with open(ext_agents, "w", encoding="utf-8") as fh:
            fh.write("- docs/specs/cli-conventions.md\n")
        with open(ext_tokens, "w", encoding="utf-8") as fh:
            fh.write("/* calm tokens v1 */\n:root { --calm-bg: #F7F4EC; }\n")

        os.symlink(ext_agents, os.path.join(self.adopter, "AGENTS.md"))
        os.symlink(ext_tokens, os.path.join(self.adopter, "tokens.css"))
        _commit_all(self.adopter, "symlinked files")

        _git(self.upstream, "mv", "docs/specs/cli-conventions.md", "docs/specs/007-cli-conventions.md")
        _write(self.upstream, "tokens.css", "/* calm tokens v2 */\n")
        _commit_all(self.upstream, "update upstream")

        rc, out = self._run_cli("--adopter", self.adopter, "--upstream", self.upstream, "--apply")
        self.assertEqual(rc, 0)
        kinds = {u["kind"] for u in out["unsafe"]}
        self.assertIn("link_rename_blocked", kinds)
        self.assertIn("copy_symlink", kinds)
        with open(ext_agents, encoding="utf-8") as fh:
            self.assertEqual(fh.read(), "- docs/specs/cli-conventions.md\n")
        with open(ext_tokens, encoding="utf-8") as fh:
            self.assertIn("v1", fh.read())


if __name__ == "__main__":
    unittest.main()
