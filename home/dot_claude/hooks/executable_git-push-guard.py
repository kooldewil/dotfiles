#!/usr/bin/env python3
"""PreToolUse hook (Bash): allow `git push` only for repos in ALLOWED_REPOS.

Replaces the blanket "Bash(git push:*)" deny rule (2026-12-07): a deny rule can't be
scoped to one repo, and allow rules never override a deny. This hook denies any push
whose repo it can't pin to an allowed one, so ambiguous commands fail closed.
Allowed pushes get no decision, so normal permission handling still applies.
"""
import json
import os
import re
import shlex
import subprocess
import sys

ALLOWED_REPOS = ["~/HomeRepo", "~/.local/share/chezmoi"]

GIT_OPTS_WITH_ARG = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path"}
# Commands that run their arguments as another command: a push inside them can't be resolved.
WRAPPERS = {"bash", "sh", "zsh", "eval", "env", "exec", "command", "sudo", "xargs", "nohup", "time"}
PUSH_RE = re.compile(r"\bgit\b[^;&|\n]*\bpush\b")
HEREDOC = re.compile(r"(<<-?\s*(['\"]?)(\w+)\2[^\n]*\n)[\s\S]*?^\s*\3\s*$", re.M)


def deny(reason):
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "deny",
        "permissionDecisionReason": reason}}))
    sys.exit(0)


def toplevel(path):
    try:
        out = subprocess.run(["git", "-C", path, "rev-parse", "--show-toplevel"],
                             capture_output=True, text=True, timeout=10)
        return os.path.realpath(out.stdout.strip()) if out.returncode == 0 else None
    except Exception:
        return None


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        return
    cmd = (data.get("tool_input") or {}).get("command") or ""
    # Heredoc bodies are data (commit messages etc.), not commands.
    cmd = HEREDOC.sub(lambda m: m.group(1), cmd)
    if not PUSH_RE.search(cmd):
        return
    cwd = data.get("cwd") or os.getcwd()
    allowed = {os.path.realpath(os.path.expanduser(p)) for p in ALLOWED_REPOS}

    pushes = []  # directories each push runs in
    here = cwd
    for seg in re.split(r"&&|\|\||;|\||\n", cmd):
        mentions_push = bool(PUSH_RE.search(seg))
        try:
            toks = shlex.split(seg)
        except ValueError:
            if mentions_push:  # e.g. the inside of bash -c '...; git push'
                deny("git push blocked: couldn't parse the command to tell which repo it targets.")
            continue
        if not toks:
            continue
        if toks[0] == "cd" and len(toks) >= 2:
            here = os.path.normpath(os.path.join(here, os.path.expanduser(toks[1])))
            continue
        if toks[0] in WRAPPERS and mentions_push:
            deny("git push blocked: couldn't tell which repo this push targets. "
                 "Run a plain `git push` from the repo (e.g. `cd ~/HomeRepo && git push`).")
        if toks[0] != "git":
            continue
        i, d = 1, here
        while i < len(toks) and toks[i].startswith("-"):
            if toks[i] == "-C" and i + 1 < len(toks):
                d = os.path.normpath(os.path.join(d, os.path.expanduser(toks[i + 1])))
            if toks[i] in GIT_OPTS_WITH_ARG:
                i += 1
            i += 1
        if i < len(toks) and toks[i] == "push":
            pushes.append(d)

    for d in pushes:
        top = toplevel(d)
        if top not in allowed:
            deny(f"git push is only allowed for {', '.join(ALLOWED_REPOS)}; "
                 f"this push targets {top or d}. Ask the user to push it themselves.")


if __name__ == "__main__":
    main()
