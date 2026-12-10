#!/usr/bin/env python3
"""seat.py — dynamic council seating and opt-in cross-host `-p` bridge (Spec 017).

Stdlib only (Article IX). No SDK, no daemon, no API keys.
Cross-host and cross-vendor seating stay OFF until enabled once in
`$XDG_CONFIG_HOME/calm/council.json` (default `~/.config/calm/council.json`).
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
CLAUDE_TIERS = {"heavy": ["opus", "sonnet"], "standard": ["sonnet", "opus"], "light": ["haiku", "sonnet"]}
NATIVE_FAMILY = {"claude": "claude", "agy": "gemini"}
EFFORT_TIER = {"xhigh": ("heavy", 95), "high": ("heavy", 90), "medium": ("standard", 75), "low": ("light", 60)}
RETRY_RE = re.compile(r"429|RESOURCE_EXHAUSTED|quota|rate.?limit|overloaded|not found|unknown model|invalid model", re.I)


def config_path():
    if os.environ.get("CALM_COUNCIL_CONFIG"):
        return os.path.expanduser(os.environ["CALM_COUNCIL_CONFIG"])
    return os.path.join(os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config"), "calm", "council.json")


def load_config(path=None):
    cfg = {
        "allow_cross_host": [], "allow_vendors": [], "allow_families": [],
        "prefer_families": [], "timeout_seconds": DEFAULT_TIMEOUT, "overrides": {},
    }
    try:
        with open(path or config_path(), encoding="utf-8") as fh:
            raw = json.load(fh)
    except (OSError, ValueError):
        return cfg
    if not isinstance(raw, dict):
        return cfg
    for key in ("allow_cross_host", "allow_vendors", "allow_families", "prefer_families"):
        if isinstance(raw.get(key), list):
            cfg[key] = [str(v).strip().lower() for v in raw[key] if str(v).strip()]
    if isinstance(raw.get("timeout_seconds"), (int, float)) and raw["timeout_seconds"] > 0:
        cfg["timeout_seconds"] = int(raw["timeout_seconds"])
    if isinstance(raw.get("overrides"), dict):
        cfg["overrides"] = raw["overrides"]
    return cfg


def model_metadata(host, model_id):
    """Return (family, required_vendors). Unknown partner models fail closed."""
    mid = (model_id or "").lower()
    if host == "claude":
        return "claude", {"anthropic"}
    if host == "agy":
        if mid.startswith("gemini"):
            return "gemini", {"google"}
        if mid.startswith("claude") or any(tok in mid for tok in ("opus", "sonnet", "haiku")):
            return "claude", {"google", "anthropic"}
        return "unknown", {"google", "unknown"}
    return "unknown", {host}


def check_opt_in(cfg, host, model_id):
    if host not in cfg["allow_cross_host"]:
        return False, "host '%s' is not in allow_cross_host (off by default)" % host
    family, req_vendors = model_metadata(host, model_id)
    missing = sorted(req_vendors - set(cfg["allow_vendors"]))
    if missing:
        return False, "vendor(s) %s not in allow_vendors" % ", ".join(missing)
    if family not in cfg["allow_families"]:
        return False, "family '%s' is not in allow_families" % family
    return True, ""


def classify_agy_model(model_id):
    """Classify by family prefix and effort suffix only; no codename hard-coding."""
    mid = model_id.lower()
    if "orchestrator" in mid:
        return None
    family, _ = model_metadata("agy", mid)
    if family == "unknown":
        return None
    suffix = mid.rsplit("-", 1)[-1]
    tier, rank = EFFORT_TIER.get(suffix, ("standard", 65))
    if family == "claude":
        if "opus" in mid:
            tier = "heavy" if suffix != "low" else "standard"
            rank += 4
        elif "sonnet" in mid:
            tier = "standard" if suffix != "low" else "light"
        elif "haiku" in mid:
            tier, rank = "light", min(rank, 58)
    return family, tier, rank


def parse_agy_models(text):
    models, seen = [], set()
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
        models.append({"id": mid, "display": display, "family": family, "tier": tier, "rank": rank})
    return sorted(models, key=lambda item: item["rank"], reverse=True)


def discover_agy_models(timeout=20):
    if not shutil.which("agy"):
        return []
    try:
        proc = subprocess.run(["agy", "models"], capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired):
        return []
    return parse_agy_models(proc.stdout) if proc.returncode == 0 else []


def candidates_for(cfg, host, tier, explicit_model=None, discovered_agy=None, deprioritise_family=None):
    raw = [explicit_model] if explicit_model else []
    tier_ov = (cfg.get("overrides") or {}).get(tier)
    if isinstance(tier_ov, dict) and tier_ov.get(host):
        val = tier_ov[host]
        raw.extend(val if isinstance(val, list) else [val])
    elif isinstance(tier_ov, str) and host in cfg["allow_cross_host"]:
        raw.append(tier_ov)

    if host == "claude":
        raw.extend(CLAUDE_TIERS.get(tier, ["sonnet"]))
    elif host == "agy":
        models = discovered_agy if discovered_agy is not None else discover_agy_models()
        preferred = cfg.get("prefer_families") or []
        tier_order = {
            "heavy": ("heavy", "standard"),
            "standard": ("standard", "heavy", "light"),
            "light": ("light", "standard"),
        }.get(tier, ("standard", "heavy", "light"))

        def sort_key(item):
            same = 1 if (deprioritise_family and item["family"] == deprioritise_family) else 0
            t_idx = tier_order.index(item["tier"]) if item["tier"] in tier_order else 99
            f_idx = preferred.index(item["family"]) if item["family"] in preferred else 99
            return (same, t_idx, f_idx, -item["rank"])

        raw.extend(item["id"] for item in sorted(models, key=sort_key))

    eligible, seen = [], set()
    for mid in raw:
        if mid and mid not in seen:
            seen.add(mid)
            if check_opt_in(cfg, host, mid)[0]:
                eligible.append(mid)
    return eligible


def build_command(host, model_id, prompt):
    if host == "claude":
        return [
            "claude", "-p", "--model", model_id, "--output-format", "json",
            "--safe-mode", "--no-session-persistence", "--permission-prompts", "none",
            "--tools", "", "--", prompt,
        ]
    if host == "agy":
        return [
            "agy", "--sandbox", "--disable-slash-commands",
            "--model", model_id, "--output-format", "json", "-p", prompt,
        ]
    raise ValueError("unsupported host: %s" % host)


def parse_cli_response(host, returncode, stdout, stderr):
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
            canonical = next(iter((payload.get("modelUsage") or {}).keys()), "")
            return True, (payload.get("result") or "").strip(), canonical, "", False
        err = (payload.get("result") if isinstance(payload, dict) else "") or stderr.strip() or stdout.strip()
        return False, "", "", err[:300], bool(RETRY_RE.search(err))
    if host == "agy":
        if returncode == 0 and isinstance(payload, dict) and payload.get("status") == "SUCCESS":
            return True, (payload.get("response") or "").strip(), "", "", False
        err = (payload.get("error") if isinstance(payload, dict) else "") or stderr.strip() or stdout.strip()
        return False, "", "", err[:300], (returncode == 3 or bool(RETRY_RE.search(err)))
    return False, "", "", "unsupported host", False


def _result(seat, host, model, family, status, text="", error="", fallback=None):
    return {"seat": seat, "host": host, "model": model, "family": family,
            "status": status, "text": text, "error": error, "fallback": fallback}


def invoke_seat(cfg, host, tier, prompt, seat="", explicit_model=None, timeout=None,
                discovered_agy=None, runner=subprocess.run):
    eff_timeout = timeout or cfg["timeout_seconds"]
    if explicit_model:
        ok, reason = check_opt_in(cfg, host, explicit_model)
        if not ok:
            return _result(seat, host, explicit_model, model_metadata(host, explicit_model)[0], "blocked_opt_in", error=reason)
    elif host not in cfg["allow_cross_host"]:
        return _result(seat, host, "", "", "blocked_opt_in", error="host '%s' is not in allow_cross_host (off by default)" % host)

    candidates = candidates_for(cfg, host, tier, explicit_model=explicit_model, discovered_agy=discovered_agy)
    if not candidates:
        return _result(seat, host, explicit_model or "", "", "no_eligible_model",
                       error="no opted-in model available for host '%s' tier '%s'" % (host, tier))

    tried = []
    for idx, mid in enumerate(candidates):
        family = model_metadata(host, mid)[0]
        cmd = build_command(host, mid, prompt)
        try:
            if host == "agy":
                with tempfile.TemporaryDirectory(prefix="calm-council-seat-") as empty_cwd:
                    proc = runner(cmd, cwd=empty_cwd, capture_output=True, text=True, timeout=eff_timeout)
            else:
                proc = runner(cmd, capture_output=True, text=True, timeout=eff_timeout)
            ok, text, canonical, err, retryable = parse_cli_response(host, proc.returncode, proc.stdout, proc.stderr)
        except subprocess.TimeoutExpired:
            return _result(seat, host, mid, family, "timeout", error="seat timed out after %ss" % eff_timeout,
                           fallback=tried or None)
        except OSError as exc:
            return _result(seat, host, mid, family, "error", error=str(exc), fallback=tried or None)

        if ok:
            return _result(seat, host, canonical or mid, family, "ok", text=text, fallback=tried if idx > 0 else None)
        tried.append({"model": mid, "error": err})
        if not retryable:
            return _result(seat, host, mid, family, "error", error=err, fallback=tried[:-1] or None)

    last = tried[-1]
    return _result(seat, host, last["model"], model_metadata(host, last["model"])[0], "exhausted",
                   error=last["error"], fallback=tried)


def plan_seating(cfg, current_host, discovered_agy=None):
    other_host = "claude" if current_host == "agy" else "agy"
    native_fam = NATIVE_FAMILY[current_host]
    can_bridge = other_host in cfg["allow_cross_host"] and (discovered_agy is not None or bool(shutil.which(other_host)))
    bridged_heavy = candidates_for(cfg, other_host, "heavy", discovered_agy=discovered_agy,
                                   deprioritise_family=native_fam) if can_bridge else []
    bridged_std = candidates_for(cfg, other_host, "standard", discovered_agy=discovered_agy,
                                 deprioritise_family=native_fam) if can_bridge else []

    def seat_row(name, tier, bridged):
        if bridged:
            mid = bridged[0]
            return {"seat": name, "tier": tier, "host": other_host, "model": mid,
                    "family": model_metadata(other_host, mid)[0]}
        return {"seat": name, "tier": tier, "host": current_host, "model": "native:" + tier, "family": native_fam}

    seats = [
        seat_row("Contrarian", "heavy", bridged_heavy),
        seat_row("First-principles", "heavy", []),
        seat_row("Executor", "standard", bridged_std),
        seat_row("Subtractor", "light", []),
        seat_row("ND/User", "light", []),
    ]
    families = sorted({s["family"] for s in seats})
    cross_family = len(families) >= 2
    return {
        "current_host": current_host,
        "families": families,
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
        sys.stdout.write(json.dumps(plan_seating(cfg, args.current_host), indent=2) + "\n")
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
