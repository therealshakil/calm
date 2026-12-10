#!/usr/bin/env python3
"""sync-ghostty-theme — dual-host PostToolUse helper (spec 016).

When a file under `assets/terminal/ghostty/` is written or edited under either
Claude Code or Antigravity CLI `agy`, copies it into `~/.config/ghostty/themes/`.
Replaces the prior Claude-only `jq` shell hook. Stdlib only (Article IX); fails
open on any error.
"""

import json
import os
import shutil
import sys


def is_agy_payload(payload):
    return isinstance(payload, dict) and ("toolCall" in payload or "hookEventName" in payload)


def extract_path(payload, is_agy):
    if is_agy:
        args = (payload.get("toolCall") or {}).get("args") or {}
        return args.get("Path") or args.get("path") or args.get("file_path") or ""
    tool_input = payload.get("tool_input") or {}
    tool_response = payload.get("tool_response") or {}
    return tool_response.get("filePath") or tool_input.get("file_path") or ""


def emit_clean(is_agy):
    if is_agy:
        sys.stdout.write("{}\n")
    return 0


def main():
    try:
        payload = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        return 0
    if not isinstance(payload, dict):
        return 0

    is_agy = is_agy_payload(payload)
    if is_agy and payload.get("error"):
        return emit_clean(is_agy)

    path = extract_path(payload, is_agy)
    if not path:
        return emit_clean(is_agy)

    norm = path.replace("\\", "/")
    if "/assets/terminal/ghostty/" not in norm or not os.path.isfile(path):
        return emit_clean(is_agy)

    dest_dir = os.environ.get(
        "CALM_GHOSTTY_THEMES_DIR",
        os.path.expanduser("~/.config/ghostty/themes"),
    )
    os.makedirs(dest_dir, exist_ok=True)
    name = os.path.basename(path)
    shutil.copyfile(path, os.path.join(dest_dir, name))

    if is_agy:
        sys.stdout.write("{}\n")
    else:
        sys.stdout.write(json.dumps({"systemMessage": "calm: synced %s into Ghostty" % name}) + "\n")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        sys.exit(0)
