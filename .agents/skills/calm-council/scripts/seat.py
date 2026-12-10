#!/usr/bin/env python3
"""seat.py — dynamic council seating and opt-in cross-host `-p` bridge (Spec 017).

Stdlib only (Article IX). No SDK, no daemon, no API keys.
Cross-host and partner-model seating stay OFF until confirmed once on first
opportunity and saved in `$XDG_CONFIG_HOME/calm/council.json`
(default `~/.config/calm/council.json`). Invalid existing config fails closed.
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

DEFAULT_TIMEOUT = 90
ANSI_RE = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
CLAUDE_TIERS = {"heavy": ["opus", "sonnet"], "standard": ["sonnet", "opus"], "light": ["haiku", "sonnet"]}
NATIVE_FAMILY = {"claude": "claude", "agy": "gemini"}
EFFORT_TIER = {"xhigh": ("heavy", 95), "high": ("heavy", 90), "medium": ("standard", 75), "low": ("light", 60)}
RETRY_RE = re.compile(
    r"429|RESOURCE_EXHAUSTED|quota|usage.?limit|rate.?limit|overloaded|"
    r"403|404|unauthorized|forbidden|permission|not.?available|unavailable|no.?access|"
    r"not found|unknown model|invalid model",
    re.I,
)
PROMPTS = {
    "both_clis": (
        "Both `claude` and `agy` are installed here. Enable cross-family council seating "
        "by default (`claude` for Anthropic, `agy` for Google)? Your answer is saved once "
        "to `~/.config/calm/council.json` so you won't be asked again."
    ),
    "agy_partner": (
        "Only `agy` is installed. It also serves Claude models, routed through Google "
        "rather than Anthropic. Seat them on the council for cross-family diversity? "
        "Saved once to `~/.config/calm/council.json`."
    ),
}


def config_path():
    if os.environ.get("CALM_COUNCIL_CONFIG"):
        return os.path.expanduser(os.environ["CALM_COUNCIL_CONFIG"])
    return os.path.join(os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config"), "calm", "council.json")


def _default_config():
    return {
        "allow_cross_host": [],
        "allow_vendors": [],
        "allow_families": [],
        "allow_partner_models": False,
        "asked_situations": [],
        "prefer_families": [],
        "timeout_seconds": DEFAULT_TIMEOUT,
        "overrides": {},
    }


def _validate_overrides(raw_ov):
    if not isinstance(raw_ov, dict):
        return None, "council.json key 'overrides' must be an object; failing closed"
    for tier, val in raw_ov.items():
        if isinstance(val, str):
            continue
        if not isinstance(val, dict):
            return None, "council.json overrides['%s'] must be a string or host map; failing closed" % tier
        for host, target in val.items():
            if isinstance(target, str):
                continue
            if isinstance(target, list) and all(isinstance(x, str) for x in target):
                continue
            return None, "council.json overrides['%s']['%s'] must be a string or list of strings; failing closed" % (tier, host)
    return raw_ov, None


def load_config(path=None):
    """Return (cfg, config_error). Present-but-invalid config fails closed."""
    target = path or config_path()
    cfg = _default_config()
    if not os.path.exists(target):
        return cfg, None
    try:
        with open(target, encoding="utf-8") as fh:
            raw = json.load(fh)
    except (OSError, ValueError) as exc:
        return cfg, "council.json unreadable or invalid JSON (%s); failing closed to current host only" % exc
    if not isinstance(raw, dict):
        return cfg, "council.json root must be a JSON object; failing closed to current host only"

    for key in ("allow_cross_host", "allow_vendors", "allow_families", "asked_situations", "prefer_families"):
        if key in raw:
            if not isinstance(raw[key], list) or not all(isinstance(v, str) for v in raw[key]):
                return _default_config(), "council.json key '%s' must be a list of strings; failing closed to current host only" % key
            cfg[key] = [v.strip().lower() for v in raw[key] if v.strip()]
    if "allow_partner_models" in raw:
        if not isinstance(raw["allow_partner_models"], bool):
            return _default_config(), "council.json key 'allow_partner_models' must be a boolean; failing closed"
        cfg["allow_partner_models"] = raw["allow_partner_models"]
    if "timeout_seconds" in raw:
        val = raw["timeout_seconds"]
        if isinstance(val, bool) or not isinstance(val, (int, float)) or val <= 0:
            return _default_config(), "council.json key 'timeout_seconds' must be a positive number; failing closed"
        cfg["timeout_seconds"] = int(val)
    if "overrides" in raw:
        validated, ov_err = _validate_overrides(raw["overrides"])
        if ov_err:
            return _default_config(), ov_err
        cfg["overrides"] = validated
    return cfg, None


def save_decision(situation, enable, path=None):
    """Persist one-time first-run choice atomically. Refuses to overwrite invalid existing config."""
    target = path or config_path()
    cfg, err = load_config(target)
    if err:
        return None, err

    if situation not in cfg["asked_situations"]:
        cfg["asked_situations"].append(situation)

    if situation == "both_clis":
        if enable:
            for host in ("claude", "agy"):
                if host not in cfg["allow_cross_host"]:
                    cfg["allow_cross_host"].append(host)
            for vendor in ("anthropic", "google"):
                if vendor not in cfg["allow_vendors"]:
                    cfg["allow_vendors"].append(vendor)
            for fam in ("claude", "gemini"):
                if fam not in cfg["allow_families"]:
                    cfg["allow_families"].append(fam)
        else:
            cfg["allow_cross_host"] = []
            cfg["allow_partner_models"] = False
    elif situation == "agy_partner":
        if enable:
            if "agy" not in cfg["allow_cross_host"]:
                cfg["allow_cross_host"].append("agy")
            for vendor in ("google", "anthropic"):
                if vendor not in cfg["allow_vendors"]:
                    cfg["allow_vendors"].append(vendor)
            for fam in ("gemini", "claude"):
                if fam not in cfg["allow_families"]:
                    cfg["allow_families"].append(fam)
            cfg["allow_partner_models"] = True
        else:
            cfg["allow_partner_models"] = False
            if cfg["allow_cross_host"] == ["agy"]:
                cfg["allow_cross_host"] = []

    parent = os.path.dirname(os.path.abspath(target))
    os.makedirs(parent, exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(prefix=".council-", suffix=".json", dir=parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(cfg, fh, indent=2)
            fh.write("\n")
        os.replace(tmp_path, target)
    except Exception:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass
        raise
    return cfg, None


def model_metadata(host, model_id):
    """Return (family, required_vendors, is_partner, route). Unknown models fail closed."""
    mid = (model_id or "").lower()
    if host == "claude":
        return "claude", {"anthropic"}, False, "claude/Anthropic"
    if host == "agy":
        if mid.startswith("gemini"):
            return "gemini", {"google"}, False, "agy/Google"
        if mid.startswith("claude") or any(tok in mid for tok in ("opus", "sonnet", "haiku")):
            return "claude", {"google", "anthropic"}, True, "claude via agy/Google"
        return "unknown", {"google", "unknown"}, True, "unknown via agy"
    return "unknown", {host}, True, "unknown"


def check_opt_in(cfg, host, model_id):
    if host not in cfg["allow_cross_host"]:
        return False, "host '%s' is not in allow_cross_host (off by default)" % host
    family, req_vendors, is_partner, _ = model_metadata(host, model_id)
    if is_partner and not cfg.get("allow_partner_models", False):
        return False, "partner-hosted model '%s' requires allow_partner_models: true" % model_id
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
    family, _, is_partner, _ = model_metadata("agy", mid)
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
    return family, tier, rank, is_partner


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
        family, tier, rank, is_partner = classified
        models.append({"id": mid, "display": display, "family": family, "tier": tier, "rank": rank, "is_partner": is_partner})
    return sorted(models, key=lambda item: item["rank"], reverse=True)


def discover_agy_models(timeout=20, which_fn=shutil.which):
    if not which_fn("agy"):
        return []
    try:
        proc = subprocess.run(["agy", "models"], capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired):
        return []
    return parse_agy_models(proc.stdout) if proc.returncode == 0 else []


def detect_prompt_needed(installed_hosts, cfg, config_error, discovered_agy=None, which_fn=shutil.which):
    """Return one-time prompt descriptor only when a real unasked cross-family opportunity exists."""
    if config_error:
        return None
    asked = set(cfg.get("asked_situations") or [])
    has_claude = "claude" in installed_hosts
    has_agy = "agy" in installed_hosts
    if has_claude and has_agy:
        already_enabled = "claude" in cfg["allow_cross_host"] and "agy" in cfg["allow_cross_host"]
        if "both_clis" not in asked and not already_enabled:
            return {"situation": "both_clis", "question": PROMPTS["both_clis"]}
    elif has_agy and not has_claude:
        already_enabled = "agy" in cfg["allow_cross_host"] and cfg.get("allow_partner_models")
        if "agy_partner" not in asked and not already_enabled:
            models = discovered_agy if discovered_agy is not None else discover_agy_models(which_fn=which_fn)
            if any(m.get("is_partner") for m in models):
                return {"situation": "agy_partner", "question": PROMPTS["agy_partner"]}
    return None


def _pinned_overrides(cfg, host, tier):
    tier_ov = (cfg.get("overrides") or {}).get(tier)
    if isinstance(tier_ov, dict) and tier_ov.get(host):
        val = tier_ov[host]
        return list(val) if isinstance(val, list) else [val]
    if isinstance(tier_ov, str) and host in cfg["allow_cross_host"]:
        return [tier_ov]
    return []


def candidates_for(cfg, host, tier, explicit_model=None, discovered_agy=None,
                   deprioritise_family=None, partner_only=False, native_only=False, which_fn=shutil.which):
    if host not in cfg["allow_cross_host"]:
        return []
    raw = [explicit_model] if explicit_model else []
    pinned = _pinned_overrides(cfg, host, tier)
    raw.extend(pinned)

    if host == "claude":
        raw.extend(CLAUDE_TIERS.get(tier, ["sonnet"]))
    elif host == "agy":
        # Skip `agy models` discovery when pinned overrides already supply models (Spec 017 R7)
        if not pinned or partner_only:
            models = discovered_agy if discovered_agy is not None else discover_agy_models(which_fn=which_fn)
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
        if not mid or mid in seen:
            continue
        seen.add(mid)
        _, _, is_partner, _ = model_metadata(host, mid)
        if partner_only and not is_partner:
            continue
        if native_only and is_partner:
            continue
        if check_opt_in(cfg, host, mid)[0]:
            eligible.append(mid)
    return eligible


def build_fallback_cascade(cfg, primary_host, tier, explicit_model=None,
                           discovered_agy=None, which_fn=shutil.which):
    """Order: same CLI native -> other opted-in CLI native -> opted-in partner models."""
    other_host = "claude" if primary_host == "agy" else "agy"
    cascade, seen = [], set()
    agy_cache = discovered_agy

    def get_agy_models(host_arg, partner_flag=False):
        nonlocal agy_cache
        if host_arg != "agy":
            return None
        if agy_cache is None and (not _pinned_overrides(cfg, "agy", tier) or partner_flag):
            agy_cache = discover_agy_models(which_fn=which_fn)
        return agy_cache

    def add_pairs(host_arg, mids):
        for mid in mids:
            if (host_arg, mid) not in seen:
                seen.add((host_arg, mid))
                cascade.append((host_arg, mid))

    # 1. Primary host (only if installed and opted in)
    if primary_host in cfg["allow_cross_host"] and which_fn(primary_host):
        if explicit_model and check_opt_in(cfg, primary_host, explicit_model)[0]:
            add_pairs(primary_host, [explicit_model])
        add_pairs(primary_host, candidates_for(cfg, primary_host, tier, discovered_agy=get_agy_models(primary_host),
                                               native_only=True, which_fn=which_fn))

    # 2. Other opted-in CLI's native family (strictly guarded before any discovery call)
    if other_host in cfg["allow_cross_host"] and which_fn(other_host):
        add_pairs(other_host, candidates_for(cfg, other_host, tier, discovered_agy=get_agy_models(other_host),
                                             native_only=True, which_fn=which_fn))

    # 3. Opted-in partner models (e.g. Claude via agy/Google), only if explicitly opted in
    if cfg.get("allow_partner_models") and "agy" in cfg["allow_cross_host"] and which_fn("agy"):
        add_pairs("agy", candidates_for(cfg, "agy", tier, discovered_agy=get_agy_models("agy", partner_flag=True),
                                        partner_only=True, which_fn=which_fn))
    return cascade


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


def _result(seat, host, model, family, route, status, text="", error="", fallback=None):
    return {
        "seat": seat, "host": host, "model": model, "family": family,
        "route": route, "status": status, "text": text, "error": error, "fallback": fallback,
    }


def invoke_seat(cfg, host, tier, prompt, seat="", explicit_model=None, timeout=None,
                discovered_agy=None, runner=subprocess.run, which_fn=shutil.which,
                config_error=None, clock=time.monotonic):
    eff_timeout = timeout or cfg["timeout_seconds"]
    if config_error:
        return _result(seat, host, explicit_model or "", "", "", "config_error", error=config_error)
    if explicit_model:
        ok, reason = check_opt_in(cfg, host, explicit_model)
        if not ok:
            fam, _, _, route = model_metadata(host, explicit_model)
            return _result(seat, host, explicit_model, fam, route, "blocked_opt_in", error=reason)
    elif host not in cfg["allow_cross_host"]:
        return _result(seat, host, "", "", "", "blocked_opt_in",
                       error="host '%s' is not in allow_cross_host (off by default)" % host)

    cascade = build_fallback_cascade(cfg, host, tier, explicit_model=explicit_model,
                                     discovered_agy=discovered_agy, which_fn=which_fn)
    if not cascade:
        if not which_fn(host):
            return _result(seat, host, explicit_model or "", "", "", "cli_missing",
                           error="%s not found and no opted-in fallback CLI available" % host)
        return _result(seat, host, explicit_model or "", "", "", "no_eligible_model",
                       error="no opted-in model available for host '%s' tier '%s'" % (host, tier))

    tried = []
    timed_out_hosts = set()
    deadline = clock() + eff_timeout
    if not which_fn(host):
        tried.append({"host": host, "model": explicit_model or "", "error": "%s not found" % host})

    for cand_host, mid in cascade:
        if cand_host in timed_out_hosts:
            continue
        remaining = deadline - clock()
        if remaining <= 0:
            tried.append({"host": cand_host, "model": mid, "error": "seat deadline (%ss) reached" % eff_timeout})
            break
        family, _, _, route = model_metadata(cand_host, mid)
        cmd = build_command(cand_host, mid, prompt)
        try:
            if cand_host == "agy":
                with tempfile.TemporaryDirectory(prefix="calm-council-seat-") as empty_cwd:
                    proc = runner(cmd, cwd=empty_cwd, capture_output=True, text=True, timeout=remaining)
            else:
                proc = runner(cmd, capture_output=True, text=True, timeout=remaining)
            ok, text, canonical, err, retryable = parse_cli_response(cand_host, proc.returncode, proc.stdout, proc.stderr)
        except subprocess.TimeoutExpired:
            timed_out_hosts.add(cand_host)
            tried.append({"host": cand_host, "model": mid, "error": "timed out after %ss" % eff_timeout})
            continue
        except OSError as exc:
            tried.append({"host": cand_host, "model": mid, "error": str(exc)})
            continue

        if ok:
            return _result(seat, cand_host, canonical or mid, family, route, "ok",
                           text=text, fallback=tried if tried else None)
        tried.append({"host": cand_host, "model": mid, "error": err})
        if not retryable:
            return _result(seat, cand_host, mid, family, route, "error",
                           error=err, fallback=tried[:-1] or None)

    last = tried[-1]
    last_host, last_mid = last["host"], last["model"]
    fam, _, _, route = model_metadata(last_host, last_mid)
    status = "timeout" if ("timed out" in last["error"] or "deadline" in last["error"]) else "exhausted"
    return _result(seat, last_host, last_mid, fam, route, status, error=last["error"], fallback=tried)


def plan_seating(cfg, current_host, discovered_agy=None, which_fn=shutil.which, config_error=None):
    installed = [h for h in ("claude", "agy") if which_fn(h)]
    agy_cache = discovered_agy
    prompt_needed = detect_prompt_needed(installed, cfg, config_error, discovered_agy=agy_cache, which_fn=which_fn)
    missing_clis = [h for h in cfg["allow_cross_host"] if h not in installed]
    native_fam = NATIVE_FAMILY[current_host]
    native_route = "claude/Anthropic" if current_host == "claude" else "agy/Google"
    other_host = "claude" if current_host == "agy" else "agy"

    bridged_host = None
    bridged_heavy, bridged_std = [], []
    if not config_error:
        if other_host in cfg["allow_cross_host"] and other_host in installed:
            bridged_host = other_host
            if other_host == "agy" and agy_cache is None and (not _pinned_overrides(cfg, "agy", "heavy") or not _pinned_overrides(cfg, "agy", "standard")):
                agy_cache = discover_agy_models(which_fn=which_fn)
            bridged_heavy = candidates_for(cfg, other_host, "heavy", discovered_agy=agy_cache,
                                           deprioritise_family=native_fam, native_only=True, which_fn=which_fn)
            bridged_std = candidates_for(cfg, other_host, "standard", discovered_agy=agy_cache,
                                         deprioritise_family=native_fam, native_only=True, which_fn=which_fn)
        if not bridged_heavy and current_host == "agy" and "agy" in installed and cfg.get("allow_partner_models"):
            bridged_host = "agy"
            if agy_cache is None:
                agy_cache = discover_agy_models(which_fn=which_fn)
            bridged_heavy = candidates_for(cfg, "agy", "heavy", discovered_agy=agy_cache,
                                           partner_only=True, which_fn=which_fn)
            bridged_std = candidates_for(cfg, "agy", "standard", discovered_agy=agy_cache,
                                         partner_only=True, which_fn=which_fn)

    def seat_row(name, tier, bridged):
        if bridged and bridged_host:
            mid = bridged[0]
            fam, _, _, route = model_metadata(bridged_host, mid)
            return {"seat": name, "tier": tier, "host": bridged_host, "model": mid, "family": fam, "route": route}
        return {"seat": name, "tier": tier, "host": current_host, "model": "native:" + tier,
                "family": native_fam, "route": native_route}

    seats = [
        seat_row("Contrarian", "heavy", bridged_heavy),
        seat_row("First-principles", "heavy", []),
        seat_row("Executor", "standard", bridged_std),
        seat_row("Subtractor", "light", []),
        seat_row("ND/User", "light", []),
    ]
    families = sorted({s["family"] for s in seats})
    cross_family = len(families) >= 2
    notices = []
    if config_error:
        notices.append(config_error)
    for missing in missing_clis:
        notices.append("%s not found%s" % (missing, "; single-family this run" if not cross_family else ""))

    return {
        "current_host": current_host,
        "installed_clis": installed,
        "missing_clis": missing_clis,
        "prompt_needed": prompt_needed,
        "config_error": config_error,
        "notices": notices,
        "families": families,
        "cross_family": cross_family,
        "label": "cross-family" if cross_family else "single-family, framing diversity only",
        "timeout_seconds": cfg["timeout_seconds"],
        "seats": seats,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="calm-council dynamic seating helper")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_plan = sub.add_parser("plan", help="show seat plan and any first-run question")
    p_plan.add_argument("--current-host", choices=("claude", "agy"), required=True)

    p_cfg = sub.add_parser("configure", help="save a one-time first-run opt-in decision")
    p_cfg.add_argument("--situation", choices=("both_clis", "agy_partner"), required=True)
    p_cfg.add_argument("--enable", choices=("yes", "no"), required=True)

    p_inv = sub.add_parser("invoke", help="invoke one opted-in cross-host seat (prompt on stdin)")
    p_inv.add_argument("--host", choices=("claude", "agy"), required=True)
    p_inv.add_argument("--tier", choices=("heavy", "standard", "light"), default="standard")
    p_inv.add_argument("--model", default=None)
    p_inv.add_argument("--seat", default="")
    p_inv.add_argument("--timeout", type=int, default=None)

    args = parser.parse_args(argv)
    if args.cmd == "configure":
        cfg, err = save_decision(args.situation, args.enable == "yes")
        if err:
            sys.stdout.write(json.dumps({"status": "config_error", "error": err}, indent=2) + "\n")
            return 1
        sys.stdout.write(json.dumps(cfg, indent=2) + "\n")
        return 0

    cfg, config_error = load_config()
    if args.cmd == "plan":
        sys.stdout.write(json.dumps(plan_seating(cfg, args.current_host, config_error=config_error), indent=2) + "\n")
        return 0

    prompt = sys.stdin.read().strip()
    if not prompt:
        sys.stdout.write(json.dumps({"status": "error", "error": "empty prompt on stdin"}) + "\n")
        return 1
    out = invoke_seat(cfg, args.host, args.tier, prompt, seat=args.seat,
                      explicit_model=args.model, timeout=args.timeout, config_error=config_error)
    sys.stdout.write(json.dumps(out, indent=2) + "\n")
    return 0 if out["status"] == "ok" else 1


if __name__ == "__main__":
    sys.exit(main())
