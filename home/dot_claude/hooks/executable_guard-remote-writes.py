#!/usr/bin/env python3
"""PreToolUse hook (Bash): allow `git push` only in one strict form, to pinned remotes.

Replaces the blanket "Bash(git push:*)" deny rule (2026-12-07): a deny rule can't be
scoped to one repo, and allow rules never override a deny.

Allowlist, not denylist: any command whose text could involve a push (git ... push
anywhere, send-pack, http-push) is denied unless the WHOLE command is exactly
    [cd <path> &&] git [-C <path>] push [-u] [origin [<branch>...]]
with no shell metacharacters, quotes, variables, env prefixes or git options, the repo
resolves to an ALLOWED key, its only remote is `origin`, and origin's push URL (after
insteadOf rewriting) equals the pinned URL. Everything else fails closed.

Consequence: commands that merely mention a push (a commit message, a grep) are denied
too. Write commit messages to a file and use `git commit -F <file>`.

This is a guardrail for an agent, not a sandbox: anything with shell access can still
edit local files. The hard boundary would be server-side (scoped deploy keys).
"""
import json
import os
import re
import subprocess
import sys

# repo (toplevel) -> the only push URL allowed for it
ALLOWED = {
    "~/HomeRepo": "git@github.com:kooldewil/home-repo.git",
    "~/.local/share/chezmoi": "git@github.com:kooldewil/dotfiles.git",
}

TRIGGER = re.compile(r"\bgit\b[\s\S]*\bpush\b|send-pack|receive-pack|http-push", re.I)
PATH = r"[~./A-Za-z0-9_-][A-Za-z0-9._/~-]*"
NAME = r"[A-Za-z0-9][A-Za-z0-9._/-]*"
STRICT = re.compile(
    rf"\s*(?:cd\s+(?P<cd>{PATH})\s*&&\s*)?"
    rf"git(?:\s+-C\s+(?P<C>{PATH}))?\s+push(?:\s+-u)?"
    rf"(?:\s+(?P<remote>{NAME})(?:\s+{NAME})*)?\s*"
)
HELP = ("Allowed form: `[cd <repo> &&] git [-C <repo>] push [-u] [origin [<branch>]]` "
        "for " + ", ".join(ALLOWED) + ". If the command only mentions a push (e.g. a commit "
        "message), write the text to a file and use `git commit -F <file>`.")


def deny(reason):
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "deny",
        "permissionDecisionReason": f"{reason} {HELP}"}}))
    sys.exit(0)


def git(*args):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    try:
        r = subprocess.run(["git", *args], capture_output=True, text=True, timeout=10, env=env)
        return r.stdout.strip() if r.returncode == 0 else None
    except Exception:
        return None


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        return
    cmd = (data.get("tool_input") or {}).get("command") or ""
    if not TRIGGER.search(cmd):
        return
    m = STRICT.fullmatch(cmd)
    if not m:
        deny("git push blocked: the command isn't a plain push in the allowed form.")
    if m.group("remote") and m.group("remote") != "origin":
        deny("git push blocked: only the `origin` remote may be pushed to.")

    d = data.get("cwd") or os.getcwd()
    for p in (m.group("cd"), m.group("C")):
        if p:
            d = os.path.join(d, os.path.expanduser(p))
    top = git("-C", os.path.normpath(d), "rev-parse", "--show-toplevel")
    top = os.path.realpath(top) if top else None
    pinned = {os.path.realpath(os.path.expanduser(k)): v for k, v in ALLOWED.items()}
    if top not in pinned:
        deny(f"git push blocked: {top or d} is not an allowed repo.")
    if (git("-C", top, "remote") or "").split() != ["origin"]:
        deny(f"git push blocked: {top} must have exactly one remote, `origin`.")
    url = git("-C", top, "remote", "get-url", "--push", "origin")
    if url != pinned[top]:
        deny(f"git push blocked: origin's push URL is {url}, expected {pinned[top]}.")


if __name__ == "__main__":
    main()
