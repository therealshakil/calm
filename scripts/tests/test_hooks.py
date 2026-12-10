"""Stdlib unit tests for calm's dual-host hook scripts (Spec 016 R4–R9, R11)."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCRIPTS = os.path.join(REPO_ROOT, "scripts")


def run_script(script_name, payload_text, env_extra=None, cwd=None):
    env = os.environ.copy()
    env.pop("CLAUDE_PROJECT_DIR", None)
    if env_extra:
        env.update(env_extra)
    return subprocess.run(
        [sys.executable, os.path.join(SCRIPTS, script_name)],
        input=payload_text,
        capture_output=True,
        text=True,
        env=env,
        cwd=cwd,
        timeout=15,
    )


class TestCalmCheck(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="calm-check-test-")
        self.state_dir = os.path.join(self.tmp, "state")
        self.bad_css = os.path.join(self.tmp, "bad.css")
        with open(self.bad_css, "w", encoding="utf-8") as fh:
            fh.write("body { color: #123456; }\n")
        self.good_css = os.path.join(self.tmp, "good.css")
        with open(self.good_css, "w", encoding="utf-8") as fh:
            fh.write("body { color: var(--calm-fg); }\n")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_claude_violation_exits_2_and_logs_xdg(self):
        payload = json.dumps({"tool_input": {"file_path": self.bad_css}, "cwd": self.tmp})
        res = run_script("calm-check.py", payload, {"XDG_STATE_HOME": self.state_dir})
        self.assertEqual(res.returncode, 2)
        self.assertIn("calm-check", res.stderr)
        self.assertEqual(res.stdout, "")
        self.assertTrue(os.path.isfile(os.path.join(self.state_dir, "calm", "calm-check.md")))

    def test_agy_violation_returns_protojson_overwrite_result(self):
        payload = json.dumps({
            "hookEventName": "PostToolUse",
            "toolCall": {"name": "write_file", "args": {"Path": self.bad_css}},
            "cwd": self.tmp,
            "workspacePaths": [REPO_ROOT],
        })
        res = run_script("calm-check.py", payload, {"XDG_STATE_HOME": self.state_dir})
        self.assertEqual(res.returncode, 0)
        data = json.loads(res.stdout)
        self.assertEqual(list(data.keys()), ["overwriteResult"])
        self.assertIn("calm-check", data["overwriteResult"])

    def test_agy_clean_and_errored_tool_calls_return_empty_json(self):
        for extra in ({}, {"error": "permission denied"}):
            target = self.good_css if not extra else self.bad_css
            payload = {
                "hookEventName": "PostToolUse",
                "toolCall": {"name": "edit_file", "args": {"Path": target}},
                "cwd": self.tmp,
            }
            payload.update(extra)
            res = run_script("calm-check.py", json.dumps(payload), {"XDG_STATE_HOME": self.state_dir})
            self.assertEqual(res.returncode, 0)
            self.assertEqual(json.loads(res.stdout), {})

    def test_malformed_json_fails_open(self):
        res = run_script("calm-check.py", "{not valid json", {"XDG_STATE_HOME": self.state_dir})
        self.assertEqual(res.returncode, 0)


class TestPrivacyGuard(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="calm-privacy-test-")
        self.repo = os.path.join(self.tmp, "repo")
        os.makedirs(self.repo)
        subprocess.run(["git", "-C", self.repo, "init", "-q"], check=True)
        subprocess.run(["git", "-C", self.repo, "config", "user.email", "test@example.com"], check=True)
        subprocess.run(["git", "-C", self.repo, "config", "user.name", "Test"], check=True)
        subprocess.run(
            ["git", "-C", self.repo, "remote", "add", "origin", "https://github.com/example/public-test.git"],
            check=True,
        )
        with open(os.path.join(self.repo, "note.md"), "w", encoding="utf-8") as fh:
            fh.write("contains secretcanaryterm inside\n")
        subprocess.run(["git", "-C", self.repo, "add", "note.md"], check=True)
        subprocess.run(["git", "-C", self.repo, "commit", "-q", "--no-gpg-sign", "-m", "add note"], check=True)
        self.terms = os.path.join(self.tmp, "terms.txt")
        with open(self.terms, "w", encoding="utf-8") as fh:
            fh.write("secretcanaryterm\n")
        self.skip = os.path.join(self.tmp, "skip.txt")
        with open(self.skip, "w", encoding="utf-8") as fh:
            fh.write("")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_claude_blocks_matching_push_with_exit_2(self):
        payload = json.dumps({
            "tool_input": {"command": f"git -C {self.repo} push origin main"},
            "cwd": self.repo,
        })
        res = run_script(
            "privacy-guard.py",
            payload,
            {"CALM_PRIVACY_TERMS": self.terms, "CALM_PRIVACY_SKIP": self.skip},
        )
        self.assertEqual(res.returncode, 2)
        self.assertIn("secretcanaryterm", res.stderr)

    def test_agy_blocks_matching_push_with_protojson_deny(self):
        payload = json.dumps({
            "hookEventName": "PreToolUse",
            "toolCall": {"name": "run_command", "args": {"CommandLine": f"git -C {self.repo} push origin main"}},
            "cwd": self.repo,
        })
        res = run_script(
            "privacy-guard.py",
            payload,
            {"CALM_PRIVACY_TERMS": self.terms, "CALM_PRIVACY_SKIP": self.skip},
        )
        self.assertEqual(res.returncode, 0)
        data = json.loads(res.stdout)
        self.assertEqual(data["decision"], "deny")
        self.assertIn("secretcanaryterm", data["reason"])

    def test_agy_non_push_returns_allow(self):
        payload = json.dumps({
            "hookEventName": "PreToolUse",
            "toolCall": {"name": "run_command", "args": {"CommandLine": f"git -C {self.repo} status"}},
            "cwd": self.repo,
        })
        res = run_script(
            "privacy-guard.py",
            payload,
            {"CALM_PRIVACY_TERMS": self.terms, "CALM_PRIVACY_SKIP": self.skip},
        )
        self.assertEqual(res.returncode, 0)
        self.assertEqual(json.loads(res.stdout), {"decision": "allow"})

    def test_malformed_json_fails_open(self):
        res = run_script("privacy-guard.py", "not-json")
        self.assertEqual(res.returncode, 0)


class TestSyncGhosttyTheme(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="calm-ghostty-test-")
        self.src_dir = os.path.join(self.tmp, "assets", "terminal", "ghostty")
        self.dest_dir = os.path.join(self.tmp, "dest")
        os.makedirs(self.src_dir)
        self.theme = os.path.join(self.src_dir, "calm-paper")
        with open(self.theme, "w", encoding="utf-8") as fh:
            fh.write("background = f7f4ec\n")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_claude_syncs_and_emits_system_message(self):
        payload = json.dumps({"tool_input": {"file_path": self.theme}})
        res = run_script("sync-ghostty-theme.py", payload, {"CALM_GHOSTTY_THEMES_DIR": self.dest_dir})
        self.assertEqual(res.returncode, 0)
        self.assertIn("calm-paper", json.loads(res.stdout)["systemMessage"])
        self.assertTrue(os.path.isfile(os.path.join(self.dest_dir, "calm-paper")))

    def test_agy_syncs_and_returns_empty_protojson(self):
        payload = json.dumps({
            "hookEventName": "PostToolUse",
            "toolCall": {"name": "write_file", "args": {"Path": self.theme}},
        })
        res = run_script("sync-ghostty-theme.py", payload, {"CALM_GHOSTTY_THEMES_DIR": self.dest_dir})
        self.assertEqual(res.returncode, 0)
        self.assertEqual(json.loads(res.stdout), {})
        self.assertTrue(os.path.isfile(os.path.join(self.dest_dir, "calm-paper")))

    def test_non_matching_path_is_ignored(self):
        other = os.path.join(self.tmp, "other.txt")
        with open(other, "w", encoding="utf-8") as fh:
            fh.write("hi\n")
        payload = json.dumps({
            "hookEventName": "PostToolUse",
            "toolCall": {"name": "write_file", "args": {"Path": other}},
        })
        res = run_script("sync-ghostty-theme.py", payload, {"CALM_GHOSTTY_THEMES_DIR": self.dest_dir})
        self.assertEqual(res.returncode, 0)
        self.assertEqual(json.loads(res.stdout), {})
        self.assertFalse(os.path.exists(self.dest_dir))


if __name__ == "__main__":
    unittest.main()
