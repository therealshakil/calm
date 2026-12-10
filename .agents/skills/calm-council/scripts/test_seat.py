"""Stdlib unit tests for calm-council dynamic seating and `-p` bridge (Spec 017)."""

import json
import os
import subprocess
import sys
import tempfile
import unittest

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)
import seat  # noqa: E402


SAMPLE_AGY_MODELS = (
    "\r⠋ Fetching available models...\r⠙ Fetching available models...\r"
    "gemini-4-neon-high             Gemini 4 Neon (High)\n"
    "gemini-4-neon-xhigh            Gemini 4 Neon (XHigh)\n"
    "gemini-4-neon-medium           Gemini 4 Neon (Medium)\n"
    "gemini-4-neon-low              Gemini 4 Neon (Low)\n"
    "gemini-4-carbon-high           Gemini 4 Carbon (High)\n"
    "gemini-pro-orchestrator-neon   Orchestrator (Neon)\n"
    "claude-opus-5-5-high           Claude Opus 5.5 (High)\n"
    "claude-sonnet-5-5-medium       Claude Sonnet 5.5 (Medium)\n"
)


class FakeProc:
    def __init__(self, returncode=0, stdout="", stderr=""):
        self.returncode = returncode
        self.stdout = stdout
        self.stderr = stderr


class TestSeatConfigAndOptIn(unittest.TestCase):
    def test_missing_config_is_off_by_default(self):
        cfg = seat.load_config("/nonexistent/calm-council-does-not-exist.json")
        self.assertEqual(cfg["allow_cross_host"], [])
        self.assertEqual(cfg["allow_vendors"], [])
        self.assertEqual(cfg["allow_families"], [])
        self.assertEqual(cfg["timeout_seconds"], 90)
        res = seat.invoke_seat(cfg, "claude", "heavy", "hello", seat="Contrarian")
        self.assertEqual(res["status"], "blocked_opt_in")

    def test_partner_claude_inside_agy_requires_both_google_and_anthropic_vendors(self):
        cfg = {
            "allow_cross_host": ["agy"],
            "allow_vendors": ["google"],
            "allow_families": ["gemini", "claude"],
            "prefer_families": [],
            "timeout_seconds": 90,
            "overrides": {},
        }
        ok_gem, _ = seat.check_opt_in(cfg, "agy", "gemini-4-neon-high")
        ok_partner, reason = seat.check_opt_in(cfg, "agy", "claude-opus-5-5-high")
        self.assertTrue(ok_gem)
        self.assertFalse(ok_partner)
        self.assertIn("anthropic", reason)

        cfg["allow_vendors"].append("anthropic")
        ok_partner_after, _ = seat.check_opt_in(cfg, "agy", "claude-opus-5-5-high")
        self.assertTrue(ok_partner_after)

    def test_load_config_reads_file(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as fh:
            json.dump({
                "allow_cross_host": ["claude"],
                "allow_vendors": ["anthropic"],
                "allow_families": ["claude"],
                "timeout_seconds": 45,
            }, fh)
            path = fh.name
        try:
            cfg = seat.load_config(path)
            self.assertEqual(cfg["allow_cross_host"], ["claude"])
            self.assertEqual(cfg["timeout_seconds"], 45)
        finally:
            os.unlink(path)


class TestDiscoveryAndCommands(unittest.TestCase):
    def test_parse_agy_models_strips_spinner_and_skips_orchestrators(self):
        models = seat.parse_agy_models(SAMPLE_AGY_MODELS)
        ids = [m["id"] for m in models]
        self.assertIn("gemini-4-neon-xhigh", ids)
        self.assertIn("claude-opus-5-5-high", ids)
        self.assertNotIn("gemini-pro-orchestrator-neon", ids)

    def test_claude_command_has_non_interactive_read_only_flags(self):
        cmd = seat.build_command("claude", "opus", "Evaluate X")
        self.assertEqual(cmd[:2], ["claude", "-p"])
        self.assertIn("--safe-mode", cmd)
        self.assertIn("--no-session-persistence", cmd)
        self.assertIn("--permission-prompts", cmd)
        self.assertIn("none", cmd)
        self.assertIn("--tools", cmd)
        self.assertEqual(cmd[-2:], ["--", "Evaluate X"])

    def test_agy_command_has_sandbox_and_model_before_p(self):
        cmd = seat.build_command("agy", "gemini-4-neon-high", "Evaluate X")
        self.assertIn("--sandbox", cmd)
        self.assertIn("--disable-slash-commands", cmd)
        self.assertLess(cmd.index("--model"), cmd.index("-p"))
        self.assertEqual(cmd[-2:], ["-p", "Evaluate X"])

    def test_agy_runs_in_isolated_temp_cwd(self):
        seen_cwds = []

        def fake_runner(cmd, **kwargs):
            seen_cwds.append(kwargs.get("cwd"))
            return FakeProc(0, json.dumps({"status": "SUCCESS", "response": "Take A"}))

        cfg = {
            "allow_cross_host": ["agy"],
            "allow_vendors": ["google"],
            "allow_families": ["gemini"],
            "prefer_families": ["gemini"],
            "timeout_seconds": 30,
            "overrides": {},
        }
        discovered = seat.parse_agy_models(SAMPLE_AGY_MODELS)
        res = seat.invoke_seat(cfg, "agy", "heavy", "prompt", seat="Contrarian",
                               discovered_agy=discovered, runner=fake_runner)
        self.assertEqual(res["status"], "ok")
        self.assertEqual(res["text"], "Take A")
        self.assertEqual(len(seen_cwds), 1)
        self.assertIsNotNone(seen_cwds[0])
        self.assertIn("calm-council-seat-", seen_cwds[0])


class TestFallbacksAndDegradation(unittest.TestCase):
    def test_agy_429_quota_falls_back_to_next_eligible_model(self):
        calls = []

        def fake_runner(cmd, **kwargs):
            mid = cmd[cmd.index("--model") + 1]
            calls.append(mid)
            if len(calls) == 1:
                return FakeProc(
                    3,
                    json.dumps({"status": "ERROR", "error": "RESOURCE_EXHAUSTED (code 429): Third-party quota reached"}),
                )
            return FakeProc(0, json.dumps({"status": "SUCCESS", "response": "Fallback succeeded"}))

        cfg = {
            "allow_cross_host": ["agy"],
            "allow_vendors": ["google", "anthropic"],
            "allow_families": ["claude", "gemini"],
            "prefer_families": ["claude", "gemini"],
            "timeout_seconds": 30,
            "overrides": {},
        }
        discovered = seat.parse_agy_models(SAMPLE_AGY_MODELS)
        res = seat.invoke_seat(cfg, "agy", "heavy", "prompt", seat="Contrarian",
                               discovered_agy=discovered, runner=fake_runner)
        self.assertEqual(res["status"], "ok")
        self.assertEqual(res["text"], "Fallback succeeded")
        self.assertEqual(len(calls), 2)
        self.assertEqual(len(res["fallback"]), 1)
        self.assertIn("429", res["fallback"][0]["error"])

    def test_vanished_model_falls_back_to_next_candidate(self):
        calls = []

        def fake_runner(cmd, **kwargs):
            mid = cmd[cmd.index("--model") + 1]
            calls.append(mid)
            if len(calls) == 1:
                return FakeProc(1, "", "Error: unknown model 'retired-model'")
            return FakeProc(0, json.dumps({"is_error": False, "result": "Recovered", "modelUsage": {"claude-opus-5-5": {}}}))

        cfg = {
            "allow_cross_host": ["claude"],
            "allow_vendors": ["anthropic"],
            "allow_families": ["claude"],
            "prefer_families": [],
            "timeout_seconds": 30,
            "overrides": {"heavy": {"claude": ["retired-model", "opus"]}},
        }
        res = seat.invoke_seat(cfg, "claude", "heavy", "prompt", seat="Contrarian", runner=fake_runner)
        self.assertEqual(res["status"], "ok")
        self.assertEqual(res["model"], "claude-opus-5-5")
        self.assertEqual(len(res["fallback"]), 1)

    def test_timeout_degrades_gracefully(self):
        def fake_runner(cmd, **kwargs):
            raise subprocess.TimeoutExpired(cmd, kwargs.get("timeout", 30))

        cfg = {
            "allow_cross_host": ["claude"],
            "allow_vendors": ["anthropic"],
            "allow_families": ["claude"],
            "prefer_families": [],
            "timeout_seconds": 15,
            "overrides": {},
        }
        res = seat.invoke_seat(cfg, "claude", "heavy", "prompt", seat="Contrarian", runner=fake_runner)
        self.assertEqual(res["status"], "timeout")
        self.assertIn("15s", res["error"])

    def test_plan_defaults_to_single_family_label_when_not_opted_in(self):
        cfg = seat.load_config("/nonexistent/calm-council.json")
        plan = seat.plan_seating(cfg, "agy")
        self.assertFalse(plan["cross_family"])
        self.assertEqual(plan["label"], "single-family, framing diversity only")

    def test_plan_from_claude_prefers_gemini_over_agy_partner_claude_and_labels_honestly(self):
        cfg = {
            "allow_cross_host": ["claude", "agy"],
            "allow_vendors": ["anthropic", "google"],
            "allow_families": ["claude", "gemini"],
            "prefer_families": ["claude", "gemini"],
            "timeout_seconds": 90,
            "overrides": {},
        }
        discovered = seat.parse_agy_models(SAMPLE_AGY_MODELS)
        plan = seat.plan_seating(cfg, "claude", discovered_agy=discovered)
        self.assertTrue(plan["cross_family"])
        self.assertEqual(plan["families"], ["claude", "gemini"])
        bridged = [s for s in plan["seats"] if s["host"] == "agy"]
        self.assertTrue(all(s["family"] == "gemini" for s in bridged))

        # If only claude family is allowed on agy, label must stay single-family honestly
        cfg_same = dict(cfg, allow_families=["claude"])
        plan_same = seat.plan_seating(cfg_same, "claude", discovered_agy=discovered)
        self.assertFalse(plan_same["cross_family"])
        self.assertEqual(plan_same["label"], "single-family, framing diversity only")

    def test_unknown_partner_model_in_agy_fails_closed(self):
        cfg = {
            "allow_cross_host": ["agy"],
            "allow_vendors": ["google"],
            "allow_families": ["gemini"],
            "prefer_families": [],
            "timeout_seconds": 90,
            "overrides": {},
        }
        ok, reason = seat.check_opt_in(cfg, "agy", "acme-partner-9-high")
        self.assertFalse(ok)
        self.assertIn("unknown", reason)


if __name__ == "__main__":
    unittest.main()
