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

# repo (toplevel) -> push URLs allowed for it. The github-* host aliases use per-repo
# deploy keys on the Mac mini (~/.ssh/config.local, 2026-12-07); the github.com form
# is what other machines use.
ALLOWED = {
    "~/HomeRepo": ["git@github-home-repo:kooldewil/home-repo.git",
                   "git@github.com:kooldewil/home-repo.git"],
    "~/.local/share/chezmoi": ["git@github-dotfiles:kooldewil/dotfiles.git",
                               "git@github.com:kooldewil/dotfiles.git"],
}
# Repos whose pushes still need the user's approval after passing every check.
# chezmoi holds this hook and the Claude settings, and a push reaches the MacBook
# on its next `chezmoi update`, so a person confirms each one (2026-12-07).
ASK = {"~/.local/share/chezmoi"}

TRIGGER = re.compile(r"\bgit\b[\s\S]*\bpush\b|send-pack|receive-pack|http-push", re.I)
# Shell expansion next to "push" could assemble "git" at run time: treat as a push.
EXPANSION_PUSH = re.compile(r"[$`][\s\S]*\bpush\b|\bpush\b[\s\S]*[$`]", re.I)
PATH = r"[~./A-Za-z0-9_-][A-Za-z0-9._/~-]*"
NAME = r"[A-Za-z0-9][A-Za-z0-9._/-]*"
SP = r"[ \t]"  # never \s: a newline is a command separator
STRICT = re.compile(
    rf"{SP}*(?:cd{SP}+(?P<cd>{PATH}){SP}*&&{SP}*)?"
    rf"git(?:{SP}+-C{SP}+(?P<C>{PATH}))?{SP}+push(?:{SP}+-u)?"
    rf"(?:{SP}+(?P<remote>{NAME})(?:{SP}+{NAME})*)?{SP}*"
)
# Repo config that can change where or how a push goes, beyond the URL check.
RISKY_CONFIG = (r"^(core\.(sshcommand|gitproxy)|remote\.origin\.(receivepack|uploadpack|proxy|vcs)"
                r"|include\.|includeif\.)")
# Keys that pick the push target: fine only when their value is `origin`.
TARGET_CONFIG = r"^(remote\.pushdefault|branch\..*\.(pushremote|remote))$"
# Git subcommands that send data to a remote; only the STRICT form may use them.
NETWORK_WRITE = {"push", "send-pack", "http-push", "receive-pack", "upload-pack", "remote-ext", "remote-fd"}
SEPARATORS = re.compile(r"&&|\|\||[;|&\n\r(){}`]|\$\(")
GIT_OPTS_WITH_ARG = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path", "--config-env"}
# Commands that take `git` as a plain name argument, and the flag before it: only that
# exact `<flag> git` pair is skipped; every other `git` word is still checked.
# ssh-keygen -n git (signature namespace), security -a git (Keychain account),
# gitleaks git (its scan-a-repo subcommand).
NAMESPACE_ARG_COMMANDS = {"ssh-keygen": "-n", "security": "-a", "gitleaks": "gitleaks"}


def normalized(cmd):
    """Drop quotes and backslashes so g'i't p\\ush still reads as git push."""
    return re.sub(r"['\"\\]", "", cmd)


def builtins():
    out = git("--list-cmds=main,nohelpers") or ""
    return set(out.split()) - NETWORK_WRITE


def unsafe_git_use(cmd):
    """Reason string if any command in cmd is a git call we can't vouch for, else None.

    Allowlist: every git invocation must use a literal built-in subcommand that doesn't
    write to a remote, with no -c / --config-env. Aliases, variables, assembled words and
    command names built from expansions are refused.
    """
    known = None
    for seg in SEPARATORS.split(normalized(cmd)):
        toks = seg.split()
        while toks and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*=\S*", toks[0]):
            if toks[0].startswith("GIT_"):
                return "GIT_* environment overrides aren't allowed on a command line"
            toks = toks[1:]
        if not toks:
            continue
        # No check on command names built from variables ($X): it blocked ordinary
        # commands (segments split inside quoted regexes), and since 2026-12-07 the
        # hard boundary is the Mac mini's per-repo deploy keys, not this hook.
        # Every `git` word counts, not only the command position, so wrappers such as
        # `bash -c "git ..."`, `find -exec git` or `sudo -u x git` are still checked.
        # Exceptions: NAMESPACE_ARG_COMMANDS, where `git` is only a name argument.
        name_flag = NAMESPACE_ARG_COMMANDS.get(toks[0].rsplit("/", 1)[-1])
        for i, t in enumerate(toks):
            if t.rsplit("/", 1)[-1] != "git":
                continue
            if name_flag and i > 0 and toks[i - 1] == name_flag:
                continue
            if toks[i + 1:] in (["--version"], ["--help"]):
                continue
            j = i + 1
            while j < len(toks) and toks[j].startswith("-"):
                if toks[j] in ("-c", "--config-env") or toks[j].startswith(("-c", "--config-env=")):
                    return "git -c / --config-env overrides aren't allowed"
                j += 2 if toks[j] in GIT_OPTS_WITH_ARG else 1
            if j >= len(toks):
                return "git without a plain subcommand (e.g. one built with $(...)) can't be checked"
            sub = toks[j]
            if known is None:
                known = builtins()
                if not known:
                    return "couldn't list git's built-in commands"
            if sub not in known:
                return f"`git {sub}` isn't a plain built-in git command (aliases and variables are refused)"
    return None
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
    cwd = data.get("cwd") or os.getcwd()
    m = STRICT.fullmatch(cmd)
    if not m:
        problem = unsafe_git_use(cmd)
        if problem:
            deny(f"git command blocked: {problem}.")
        if TRIGGER.search(normalized(cmd)) or EXPANSION_PUSH.search(cmd):
            deny("git push blocked: the command isn't a plain push in the allowed form.")
        return
    if "\n" in cmd or "\r" in cmd:
        deny("git push blocked: a push command must be a single line.")
    if not m:
        deny("git push blocked: the command isn't a plain push in the allowed form.")
    if m.group("remote") and m.group("remote") != "origin":
        deny("git push blocked: only the `origin` remote may be pushed to.")

    d = cwd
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
    urls = (git("-C", top, "remote", "get-url", "--push", "--all", "origin") or "").splitlines()
    if len(urls) != 1 or urls[0] not in pinned[top]:
        deny(f"git push blocked: origin's push URLs are {urls}, expected one of {pinned[top]}.")
    risky = git("-C", top, "config", "--get-regexp", RISKY_CONFIG)
    if risky:
        deny(f"git push blocked: {top} has config that can redirect a push: {risky.split()[0]}.")
    for line in (git("-C", top, "config", "--get-regexp", TARGET_CONFIG) or "").splitlines():
        key, _, val = line.partition(" ")
        if val.strip() != "origin":
            deny(f"git push blocked: {key} points at {val.strip()!r}, not origin.")
    if top in {os.path.realpath(os.path.expanduser(p)) for p in ASK}:
        # In auto mode a classifier, not a person, can approve an ask (2026-12-07).
        if data.get("permission_mode") == "auto":
            deny(f"git push blocked: pushes to {urls[0]} need your approval, and in auto "
                 "mode nobody would see the prompt.")
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "ask",
            "permissionDecisionReason": f"Push to {urls[0]}: this repo holds the Claude hooks "
                                        "and settings, so each push needs your approval."}}))


if __name__ == "__main__":
    main()
