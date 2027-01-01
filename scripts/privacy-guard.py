#!/usr/bin/env python3
"""privacy-guard — keep the person's private life out of public repos (specs 014, 016).

A global PreToolUse hook for both Claude Code (Bash) and Antigravity CLI `agy`
(run_command). When the command is a `git push` from a public GitHub repo, it
reads every commit that isn't on a remote yet (added lines and messages) and checks
them against a private term list. On a match it blocks the push in the host's
native contract (exit 2 + stderr on Claude Code; exit 0 + protojson deny on agy),
so the commit can be fixed first. Nothing is published.

It speaks to the model, never to the person. Clean pushes are silent (allow on agy).
With no term list (anyone else's machine) it does nothing. Private repos are skipped:
names belong there.

The term list is never in calm. One term per line, matched case-insensitively on word
edges; `#` starts a comment.
Default: ~/Projects/calm-private/privacy-terms.txt (override: CALM_PRIVACY_TERMS).

An optional skip list beside it (Spec 014 R10) names files that can't be reworded,
such as book titles in a catalogue: one `owner/repo glob` per line, `#` comments.
Added lines in matching files aren't checked; commit messages always are.
Default: ~/Projects/calm-private/privacy-skip.txt (override: CALM_PRIVACY_SKIP).

Any internal error fails open — a broken guard must not be what breaks a session —
except a confirmed match, which always blocks. Stdlib only (Article IX).
"""

import fnmatch
import json
import os
import re
import shlex
import subprocess
import sys

TERMS = os.environ.get("CALM_PRIVACY_TERMS", os.path.expanduser("~/Projects/calm-private/privacy-terms.txt"))
SKIP = os.environ.get("CALM_PRIVACY_SKIP", os.path.expanduser("~/Projects/calm-private/privacy-skip.txt"))
SEPARATORS = ";&|()\n"
PUSH = re.compile(r"(?:^|[\s;&|('\"])git\s(?:[^;&|]*\s)?push\b")


def is_agy_payload(payload):
    return isinstance(payload, dict) and ("toolCall" in payload or "hookEventName" in payload)


def extract_command(payload, is_agy):
    if is_agy:
        args = (payload.get("toolCall") or {}).get("args") or {}
        return args.get("CommandLine") or args.get("command") or ""
    return (payload.get("tool_input") or {}).get("command") or ""


def emit_allow(is_agy):
    if is_agy:
        sys.stdout.write(json.dumps({"decision": "allow"}) + "\n")
    return 0


def load_lines(path):
    try:
        with open(path, encoding="utf-8") as fh:
            lines = [l.split("#", 1)[0].strip() for l in fh]
    except OSError:
        return []
    return [t for t in lines if t]


def load_terms():
    return load_lines(os.environ.get("CALM_PRIVACY_TERMS", TERMS))


def skipped(path, glob):
    """Match segment by segment, so `*` never crosses `/` (R10)."""
    parts, pats = path.split("/"), glob.split("/")
    return len(parts) == len(pats) and all(fnmatch.fnmatchcase(p, g) for p, g in zip(parts, pats))


def load_skips(name):
    """Path globs to skip for this repo (`owner/repo`, case-insensitive)."""
    globs = []
    for line in load_lines(os.environ.get("CALM_PRIVACY_SKIP", SKIP)):
        parts = line.split(None, 1)
        if len(parts) == 2 and parts[0].lower() == (name or "").lower():
            globs.append(parts[1].strip())
    return globs


def pattern(term):
    left = r"\b" if term[0].isalnum() else ""
    right = r"\b" if term[-1].isalnum() else ""
    return re.compile(left + re.escape(term) + right, re.IGNORECASE)


def split(command):
    """Shell words, with separators (`&&`, `;`, newline, brackets) as words of their own."""
    lex = shlex.shlex(command.replace("\\\n", " "), posix=True, punctuation_chars=SEPARATORS)
    lex.whitespace, lex.whitespace_split, lex.commenters = " \t\r", True, ""
    try:
        return list(lex)
    except ValueError:  # a stray quote, as in a heredoc: read it line by line
        lines = command.split("\n")
        if len(lines) == 1:
            return command.split()
        return [w for line in lines for w in split(line) + ["\n"]]


def push_dirs(command, cwd):
    """Every folder a `git push` in this command runs in, following `cd` and `git -C`."""
    found, names, outer, here, before, words = [], {}, [], cwd, cwd, []

    def folder(base, word):
        word = re.sub(r"\$\{?(\w+)\}?", lambda m: names.get(m[1], os.environ.get(m[1], m[0])), word)
        path = os.path.normpath(os.path.join(base, os.path.expanduser(word)))
        return path if os.path.isdir(path) else base  # can't tell: stay where we were

    for w in split(command) + ["\n"]:
        if not w or w.strip(SEPARATORS):
            words.append(w)
            continue
        while words and words[0] in ("if", "then", "else", "do", "{", "!"):
            words.pop(0)
        while words and re.match(r"\w+=", words[0]):
            name, value = words.pop(0).split("=", 1)
            names[name] = value
        if words and words[0] in ("cd", "pushd", "popd"):
            to = next((a for a in words[1:] if a == "-" or not a.startswith("-")), "~")
            back = to == "-" or words[0] == "popd"
            here, before = (before if back else folder(here, to)), here
        elif "git" in words:
            at, rest = here, iter(words[words.index("git") + 1:])
            for a in rest:
                if a == "-C":
                    at = folder(at, next(rest, "."))
                elif a in ("-c", "--git-dir", "--work-tree", "--namespace"):
                    next(rest, None)
                elif not a.startswith("-"):
                    if a == "push":
                        found.append(at)
                    break
        for a in words:  # a command inside a command: bash -c "cd x && git push"
            if " " in a and PUSH.search(a):
                found += push_dirs(a, here)
        words = []
        for bracket in w:
            if bracket == "(":
                outer.append((here, before))
            elif bracket == ")" and outer:
                here, before = outer.pop()
    return list(dict.fromkeys(found)) or [cwd]


def git(repo, *args):
    return subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True, timeout=20)


def slug(repo):
    """`owner/repo` for a GitHub origin, else None."""
    url = git(repo, "remote", "get-url", "origin").stdout.strip()
    m = re.search(r"github\.com[:/]([^/]+)/([^/\s]+?)(?:\.git)?$", url)
    return "%s/%s" % m.groups() if m else None


def is_public(name):
    if not name:
        return False  # not a GitHub repo we can reason about
    try:
        out = subprocess.run(["gh", "api", "repos/" + name, "--jq", ".visibility"],
                             capture_output=True, text=True, timeout=10).stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        out = ""
    return out != "private"  # public, or unknown: check to be safe


def findings(repo, terms, skips=()):
    found = []
    commits = git(repo, "rev-list", "--branches", "--not", "--remotes").stdout.split()
    for c in commits:
        msg = git(repo, "log", "-1", "--format=%B", c).stdout
        diff = git(repo, "show", "--format=", "--unified=0", "--no-color", c).stdout
        current = "?"
        lines = [("message", l) for l in msg.splitlines()]
        for l in diff.splitlines():
            if l.startswith("+++ b/"):
                current = l[6:]
            elif l.startswith("+") and not l.startswith("+++"):
                if not any(skipped(current, g) for g in skips):
                    lines.append((current, l[1:]))
        for where, text in lines:
            for t, rx in terms:
                if rx.search(text):
                    found.append((c[:7], where, t, text.strip()[:80]))
    return found


def main():
    try:
        payload = json.load(sys.stdin)
    except ValueError:
        return 0
    if not isinstance(payload, dict):
        return 0

    is_agy = is_agy_payload(payload)
    command = extract_command(payload, is_agy)
    if not PUSH.search(command):
        return emit_allow(is_agy)
    raw = load_terms()
    if not raw:
        return emit_allow(is_agy)
    ws = payload.get("workspacePaths") or []
    base_cwd = payload.get("cwd") or (ws[0] if ws else os.getcwd())
    found = []
    for repo in push_dirs(command, base_cwd):
        name = slug(repo) if os.path.isdir(repo) else None
        if is_public(name):
            found += findings(repo, [(t, pattern(t)) for t in raw], load_skips(name))
    if not found:
        return emit_allow(is_agy)
    out = ["privacy-guard — this push would publish private words, so it was stopped. Fix the commit"
           " (amend or rewrite it) and push again:"]
    for c, where, term, text in found[:12]:
        out.append("  %s  %s  \"%s\"  in: %s" % (c, where, term, text))
    if len(found) > 12:
        out.append("  … and %d more" % (len(found) - 12))
    message = "\n".join(out)

    if is_agy:
        sys.stdout.write(json.dumps({"decision": "deny", "reason": message}) + "\n")
        return 0
    sys.stderr.write(message + "\n")
    return 2


if __name__ == "__main__":
    try:
        code = main()
    except Exception:
        code = 0
    sys.exit(code)
