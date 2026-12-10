#!/usr/bin/env python3
"""seat.py — dynamic council seating and opt-in cross-host `-p` bridge (Spec 017).

Stdlib only (Article IX). No SDK, no daemon, no API keys.

Reads optional private config from `$XDG_CONFIG_HOME/calm/council.json`
(default `~/.config/calm/council.json`, override `CALM_COUNCIL_CONFIG`).
Cross-host and cross-vendor seating are OFF by default until the person opts in
once per host, vendor, and family.

Subcommands:
  plan   --current-host <claude|agy>
  invoke --host <claude|agy> --tier <heavy|standard|light> [--model <id>] [--seat <name>] [--timeout <sec>]
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

DEFAULT_TIMEOUT = 90
ANSI_RE = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")

CLAUDE_TIER_ALIASES = {
    "heavy": ["opus", "sonnet"],
    "standard": ["sonnet", "opus"],
    "light": ["haiku", "sonnet"],
}


def config_path():
    override = os.environ.get("CALM_COUNCIL_CONFIG")
    if override:
        return os.path.expanduser(override)
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
    return os.path.join(base, "calm", "council.json")


def load_config(path=None):
    target = path or config_path()
    defaults = {
        "allow_cross_host": [],
        "allow_vendors": [],
        "allow_families": [],
        "prefer_families": [],
        "timeout_seconds": DEFAULT_TIMEOUT,
        "overrides": {},
    }
    try:
        with open(target, encoding="utf-8") as fh:
            raw = json.load(fh)
        if not isinstance(raw, dict):
            return defaults
    except (OSError, ValueError):
        return defaults

    cfg = dict(defaults)
    for key in ("allow_cross_host", "allow_vendors", "allow_families", "prefer_families"):
        val = raw.get(key)
        if isinstance(val, list):
            cfg[key] = [str(v).strip().lower() for v in val if str(v).strip()]
    timeout = raw.get("timeout_seconds")
    if isinstance(timeout, (int, float)) and timeout > 0:
        cfg["timeout_seconds"] = int(timeout)
    if isinstance(raw.get("overrides"), dict):
        cfg["overrides"] = raw["overrides"]
    return cfg


def model_metadata(host, model_id):
    """Return (family, required_vendors) for a (host, model_id) pair."""
    mid = (model_id or "").lower()
    if host == "claude":
        return "claude", {"anthropic"}
    if host == "agy":
        if mid.startswith("claude") or "opus" in mid or "sonnet" in mid or "haiku" in mid:
            # Partner Claude models served inside agy route through Google infra.
            return "claude", {"google", "anthropic"}
        return "gemini", {"google"}
    return "unknown", {host}


def check_opt_in(cfg, host, model_id):
    """Return (allowed: bool, reason: str)."""
    if host not in cfg["allow_cross_host"]:
        return False, "host '%s' is not in allow_cross_host (off by default)" % host
    family, req_vendors = model_metadata(host, model_id)
    missing_vendors = sorted(req_vendors - set(cfg["allow_vendors"]))
    if missing_vendors:
        return False, "vendor(s) %s not in allow_vendors" % ", ".join(missing_vendors)
    if family not in cfg["allow_families"]:
        return False, "family '%s' is not in allow_families" % family
    return True, ""


def classify_agy_model(model_id):
    """Classify an agy model ID into (family, tier, rank)."""
    mid = model_id.lower()
    if "orchestrator" in mid:
        return None
    family, _ = model_metadata("agy", mid)
    if mid.startswith("claude-opus"):
        if mid.endswith("-high"):
            return (family, "heavy", 100)
        if mid.endswith("-medium"):
            return (family, "heavy", 85)
        return (family, "standard", 70)
    if mid.startswith("claude-sonnet"):
        if mid.endswith("-high"):
            return (family, "standard", 80)
        if mid.endswith("-medium"):
            return (family, "standard", 75)
        return (family, "light", 60)
    if mid.startswith("gemini-"):
        if "neon" in mid or "carbon" in mid:
            if mid.endswith("-xhigh"):
                return (family, "heavy", 98)
            if mid.endswith("-high"):
                return (family, "heavy", 92 if "neon" in mid else 88)
            if mid.endswith("-medium"):
                return (family, "standard", 78 if "neon" in mid else 74)
            if mid.endswith("-low"):
                return (family, "light", 64 if "neon" in mid else 60)
        if "hydrogen" in mid:
            if mid.endswith("-high") or mid.endswith("-xhigh"):
                return (family, "standard", 68)
            return (family, "light", 55)
    return (family, "standard", 50)


def parse_agy_models(text):
    """Parse `agy models` two-column text output into model records."""
    models = []
    seen = set()
    for raw_line in text.splitlines():
        clean = ANSI_RE.sub("", raw_line).split("\r")[-1].strip()
        if not clean or clean.startswith("Fetching "):
            continue
        parts = clean.split(None, 1)
        if len(parts) < 2:
            continue
        mid, display = parts[0].strip(), parts[1].strip()
        if not re.match(r"^[a-z0-9][a-z0-9._-]+$", mid) or mid in seen:
            continue
        classified = classify_agy_model(mid)
        if classified is None:
            continue
        seen.add(mid)
        family, tier, rank = classified
        models.append({
            "id": mid,
            "display": display,
            "family": family,
            "tier": tier,
            "rank": rank,
        })
    models.sort(key=lambda item: item["rank"], reverse=True)
    return models


def discover_agy_models(timeout=20):
    if not shutil.which("agy"):
        return []
    try:
        proc = subprocess.run(
            ["agy", "models"],
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except (OSError, subprocess.TimeoutExpired):
        return []
    if proc.returncode != 0:
        return []
    return parse_agy_models(proc.stdout)


def candidates_for(cfg, host, tier, explicit_model=None, discovered_agy=None):
    """Return ordered list of eligible model IDs for (host, tier)."""
    raw = []
    if explicit_model:
        raw.append(explicit_model)

    tier_ov = (cfg.get("overrides") or {}).get(tier)
    if isinstance(tier_ov, dict) and tier_ov.get(host):
        val = tier_ov[host]
        raw.extend(val if isinstance(val, list) else [val])
    elif isinstance(tier_ov, str) and host in cfg["allow_cross_host"]:
        raw.append(tier_ov)

    if host == "claude":
        raw.extend(CLAUDE_TIER_ALIASES.get(tier, ["sonnet"]))
    elif host == "agy":
        models = discovered_agy if discovered_agy is not None else discover_agy_models()
        preferred = cfg.get("prefer_families") or []
        tier_order = {
            "heavy": ("heavy", "standard"),
            "standard": ("standard", "heavy", "light"),
            "light": ("light", "standard"),
        }.get(tier, ("standard", "heavy", "light"))

        def sort_key(item):
            t_idx = tier_order.index(item["tier"]) if item["tier"] in tier_order else 99
            f_idx = preferred.index(item["family"]) if item["family"] in preferred else 99
            return (t_idx, f_idx, -item["rank"])

        for item in sorted(models, key=sort_key):
            raw.append(item["id"])

    eligible = []
    seen = set()
    for mid in raw:
        if not mid or mid in seen:
            continue
        seen.add(mid)
        ok, _ = check_opt_in(cfg, host, mid)
        if ok:
            eligible.append(mid)
    return eligible


def build_command(host, model_id, prompt):
    if host == "claude":
        return [
            "claude",
            "-p",
            "--model",
            model_id,
            "--output-format",
            "json",
            "--safe-mode",
            "--no-session-persistence",
            "--permission-prompts",
            "none",
            "--tools",
            "",
            "--",
            prompt,
        ]
    if host == "agy":
        return [
            "agy",
            "--sandbox",
            "--disable-slash-commands",
            "--model",
            model_id,
            "--output-format",
            "json",
            "-p",
            prompt,
        ]
    raise ValueError("unsupported host: %s" % host)


def parse_cli_response(host, returncode, stdout, stderr):
    """Return (ok, text, canonical_model, error_text, is_retryable)."""
    payload = None
    for line in reversed(stdout.splitlines()):
        line = line.strip()
        if line.startswith("{") and line.endswith("}"):
            try:
                payload = json.loads(line)
                break
            except ValueError:
                continue

    if host == "claude":
        if returncode == 0 and isinstance(payload, dict) and not payload.get("is_error"):
            model_usage = payload.get("modelUsage") or {}
            canonical = next(iter(model_usage.keys()), "")
            return True, (payload.get("result") or "").strip(), canonical, "", False
        err = (payload.get("result") if isinstance(payload, dict) else "") or stderr.strip() or stdout.strip()
        retryable = bool(re.search(r"429|quota|rate.?limit|overloaded|not found|unknown model|invalid model", err, re.I))
        return False, "", "", err[:300], retryable

    if host == "agy":
        if returncode == 0 and isinstance(payload, dict) and payload.get("status") == "SUCCESS":
            return True, (payload.get("response") or "").strip(), "", "", False
        err = (payload.get("error") if isinstance(payload, dict) else "") or stderr.strip() or stdout.strip()
        retryable = returncode == 3 or bool(
            re.search(r"429|RESOURCE_EXHAUSTED|quota|rate.?limit|not found|unknown model|invalid model", err, re.I)
        )
        return False, "", "", err[:300], retryable

    return False, "", "", "unsupported host", False


def run_single(host, model_id, prompt, timeout, runner=subprocess.run):
    cmd = build_command(host, model_id, prompt)
    if host == "agy":
        with tempfile.TemporaryDirectory(prefix="calm-council-seat-") as empty_cwd:
            proc = runner(cmd, cwd=empty_cwd, capture_output=True, text=True, timeout=timeout)
    else:
        proc = runner(cmd, capture_output=True, text=True, timeout=timeout)
    return parse_cli_response(host, proc.returncode, proc.stdout, proc.stderr)


def invoke_seat(cfg, host, tier, prompt, seat="", explicit_model=None, timeout=None,
                discovered_agy=None, runner=subprocess.run):
    eff_timeout = timeout or cfg["timeout_seconds"]
    if explicit_model:
        ok, reason = check_opt_in(cfg, host, explicit_model)
        if not ok:
            return {
                "seat": seat,
                "host": host,
                "model": explicit_model,
                "family": model_metadata(host, explicit_model)[0],
                "status": "blocked_opt_in",
                "text": "",
                "error": reason,
                "fallback": None,
            }
    elif host not in cfg["allow_cross_host"]:
        return {
            "seat": seat,
            "host": host,
            "model": "",
            "family": "",
            "status": "blocked_opt_in",
            "text": "",
            "error": "host '%s' is not in allow_cross_host (off by default)" % host,
            "fallback": None,
        }

    candidates = candidates_for(cfg, host, tier, explicit_model=explicit_model, discovered_agy=discovered_agy)
    if not candidates:
        return {
            "seat": seat,
            "host": host,
            "model": explicit_model or "",
            "family": "",
            "status": "no_eligible_model",
            "text": "",
            "error": "no opted-in model available for host '%s' tier '%s'" % (host, tier),
            "fallback": None,
        }

    tried = []
    for idx, mid in enumerate(candidates):
        family, _ = model_metadata(host, mid)
        try:
            ok, text, canonical, err, retryable = run_single(host, mid, prompt, eff_timeout, runner=runner)
        except subprocess.TimeoutExpired:
            return {
                "seat": seat,
                "host": host,
                "model": mid,
                "family": family,
                "status": "timeout",
                "text": "",
                "error": "seat timed out after %ss" % eff_timeout,
                "fallback": tried if tried else None,
            }
        except OSError as exc:
            return {
                "seat": seat,
                "host": host,
                "model": mid,
                "family": family,
                "status": "error",
                "text": "",
                "error": str(exc),
                "fallback": tried if tried else None,
            }

        if ok:
            return {
                "seat": seat,
                "host": host,
                "model": canonical or mid,
                "family": family,
                "status": "ok",
                "text": text,
                "error": "",
                "fallback": tried if idx > 0 else None,
            }

        tried.append({"model": mid, "error": err})
        if not retryable:
            return {
                "seat": seat,
                "host": host,
                "model": mid,
                "family": family,
                "status": "error",
                "text": "",
                "error": err,
                "fallback": tried[:-1] if len(tried) > 1 else None,
            }

    last = tried[-1]
    return {
        "seat": seat,
        "host": host,
        "model": last["model"],
        "family": model_metadata(host, last["model"])[0],
        "status": "exhausted",
        "text": "",
        "error": last["error"],
        "fallback": tried,
    }


def plan_seating(cfg, current_host, discovered_agy=None):
    """Build a glanceable seating plan for the five default council lenses."""
    other_host = "claude" if current_host == "agy" else "agy"
    can_bridge = other_host in cfg["allow_cross_host"] and bool(shutil.which(other_host))
    bridged_heavy = candidates_for(cfg, other_host, "heavy", discovered_agy=discovered_agy) if can_bridge else []
    bridged_std = candidates_for(cfg, other_host, "standard", discovered_agy=discovered_agy) if can_bridge else []

    seats = [
        {"seat": "Contrarian", "tier": "heavy", "host": other_host if bridged_heavy else current_host,
         "model": bridged_heavy[0] if bridged_heavy else "native:heavy"},
        {"seat": "First-principles", "tier": "heavy", "host": current_host, "model": "native:heavy"},
        {"seat": "Executor", "tier": "standard", "host": other_host if bridged_std else current_host,
         "model": bridged_std[0] if bridged_std else "native:standard"},
        {"seat": "Subtractor", "tier": "light", "host": current_host, "model": "native:light"},
        {"seat": "ND/User", "tier": "light", "host": current_host, "model": "native:light"},
    ]
    cross_family = bool(bridged_heavy or bridged_std)
    return {
        "current_host": current_host,
        "cross_family": cross_family,
        "label": "cross-family" if cross_family else "single-family, framing diversity only",
        "timeout_seconds": cfg["timeout_seconds"],
        "seats": seats,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="calm-council dynamic seating helper")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_plan = sub.add_parser("plan", help="show seat plan for the current host")
    p_plan.add_argument("--current-host", choices=("claude", "agy"), required=True)

    p_inv = sub.add_parser("invoke", help="invoke one opted-in cross-host seat (prompt on stdin)")
    p_inv.add_argument("--host", choices=("claude", "agy"), required=True)
    p_inv.add_argument("--tier", choices=("heavy", "standard", "light"), default="standard")
    p_inv.add_argument("--model", default=None)
    p_inv.add_argument("--seat", default="")
    p_inv.add_argument("--timeout", type=int, default=None)

    args = parser.parse_args(argv)
    cfg = load_config()

    if args.cmd == "plan":
        out = plan_seating(cfg, args.current_host)
        sys.stdout.write(json.dumps(out, indent=2) + "\n")
        return 0

    prompt = sys.stdin.read().strip()
    if not prompt:
        sys.stdout.write(json.dumps({"status": "error", "error": "empty prompt on stdin"}) + "\n")
        return 1
    out = invoke_seat(cfg, args.host, args.tier, prompt, seat=args.seat,
                      explicit_model=args.model, timeout=args.timeout)
    sys.stdout.write(json.dumps(out, indent=2) + "\n")
    return 0 if out["status"] == "ok" else 1


if __name__ == "__main__":
    sys.exit(main())
