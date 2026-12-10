"""Stdlib unit tests for calm-council dynamic seating and `-p` bridge (Spec 017)."""

import json
import os
import shutil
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


def fake_which(*present):
    present_set = set(present)
    return lambda name: ("/usr/bin/" + name) if name in present_set else None


class TestSeatConfigAndOptIn(unittest.TestCase):
    def test_missing_config_is_off_by_default(self):
        cfg, err = seat.load_config("/nonexistent/calm-council-does-not-exist.json")
        self.assertIsNone(err)
        self.assertEqual(cfg["allow_cross_host"], [])
        self.assertFalse(cfg["allow_partner_models"])
        self.assertEqual(cfg["timeout_seconds"], 90)
        res = seat.invoke_seat(cfg, "claude", "heavy", "hello", seat="Contrarian", which_fn=fake_which("claude"))
        self.assertEqual(res["status"], "blocked_opt_in")

    def test_malformed_existing_config_fails_closed_with_error(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as fh:
            fh.write("{not valid json")
            path = fh.name
        try:
            cfg, err = seat.load_config(path)
            self.assertIsNotNone(err)
            self.assertEqual(cfg["allow_cross_host"], [])
            plan = seat.plan_seating(cfg, "agy", which_fn=fake_which("claude", "agy"), config_error=err)
            self.assertFalse(plan["cross_family"])
            self.assertIsNone(plan["prompt_needed"])
            self.assertTrue(any("failing closed" in n for n in plan["notices"]))
            res = seat.invoke_seat(cfg, "claude", "heavy", "hi", which_fn=fake_which("claude"), config_error=err)
            self.assertEqual(res["status"], "config_error")
        finally:
            os.unlink(path)

    def test_partner_claude_requires_allow_partner_models_and_both_vendors(self):
        cfg = {
            "allow_cross_host": ["agy"],
            "allow_vendors": ["google", "anthropic"],
            "allow_families": ["gemini", "claude"],
            "allow_partner_models": False,
            "asked_situations": [],
            "prefer_families": [],
            "timeout_seconds": 90,
            "overrides": {},
        }
        ok_gem, _ = seat.check_opt_in(cfg, "agy", "gemini-4-neon-high")
        ok_partner, reason = seat.check_opt_in(cfg, "agy", "claude-opus-5-5-high")
        self.assertTrue(ok_gem)
        self.assertFalse(ok_partner)
        self.assertIn("allow_partner_models", reason)

        cfg["allow_partner_models"] = True
        self.assertTrue(seat.check_opt_in(cfg, "agy", "claude-opus-5-5-high")[0])

        cfg["allow_vendors"] = ["google"]
        ok_missing_v, reason_v = seat.check_opt_in(cfg, "agy", "claude-opus-5-5-high")
        self.assertFalse(ok_missing_v)
        self.assertIn("anthropic", reason_v)

    def test_first_run_prompts_once_per_situation_and_persists(self):
        tmp = tempfile.mkdtemp(prefix="calm-cfg-")
        cfg_file = os.path.join(tmp, "council.json")
        try:
            cfg, err = seat.load_config(cfg_file)
            # 1. Only agy installed -> asks agy_partner
            p1 = seat.plan_seating(cfg, "agy", discovered_agy=seat.parse_agy_models(SAMPLE_AGY_MODELS),
                                   which_fn=fake_which("agy"), config_error=err)
            self.assertEqual(p1["prompt_needed"]["situation"], "agy_partner")

            # Save yes -> agy_partner never asked again, partner seats planned with Google route
            cfg, save_err = seat.save_decision("agy_partner", True, path=cfg_file)
            self.assertIsNone(save_err)
            p2 = seat.plan_seating(cfg, "agy", discovered_agy=seat.parse_agy_models(SAMPLE_AGY_MODELS),
                                   which_fn=fake_which("agy"))
            self.assertIsNone(p2["prompt_needed"])
            self.assertTrue(p2["cross_family"])
            routes = {s["route"] for s in p2["seats"]}
            self.assertIn("claude via agy/Google", routes)

            # 2. Later installing claude triggers new both_clis situation once
            p3 = seat.plan_seating(cfg, "agy", discovered_agy=seat.parse_agy_models(SAMPLE_AGY_MODELS),
                                   which_fn=fake_which("claude", "agy"))
            self.assertEqual(p3["prompt_needed"]["situation"], "both_clis")

            # Save yes -> prefers direct claude -p over agy partner Claude
            cfg, save_err = seat.save_decision("both_clis", True, path=cfg_file)
            self.assertIsNone(save_err)
            p4 = seat.plan_seating(cfg, "agy", discovered_agy=seat.parse_agy_models(SAMPLE_AGY_MODELS),
                                   which_fn=fake_which("claude", "agy"))
            self.assertIsNone(p4["prompt_needed"])
            contrarian = next(s for s in p4["seats"] if s["seat"] == "Contrarian")
            self.assertEqual(contrarian["host"], "claude")
            self.assertEqual(contrarian["route"], "claude/Anthropic")

            # 3. Only claude installed -> asks nothing
            cfg_empty, _ = seat.load_config(os.path.join(tmp, "absent.json"))
            p5 = seat.plan_seating(cfg_empty, "claude", which_fn=fake_which("claude"))
            self.assertIsNone(p5["prompt_needed"])

            # 4. Only agy installed WITHOUT any partner models -> asks nothing
            gemini_only = seat.parse_agy_models("gemini-4-neon-high  Gemini 4 Neon (High)\n")
            p6 = seat.plan_seating(cfg_empty, "agy", discovered_agy=gemini_only, which_fn=fake_which("agy"))
            self.assertIsNone(p6["prompt_needed"])
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_save_decision_refuses_to_overwrite_invalid_config(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as fh:
            fh.write("{broken")
            path = fh.name
        try:
            cfg, err = seat.save_decision("both_clis", True, path=path)
            self.assertIsNone(cfg)
            self.assertIsNotNone(err)
            with open(path, encoding="utf-8") as fh:
                self.assertEqual(fh.read(), "{broken")
        finally:
            os.unlink(path)

    def test_nested_wrong_type_override_fails_closed(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as fh:
            json.dump({"allow_cross_host": ["claude"], "overrides": {"heavy": {"claude": 123}}}, fh)
            path = fh.name
        try:
            cfg, err = seat.load_config(path)
            self.assertIsNotNone(err)
            self.assertEqual(cfg["allow_cross_host"], [])
        finally:
            os.unlink(path)

    def test_unknown_partner_model_in_agy_fails_closed(self):
        cfg = {
            "allow_cross_host": ["agy"],
            "allow_vendors": ["google", "anthropic"],
            "allow_families": ["gemini", "claude"],
            "allow_partner_models": True,
            "asked_situations": [],
            "prefer_families": [],
            "timeout_seconds": 90,
            "overrides": {},
        }
        ok, reason = seat.check_opt_in(cfg, "agy", "acme-partner-9-high")
        self.assertFalse(ok)
        self.assertIn("unknown", reason)


class TestDiscoveryAndCommands(unittest.TestCase):
    def test_parse_agy_models_strips_spinner_and_skips_orchestrators(self):
        models = seat.parse_agy_models(SAMPLE_AGY_MODELS)
        ids = [m["id"] for m in models]
        self.assertIn("gemini-4-neon-xhigh", ids)
        self.assertIn("claude-opus-5-5-high", ids)
        self.assertNotIn("gemini-pro-orchestrator-neon", ids)

    def test_claude_and_agy_commands_enforce_isolation_flags(self):
        c_cmd = seat.build_command("claude", "opus", "Evaluate X")
        self.assertIn("--safe-mode", c_cmd)
        self.assertIn("--tools", c_cmd)
        self.assertEqual(c_cmd[-2:], ["--", "Evaluate X"])

        a_cmd = seat.build_command("agy", "gemini-4-neon-high", "Evaluate X")
        self.assertIn("--sandbox", a_cmd)
        self.assertIn("--disable-slash-commands", a_cmd)
        self.assertLess(a_cmd.index("--model"), a_cmd.index("-p"))

    def test_agy_runs_in_isolated_temp_cwd(self):
        seen_cwds = []

        def fake_runner(cmd, **kwargs):
            seen_cwds.append(kwargs.get("cwd"))
            return FakeProc(0, json.dumps({"status": "SUCCESS", "response": "Take A"}))

        cfg = {
            "allow_cross_host": ["agy"],
            "allow_vendors": ["google"],
            "allow_families": ["gemini"],
            "allow_partner_models": False,
            "asked_situations": ["both_clis"],
            "prefer_families": ["gemini"],
            "timeout_seconds": 30,
            "overrides": {},
        }
        res = seat.invoke_seat(cfg, "agy", "heavy", "prompt", seat="Contrarian",
                               discovered_agy=seat.parse_agy_models(SAMPLE_AGY_MODELS),
                               runner=fake_runner, which_fn=fake_which("agy"))
        self.assertEqual(res["status"], "ok")
        self.assertEqual(res["route"], "agy/Google")
        self.assertIn("calm-council-seat-", seen_cwds[0])


class TestFallbacksAndDeletedCLI(unittest.TestCase):
    def test_quota_cascades_same_cli_then_other_cli_native(self):
        calls = []

        def fake_runner(cmd, **kwargs):
            cli = cmd[0]
            mid = cmd[cmd.index("--model") + 1]
            calls.append((cli, mid))
            if cli == "claude":
                return FakeProc(1, "", "Error 429: usage limit reached")
            return FakeProc(0, json.dumps({"status": "SUCCESS", "response": "Reseated on Gemini"}))

        cfg = {
            "allow_cross_host": ["claude", "agy"],
            "allow_vendors": ["anthropic", "google"],
            "allow_families": ["claude", "gemini"],
            "allow_partner_models": False,
            "asked_situations": ["both_clis"],
            "prefer_families": [],
            "timeout_seconds": 30,
            "overrides": {},
        }
        res = seat.invoke_seat(cfg, "claude", "heavy", "prompt", seat="Contrarian",
                               discovered_agy=seat.parse_agy_models(SAMPLE_AGY_MODELS),
                               runner=fake_runner, which_fn=fake_which("claude", "agy"))
        self.assertEqual(res["status"], "ok")
        self.assertEqual(res["host"], "agy")
        self.assertEqual(res["family"], "gemini")
        # Tried opus then sonnet on claude, then cascaded to agy native gemini
        self.assertEqual(calls[0], ("claude", "opus"))
        self.assertEqual(calls[1], ("claude", "sonnet"))
        self.assertEqual(calls[2][0], "agy")
        self.assertEqual(len(res["fallback"]), 2)

    def test_access_denied_403_falls_back_to_accessible_model(self):
        calls = []

        def fake_runner(cmd, **kwargs):
            mid = cmd[cmd.index("--model") + 1]
            calls.append(mid)
            if mid == "fable":
                return FakeProc(1, "", "HTTP 403 Forbidden: you do not have access to model fable")
            return FakeProc(0, json.dumps({"is_error": False, "result": "Recovered", "modelUsage": {"claude-opus-5-5": {}}}))

        cfg = {
            "allow_cross_host": ["claude"],
            "allow_vendors": ["anthropic"],
            "allow_families": ["claude"],
            "allow_partner_models": False,
            "asked_situations": [],
            "prefer_families": [],
            "timeout_seconds": 30,
            "overrides": {"heavy": {"claude": ["fable", "opus"]}},
        }
        res = seat.invoke_seat(cfg, "claude", "heavy", "prompt", seat="Contrarian",
                               runner=fake_runner, which_fn=fake_which("claude"))
        self.assertEqual(res["status"], "ok")
        self.assertEqual(res["model"], "claude-opus-5-5")
        self.assertEqual(calls, ["fable", "opus"])

    def test_deleted_cli_reports_notice_without_mutating_config(self):
        cfg = {
            "allow_cross_host": ["claude", "agy"],
            "allow_vendors": ["anthropic", "google"],
            "allow_families": ["claude", "gemini"],
            "allow_partner_models": False,
            "asked_situations": ["both_clis"],
            "prefer_families": [],
            "timeout_seconds": 90,
            "overrides": {},
        }
        plan = seat.plan_seating(cfg, "agy", discovered_agy=seat.parse_agy_models(SAMPLE_AGY_MODELS),
                                 which_fn=fake_which("agy"))
        self.assertEqual(plan["missing_clis"], ["claude"])
        self.assertFalse(plan["cross_family"])
        self.assertEqual(plan["label"], "single-family, framing diversity only")
        self.assertTrue(any("claude not found" in n for n in plan["notices"]))
        # Saved opt-in stays intact for when claude is reinstalled
        self.assertIn("claude", cfg["allow_cross_host"])

    def test_timeout_degrades_gracefully(self):
        def fake_runner(cmd, **kwargs):
            raise subprocess.TimeoutExpired(cmd, kwargs.get("timeout", 30))

        cfg = {
            "allow_cross_host": ["claude"],
            "allow_vendors": ["anthropic"],
            "allow_families": ["claude"],
            "allow_partner_models": False,
            "asked_situations": [],
            "prefer_families": [],
            "timeout_seconds": 15,
            "overrides": {},
        }
        res = seat.invoke_seat(cfg, "claude", "heavy", "prompt", seat="Contrarian",
                               runner=fake_runner, which_fn=fake_which("claude"))
        self.assertEqual(res["status"], "timeout")
        self.assertIn("15s", res["error"])

    def test_plan_from_claude_prefers_gemini_over_agy_partner_claude(self):
        cfg = {
            "allow_cross_host": ["claude", "agy"],
            "allow_vendors": ["anthropic", "google"],
            "allow_families": ["claude", "gemini"],
            "allow_partner_models": True,
            "asked_situations": ["both_clis"],
            "prefer_families": ["claude", "gemini"],
            "timeout_seconds": 90,
            "overrides": {},
        }
        plan = seat.plan_seating(cfg, "claude", discovered_agy=seat.parse_agy_models(SAMPLE_AGY_MODELS),
                                 which_fn=fake_which("claude", "agy"))
        self.assertTrue(plan["cross_family"])
        self.assertEqual(plan["families"], ["claude", "gemini"])
        bridged = [s for s in plan["seats"] if s["host"] == "agy"]
        self.assertTrue(all(s["family"] == "gemini" for s in bridged))

    def test_cascade_reaches_opted_in_partner_model_when_native_clIs_exhausted(self):
        calls = []

        def fake_runner(cmd, **kwargs):
            cli = cmd[0]
            mid = cmd[cmd.index("--model") + 1]
            calls.append((cli, mid))
            if cli == "agy" and mid.startswith("claude-"):
                return FakeProc(0, json.dumps({"status": "SUCCESS", "response": "Partner Claude reply"}))
            return FakeProc(3, json.dumps({"status": "ERROR", "error": "RESOURCE_EXHAUSTED 429"}))

        cfg = {
            "allow_cross_host": ["claude", "agy"],
            "allow_vendors": ["anthropic", "google"],
            "allow_families": ["claude", "gemini"],
            "allow_partner_models": True,
            "asked_situations": ["both_clis"],
            "prefer_families": [],
            "timeout_seconds": 30,
            "overrides": {},
        }
        res = seat.invoke_seat(cfg, "claude", "heavy", "prompt", seat="Contrarian",
                               discovered_agy=seat.parse_agy_models(SAMPLE_AGY_MODELS),
                               runner=fake_runner, which_fn=fake_which("claude", "agy"))
        self.assertEqual(res["status"], "ok")
        self.assertEqual(res["route"], "claude via agy/Google")
        self.assertTrue(res["model"].startswith("claude-"))
        self.assertGreaterEqual(len(res["fallback"]), 3)

    def test_no_agy_discovery_when_unopted_or_pinned(self):
        orig_discover = seat.discover_agy_models
        called = []
        seat.discover_agy_models = lambda *a, **kw: called.append(True) or []
        try:
            cfg_claude_only = {
                "allow_cross_host": ["claude"],
                "allow_vendors": ["anthropic"],
                "allow_families": ["claude"],
                "allow_partner_models": False,
                "asked_situations": [],
                "prefer_families": [],
                "timeout_seconds": 30,
                "overrides": {},
            }
            seat.build_fallback_cascade(cfg_claude_only, "claude", "heavy", which_fn=fake_which("claude", "agy"))
            self.assertEqual(called, [])

            cfg_pinned_agy = {
                "allow_cross_host": ["agy"],
                "allow_vendors": ["google"],
                "allow_families": ["gemini"],
                "allow_partner_models": False,
                "asked_situations": [],
                "prefer_families": [],
                "timeout_seconds": 30,
                "overrides": {"heavy": {"agy": "gemini-4-neon-high"}},
            }
            cands = seat.build_fallback_cascade(cfg_pinned_agy, "agy", "heavy", which_fn=fake_which("agy"))
            self.assertEqual(cands, [("agy", "gemini-4-neon-high")])
            self.assertEqual(called, [])
        finally:
            seat.discover_agy_models = orig_discover

    def test_timeout_skips_same_host_and_enforces_single_seat_deadline(self):
        calls = []

        def fake_runner(cmd, **kwargs):
            calls.append((cmd[0], cmd[cmd.index("--model") + 1], kwargs.get("timeout")))
            raise subprocess.TimeoutExpired(cmd, kwargs.get("timeout", 15))

        now = [100.0]

        def fake_clock():
            return now[0]

        cfg = {
            "allow_cross_host": ["claude"],
            "allow_vendors": ["anthropic"],
            "allow_families": ["claude"],
            "allow_partner_models": False,
            "asked_situations": [],
            "prefer_families": [],
            "timeout_seconds": 15,
            "overrides": {},
        }
        res = seat.invoke_seat(cfg, "claude", "heavy", "prompt", seat="Contrarian",
                               runner=fake_runner, which_fn=fake_which("claude"), clock=fake_clock)
        self.assertEqual(res["status"], "timeout")
        # Must NOT retry sonnet on the same timed-out host
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0][1], "opus")


if __name__ == "__main__":
    unittest.main()
