#!/usr/bin/env python3
"""sync.py — deterministic calm-sync engine (Spec 009).

Stdlib + `git -C` only (Article IX, Spec 009 R13).
Defaults to read-only `--dry-run`; writes to the adopter working tree only when
explicitly invoked with `--apply`, and never commits, pushes, or opens a PR (R4).
"""

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys

MARKER_RE = re.compile(r"calm-sync\s*:\s*ours", re.I)
MANIFEST_REL = os.path.join("docs", "inherited-surface.md")
ADOPTING_REL = "ADOPTING.md"
# Thin host alias for AGENTS.md (Spec 016); mentioned in ADOPTING.md as an adopter file.
HOST_ALIAS_PATHS = {"CLAUDE.md"}

MD_LINK_RE = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
# Matches repo-relative paths like CONSTITUTION.md, tokens.css, docs/specs/007-cli-conventions.md
PATH_TOKEN_RE = re.compile(
    r"(?:https?://github\.com/therealshakil/calm/(?:blob|tree)/[^/\s)#]+/"
    r"|~/\.local/share/calm/live/"
    r"|\.\./calm/"
    r"|(?<![A-Za-z0-9_./-]))"
    r"((?:docs/[A-Za-z0-9_./-]*[A-Za-z0-9_-]|[A-Z][A-Z0-9_-]*\.md|[a-z][a-z0-9_-]*\.(?:css|md)))"
    r"(?=$|[\s`)\],;:#]|\.(?:\s|$))"
)
OUR_OWN_HEADING_RE = re.compile(r"^#{1,6}\s+our\s+own\b", re.I)
ANY_HEADING_RE = re.compile(r"^#{1,6}\s+")


def run_git(repo_dir, *args):
    """Run `git -C <repo_dir> <args>` and return (returncode, stdout, stderr)."""
    try:
        proc = subprocess.run(
            ["git", "-C", repo_dir, *args],
            capture_output=True,
            text=True,
            timeout=30,
        )
        return proc.returncode, proc.stdout, proc.stderr
    except (OSError, subprocess.TimeoutExpired) as exc:
        return 1, "", str(exc)


def git_blob_sha(data):
    """Compute the standard git blob SHA-1 hash for raw bytes."""
    header = ("blob %d\0" % len(data)).encode("utf-8")
    return hashlib.sha1(header + data).hexdigest()


def is_git_repo(path):
    rc, out, _ = run_git(path, "rev-parse", "--is-inside-work-tree")
    return rc == 0 and out.strip() == "true"


def resolve_upstream(explicit=None):
    """Resolve upstream calm directory: explicit -> env -> live worktree -> skill repo root."""
    candidates = []
    if explicit:
        candidates.append(os.path.abspath(os.path.expanduser(explicit)))
    else:
        env_dir = os.environ.get("CALM_UPSTREAM")
        if env_dir:
            candidates.append(os.path.abspath(os.path.expanduser(env_dir)))
        candidates.append(os.path.expanduser("~/.local/share/calm/live"))
        skill_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
        candidates.append(skill_root)

    for cand in candidates:
        manifest = os.path.join(cand, MANIFEST_REL)
        if os.path.isfile(manifest) and is_git_repo(cand):
            return cand, None

    if explicit:
        return None, "upstream not readable or missing %s: %s" % (MANIFEST_REL, explicit)
    return None, "could not locate an upstream calm checkout with %s" % MANIFEST_REL


def parse_manifest(upstream_dir):
    """Parse `docs/inherited-surface.md` Markdown table into [{path, role, note}]."""
    manifest_path = os.path.join(upstream_dir, MANIFEST_REL)
    try:
        with open(manifest_path, encoding="utf-8") as fh:
            lines = fh.readlines()
    except OSError as exc:
        return None, "cannot read %s: %s" % (manifest_path, exc)

    entries = []
    in_table = False
    for raw in lines:
        line = raw.strip()
        if not line.startswith("|"):
            if in_table:
                break
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) < 3:
            continue
        if not in_table:
            if [c.lower() for c in cells[:3]] == ["path", "role", "note"]:
                in_table = True
            continue
        if all(set(c) <= {"-", ":", " "} for c in cells[:3]):
            continue
        path = cells[0].strip("`").strip()
        role = cells[1].strip("`").strip().lower()
        note = cells[2].strip()
        if not path or role not in ("link", "copy", "kit"):
            return None, "invalid manifest row in %s: %s" % (MANIFEST_REL, line)
        entries.append({"path": path, "role": role, "note": note})

    if not entries:
        return None, "no surface entries found in %s" % MANIFEST_REL
    return entries, None


def _extract_adopting_paths(upstream_dir, adopting_text):
    """Extract upstream repo paths referenced in ADOPTING.md (filtered to real upstream files)."""
    found = set()
    for match in MD_LINK_RE.finditer(adopting_text):
        target = match.group(1).split("#", 1)[0].strip()
        if not target or target.startswith(("http://", "https://", "mailto:")):
            continue
        norm = target[2:] if target.startswith("./") else target
        if os.path.isfile(os.path.join(upstream_dir, norm)):
            found.add(norm)
    for match in PATH_TOKEN_RE.finditer(adopting_text):
        norm = match.group(1).strip()
        if os.path.isfile(os.path.join(upstream_dir, norm)):
            found.add(norm)
    return found


def check_upstream(upstream_dir):
    """Verify ADOPTING.md agrees with docs/inherited-surface.md (R12, upstream-only)."""
    entries, err = parse_manifest(upstream_dir)
    if err:
        return {"status": "error", "error": err}

    adopting_path = os.path.join(upstream_dir, ADOPTING_REL)
    try:
        with open(adopting_path, encoding="utf-8") as fh:
            adopting_text = fh.read()
    except OSError as exc:
        return {"status": "error", "error": "cannot read %s: %s" % (adopting_path, exc)}

    kit_paths = {e["path"] for e in entries if e["role"] == "kit"}
    surface_paths = {e["path"] for e in entries if e["role"] in ("link", "copy")}
    missing_on_disk = sorted(
        e["path"] for e in entries if not os.path.isfile(os.path.join(upstream_dir, e["path"]))
    )

    adopting_paths = _extract_adopting_paths(upstream_dir, adopting_text) - kit_paths - HOST_ALIAS_PATHS
    missing_from_manifest = sorted(adopting_paths - surface_paths)
    missing_from_adopting = sorted(surface_paths - adopting_paths)

    clean = not (missing_on_disk or missing_from_manifest or missing_from_adopting)
    return {
        "status": "in_step" if clean else "drift",
        "upstream": upstream_dir,
        "missing_on_disk": missing_on_disk,
        "missing_from_manifest": missing_from_manifest,
        "missing_from_adopting": missing_from_adopting,
    }


def get_dirty_files(adopter_dir):
    """Return (is_repo, set_of_dirty_rel_paths) for modified or untracked files in adopter_dir."""
    if not is_git_repo(adopter_dir):
        return False, set()
    rc, out, _ = run_git(adopter_dir, "status", "--porcelain", "--untracked-files=all")
    if rc != 0:
        return False, set()
    dirty = set()
    for line in out.splitlines():
        if len(line) < 4:
            continue
        path_part = line[3:].strip()
        if " -> " in path_part:
            for part in path_part.split(" -> "):
                dirty.add(part.strip().strip('"'))
        else:
            dirty.add(path_part.strip('"'))
    return True, dirty


def _is_agents_redirect(text):
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    return lines == ["@AGENTS.md"]


def _has_calm_reference(text):
    return bool(re.search(r"therealshakil/calm|calm-live|CONSTITUTION\.md|calm-language\.md", text))


def find_pointer_file(adopter_dir):
    """Locate adopter's pointer (`AGENTS.md`, or legacy `CLAUDE.md`) and report unreadable pointers."""
    agents_path = os.path.join(adopter_dir, "AGENTS.md")
    claude_path = os.path.join(adopter_dir, "CLAUDE.md")
    unreadable = []

    agents_text = None
    if os.path.isfile(agents_path) or os.path.islink(agents_path):
        try:
            with open(agents_path, encoding="utf-8") as fh:
                agents_text = fh.read()
        except (OSError, UnicodeDecodeError) as exc:
            unreadable.append({"kind": "pointer_unreadable", "file": "AGENTS.md", "reason": str(exc)})

    claude_text = None
    if os.path.isfile(claude_path) or os.path.islink(claude_path):
        try:
            with open(claude_path, encoding="utf-8") as fh:
                claude_text = fh.read()
        except (OSError, UnicodeDecodeError) as exc:
            unreadable.append({"kind": "pointer_unreadable", "file": "CLAUDE.md", "reason": str(exc)})

    if agents_text is not None:
        if _has_calm_reference(agents_text) or claude_text is None or _is_agents_redirect(claude_text):
            return "AGENTS.md", agents_text, unreadable
    if claude_text is not None and not _is_agents_redirect(claude_text):
        return "CLAUDE.md", claude_text, unreadable
    if agents_text is not None:
        return "AGENTS.md", agents_text, unreadable
    return None, None, unreadable


def extract_pointer_paths(pointer_text):
    """Extract candidate upstream path tokens from pointer text, skipping `## Our own` sections."""
    paths = []
    seen = set()
    in_our_own = False
    for line in pointer_text.splitlines():
        if ANY_HEADING_RE.match(line):
            in_our_own = bool(OUR_OWN_HEADING_RE.match(line))
            continue
        if in_our_own:
            continue
        for match in PATH_TOKEN_RE.finditer(line):
            token = match.group(1).strip()
            if token and token not in seen:
                seen.add(token)
                paths.append(token)
    return paths


def _commit_summary(upstream_dir, commit_sha):
    rc, out, _ = run_git(upstream_dir, "show", "-s", "--format=%h %s", commit_sha)
    return out.strip() if rc == 0 else commit_sha[:7]


def trace_upstream_path(upstream_dir, rel_path, manifest_link_paths):
    """Check whether rel_path exists in upstream HEAD, was renamed/moved, removed, or never existed."""
    if os.path.isfile(os.path.join(upstream_dir, rel_path)):
        return {"state": "ok"}

    rc, last_out, _ = run_git(upstream_dir, "log", "-n", "1", "--format=%H", "--", rel_path)
    if rc != 0 or not last_out.strip():
        return {"state": "unknown"}

    cur = rel_path
    hops = []
    seen = {cur}
    for _ in range(10):
        rc, c_out, _ = run_git(upstream_dir, "log", "-n", "1", "--format=%H", "--", cur)
        if rc != 0 or not c_out.strip():
            break
        commit = c_out.strip()
        rc, diff_out, _ = run_git(
            upstream_dir, "diff-tree", "--no-commit-id", "-r", "-M", "--name-status", commit
        )
        renamed_to = None
        if rc == 0:
            for dline in diff_out.splitlines():
                parts = dline.split("\t")
                if len(parts) >= 3 and parts[0].startswith("R") and parts[1] == cur:
                    renamed_to = parts[2]
                    break
        if renamed_to:
            hops.append({"commit": commit, "summary": _commit_summary(upstream_dir, commit), "from": cur, "to": renamed_to})
            if renamed_to in seen:
                return {"state": "ambiguous", "from": rel_path, "reason": "cyclic rename history"}
            seen.add(renamed_to)
            cur = renamed_to
            if os.path.isfile(os.path.join(upstream_dir, cur)):
                return {"state": "renamed", "from": rel_path, "to": cur, "commits": hops}
            continue

        # Fallback: check --follow on current manifest link paths
        candidates = []
        for mpath in manifest_link_paths:
            if not os.path.isfile(os.path.join(upstream_dir, mpath)):
                continue
            frc, fout, _ = run_git(upstream_dir, "log", "--follow", "-M", "--format=COMMIT:%H", "--name-status", "--", mpath)
            if frc != 0:
                continue
            cur_commit = None
            for fline in fout.splitlines():
                if fline.startswith("COMMIT:"):
                    cur_commit = fline[7:].strip()
                    continue
                parts = fline.split("\t")
                if len(parts) >= 3 and parts[0].startswith("R") and parts[1] == cur:
                    candidates.append((mpath, cur_commit))
                    break
        if len(candidates) == 1:
            dest, csha = candidates[0]
            if csha:
                hops.append({"commit": csha, "summary": _commit_summary(upstream_dir, csha), "from": cur, "to": dest})
            return {"state": "renamed", "from": rel_path, "to": dest, "commits": hops}
        if len(candidates) > 1:
            return {
                "state": "ambiguous",
                "from": rel_path,
                "candidates": [c[0] for c in candidates],
                "reason": "multiple upstream files trace back to %s" % cur,
            }

        return {
            "state": "removed",
            "from": rel_path,
            "commits": hops + [{"commit": commit, "summary": _commit_summary(upstream_dir, commit)}],
        }

    return {"state": "ambiguous", "from": rel_path, "reason": "exceeded rename hop limit"}


def rewrite_pointer_text(pointer_text, renames):
    """Apply path renames outside `## Our own` sections. Returns (new_text, line_changes)."""
    if not renames:
        return pointer_text, []

    patterns = [
        (
            old,
            new,
            re.compile(
                r"(?P<prefix>^|[\s`(\[/]|->\s)"
                + re.escape(old)
                + r"(?P<suffix>$|[\s`)\],;:#]|\.(?:\s|$))"
            ),
        )
        for old, new in renames.items()
    ]

    out_lines = []
    changes = []
    in_our_own = False
    for idx, line in enumerate(pointer_text.splitlines(keepends=True), start=1):
        stripped = line.rstrip("\r\n")
        if ANY_HEADING_RE.match(stripped):
            in_our_own = bool(OUR_OWN_HEADING_RE.match(stripped))
            out_lines.append(line)
            continue
        if in_our_own:
            out_lines.append(line)
            continue
        updated = line
        for _old, new, pat in patterns:
            updated = pat.sub(lambda m: m.group("prefix") + new + m.group("suffix"), updated)
        if updated != line:
            changes.append({"line": idx, "before": stripped, "after": updated.rstrip("\r\n")})
        out_lines.append(updated)

    return "".join(out_lines), changes


def _upstream_blob_history(upstream_dir, rel_path):
    """Map every historical git blob SHA of rel_path on HEAD to its introducing commit SHA."""
    rc, out, _ = run_git(upstream_dir, "log", "--format=COMMIT:%H", "--raw", "--no-abbrev", "--", rel_path)
    if rc != 0:
        return {}
    blobs = {}
    cur_commit = None
    for line in out.splitlines():
        if line.startswith("COMMIT:"):
            cur_commit = line[7:].strip()
            continue
        if line.startswith(":") and "\t" in line and cur_commit:
            meta, _path = line.split("\t", 1)
            parts = meta.split()
            if len(parts) >= 4:
                new_sha = parts[3]
                if new_sha != "0" * 40 and new_sha not in blobs:
                    blobs[new_sha] = cur_commit
    return blobs


def _find_adopter_copies(adopter_dir, rel_path, upstream_blobs):
    """Find root copy at <adopter>/<rel_path> or nested calm copies with the same basename."""
    found = []
    root_candidate = os.path.join(adopter_dir, rel_path)
    if os.path.isfile(root_candidate):
        found.append(rel_path)

    basename = os.path.basename(rel_path)
    if is_git_repo(adopter_dir):
        rc, out, _ = run_git(adopter_dir, "ls-files", "--", basename, "*/" + basename)
        if rc == 0:
            for item in out.splitlines():
                item = item.strip()
                if not item or item in found:
                    continue
                full = os.path.join(adopter_dir, item)
                if not os.path.isfile(full):
                    continue
                try:
                    raw = open(full, "rb").read()
                except OSError:
                    continue
                text = raw.decode("utf-8", errors="replace")
                if git_blob_sha(raw) in upstream_blobs or MARKER_RE.search(text) or "--calm-" in text:
                    found.append(item)
    return found


def _commits_since(upstream_dir, from_commit, rel_path):
    rc, out, _ = run_git(upstream_dir, "log", "--format=%H\t%h %s", "%s..HEAD" % from_commit, "--", rel_path)
    if rc != 0:
        return []
    commits = []
    for line in out.splitlines():
        if "\t" in line:
            sha, summary = line.split("\t", 1)
            commits.append({"commit": sha, "summary": summary})
    return commits


def check_adopter(adopter_dir, upstream_dir, apply_changes=False):
    """Compare adopter's existing links and copied files against upstream manifest."""
    adopter_dir = os.path.abspath(os.path.expanduser(adopter_dir))
    if not os.path.isdir(adopter_dir):
        return {"status": "error", "error": "adopter directory not found: %s" % adopter_dir}

    entries, err = parse_manifest(upstream_dir)
    if err:
        return {"status": "error", "error": err}

    rc, head_out, _ = run_git(upstream_dir, "rev-parse", "--short", "HEAD")
    upstream_rev = head_out.strip() if rc == 0 else "unknown"

    manifest_link_paths = [e["path"] for e in entries if e["role"] == "link"]
    manifest_copy_paths = [e["path"] for e in entries if e["role"] == "copy"]

    is_repo, dirty_files = get_dirty_files(adopter_dir)
    pointer_rel, pointer_text, pointer_errors = find_pointer_file(adopter_dir)

    proposed_links = []
    proposed_copies = []
    unsafe = list(pointer_errors)
    exempt = []
    applied = []

    # 1. Link drift on existing pointer paths (Option A: never flag unlinked manifest files)
    if pointer_rel and pointer_text is not None:
        pointer_full = os.path.join(adopter_dir, pointer_rel)
        pointer_is_link = os.path.islink(pointer_full)
        pointer_dirty = (not is_repo) or (pointer_rel in dirty_files)
        renames_to_apply = {}
        for token in extract_pointer_paths(pointer_text):
            traced = trace_upstream_path(upstream_dir, token, manifest_link_paths)
            state = traced["state"]
            if state in ("ok", "unknown"):
                continue
            if state == "renamed":
                if pointer_is_link or pointer_dirty:
                    if pointer_is_link:
                        reason = "%s is a symlink; never write through a symlink" % pointer_rel
                    elif not is_repo:
                        reason = "adopter is not a git repo"
                    else:
                        reason = "uncommitted local edits in %s" % pointer_rel
                    unsafe.append({
                        "kind": "link_rename_blocked",
                        "file": pointer_rel,
                        "from": traced["from"],
                        "to": traced["to"],
                        "reason": reason,
                        "commits": traced.get("commits", []),
                    })
                else:
                    renames_to_apply[traced["from"]] = traced["to"]
                    proposed_links.append({
                        "file": pointer_rel,
                        "from": traced["from"],
                        "to": traced["to"],
                        "commits": traced.get("commits", []),
                    })
            elif state == "removed":
                unsafe.append({
                    "kind": "link_removed",
                    "file": pointer_rel,
                    "path": traced["from"],
                    "reason": "upstream file was removed",
                    "commits": traced.get("commits", []),
                })
            elif state == "ambiguous":
                unsafe.append({
                    "kind": "link_ambiguous",
                    "file": pointer_rel,
                    "path": traced["from"],
                    "reason": traced.get("reason", "ambiguous rename"),
                    "candidates": traced.get("candidates", []),
                })

        if renames_to_apply:
            new_pointer_text, line_changes = rewrite_pointer_text(pointer_text, renames_to_apply)
            if not line_changes:
                for item in proposed_links:
                    unsafe.append({
                        "kind": "link_rewrite_failed",
                        "file": pointer_rel,
                        "from": item["from"],
                        "to": item["to"],
                        "reason": "could not safely locate link text to rewrite",
                    })
                proposed_links = []
            else:
                for item in proposed_links:
                    item["changes"] = [c for c in line_changes if item["from"] in c["before"]]
                if apply_changes and not os.path.islink(pointer_full):
                    with open(pointer_full, "w", encoding="utf-8") as fh:
                        fh.write(new_pointer_text)
                    applied.append({"kind": "pointer_links", "file": pointer_rel, "changes": line_changes})

    # 2. Copy drift on present manifest copy files
    for copy_rel in manifest_copy_paths:
        upstream_file = os.path.join(upstream_dir, copy_rel)
        if not os.path.isfile(upstream_file):
            continue
        with open(upstream_file, "rb") as fh:
            upstream_bytes = fh.read()
        upstream_sha = git_blob_sha(upstream_bytes)
        upstream_blobs = _upstream_blob_history(upstream_dir, copy_rel)
        upstream_blobs[upstream_sha] = "HEAD"

        for local_rel in _find_adopter_copies(adopter_dir, copy_rel, upstream_blobs):
            local_full = os.path.join(adopter_dir, local_rel)
            if os.path.islink(local_full):
                try:
                    with open(local_full, "rb") as fh:
                        if git_blob_sha(fh.read()) == upstream_sha:
                            exempt.append({"file": local_rel, "upstream_path": copy_rel, "reason": "symlink"})
                            continue
                except OSError:
                    pass
                unsafe.append({
                    "kind": "copy_symlink",
                    "file": local_rel,
                    "upstream_path": copy_rel,
                    "reason": "%s is a symlink; never write through a symlink" % local_rel,
                })
                continue

            try:
                with open(local_full, "rb") as fh:
                    local_bytes = fh.read()
            except OSError as exc:
                unsafe.append({"kind": "copy_unreadable", "file": local_rel, "reason": str(exc)})
                continue

            local_text = local_bytes.decode("utf-8", errors="replace")
            if MARKER_RE.search(local_text):
                exempt.append({"file": local_rel, "upstream_path": copy_rel, "reason": "calm-sync: ours"})
                continue

            local_sha = git_blob_sha(local_bytes)
            if local_sha == upstream_sha:
                continue

            if not is_repo or local_rel in dirty_files:
                reason = "adopter is not a git repo" if not is_repo else "uncommitted local edits in %s" % local_rel
                unsafe.append({"kind": "copy_dirty", "file": local_rel, "upstream_path": copy_rel, "reason": reason})
                continue

            matched_commit = upstream_blobs.get(local_sha)
            if not matched_commit:
                unsafe.append({
                    "kind": "copy_local_edits",
                    "file": local_rel,
                    "upstream_path": copy_rel,
                    "reason": "local content does not match any upstream revision (unmarked hand-edit)",
                })
                continue

            commits = _commits_since(upstream_dir, matched_commit, copy_rel)
            proposed_copies.append({
                "file": local_rel,
                "upstream_path": copy_rel,
                "matched_commit": matched_commit[:7],
                "commits": commits,
            })
            if apply_changes:
                with open(local_full, "wb") as fh:
                    fh.write(upstream_bytes)
                applied.append({"kind": "copy_refresh", "file": local_rel, "upstream_path": copy_rel})

    has_changes = bool(proposed_links or proposed_copies or unsafe)
    if not has_changes:
        status = "in_step"
    elif apply_changes and applied and not unsafe:
        status = "applied"
    elif apply_changes and applied and unsafe:
        status = "partial"
    else:
        status = "drift"

    return {
        "status": status,
        "mode": "apply" if apply_changes else "dry-run",
        "adopter": adopter_dir,
        "upstream": upstream_dir,
        "upstream_rev": upstream_rev,
        "pointer_file": pointer_rel,
        "proposed_links": proposed_links,
        "proposed_copies": proposed_copies,
        "unsafe": unsafe,
        "exempt": exempt,
        "applied": applied,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="calm-sync deterministic checker (Spec 009)")
    parser.add_argument("--adopter", default=os.getcwd(), help="Adopter repository directory (default: cwd)")
    parser.add_argument("--upstream", default=None, help="Upstream calm repository directory")
    parser.add_argument("--apply", action="store_true", help="Write safe reconciliations to working tree (default: dry-run)")
    parser.add_argument("--check-upstream", action="store_true", help="Upstream-only check: verify ADOPTING.md vs manifest (R12)")
    args = parser.parse_args(argv)

    upstream_dir, err = resolve_upstream(args.upstream)
    if err:
        sys.stdout.write(json.dumps({"status": "error", "error": err}, indent=2) + "\n")
        return 1

    if args.check_upstream:
        res = check_upstream(upstream_dir)
    else:
        res = check_adopter(args.adopter, upstream_dir, apply_changes=args.apply)

    sys.stdout.write(json.dumps(res, indent=2) + "\n")
    return 1 if res.get("status") == "error" else 0


if __name__ == "__main__":
    sys.exit(main())
