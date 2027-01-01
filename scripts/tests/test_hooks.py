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

    def push_from_elsewhere(self, command):
        """Run the guard on a command started in a folder that isn't the repo."""
        elsewhere = os.path.join(self.tmp, "elsewhere")
        os.makedirs(elsewhere, exist_ok=True)
        subprocess.run(["git", "-C", elsewhere, "init", "-q"], check=True)
        gh = os.path.join(self.tmp, "gh")  # a stand-in, so no network is needed
        with open(gh, "w", encoding="utf-8") as fh:
            fh.write("#!/bin/sh\necho public\n")
        os.chmod(gh, 0o755)
        payload = json.dumps({"tool_input": {"command": command}, "cwd": elsewhere})
        return run_script(
            "privacy-guard.py",
            payload,
            {
                "CALM_PRIVACY_TERMS": self.terms,
                "CALM_PRIVACY_SKIP": self.skip,
                "PATH": self.tmp + os.pathsep + os.environ["PATH"],
            },
        )

    def test_finds_the_repo_a_push_really_runs_in(self):
        r = self.repo
        for command in (
            f"cd {r} && git push",
            f"cd '{r}'; git push origin main 2>&1 | tail -1",
            f"cd {r}\ngit push",
            f"cd {self.tmp} && cd repo && git push",
            "cd ../repo && git push",
            "git -C ../repo push",
            f"git -C {self.tmp} -C repo push",
            f"(cd {r} && git push)",
            f"pushd {r} && git push && popd",
            f"cd {r} && cd / && cd - && git push",
            f"git -C {self.tmp}/elsewhere status && git -C {r} push",
            f"git push; git -C {r} push",
            f"R={r}; git -C $R push",
            f'R={r} && cd "${{R}}" && git push',
            f'bash -c "cd {r} && git push"',
            f"bash -c 'git -C {r} push'",
            f"cd {r} && \\\n  git push",
            f"cd {r}\ngit commit -F - <<'EOF'\nit's a note\nEOF\ngit push",
            f"cd {r} && git -c user.name=push push",
            f"{{ cd {r}; git push; }}",
            f"if cd {r}; then git push; fi",
        ):
            with self.subTest(command=command):
                res = self.push_from_elsewhere(command)
                self.assertEqual(res.returncode, 2, res.stderr)
                self.assertIn("secretcanaryterm", res.stderr)

    def test_leaves_alone_a_repo_that_is_not_being_pushed(self):
        r = self.repo
        for command in (
            "git push",
            f"(cd {r} && git status); git push",
            f"cd {r} && git status && cd - && git push",
            f"git -C {r} status && git push",
            f"git -C {r} log --grep push",
        ):
            with self.subTest(command=command):
                res = self.push_from_elsewhere(command)
                self.assertEqual(res.returncode, 0, res.stderr)

    def test_an_unreadable_folder_falls_back_to_the_current_one(self):
        payload = json.dumps({
            "tool_input": {"command": "cd $(git rev-parse --show-toplevel) && git push"},
            "cwd": self.repo,
        })
        res = run_script(
            "privacy-guard.py",
            payload,
            {"CALM_PRIVACY_TERMS": self.terms, "CALM_PRIVACY_SKIP": self.skip},
        )
        self.assertEqual(res.returncode, 2)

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
