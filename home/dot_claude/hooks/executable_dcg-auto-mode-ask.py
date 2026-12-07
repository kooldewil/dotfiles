#!/usr/bin/env python3
"""PreToolUse hook (Bash|PowerShell|Monitor): in auto mode, turn a dcg "ask" into a deny.

Adapted from Drewtopia/dotfiles' dcg-unattended-ask.js (2026-12-07). In auto permission
mode a classifier, not a person, can approve a hook's "ask", so a dcg rule meant for a
human (pct stop, systemctl restart AdGuardHome) could run unseen. This re-runs dcg on the
same input and denies when dcg would ask.

Only auto mode: Drew keys on CLAUDE_CODE_SESSION_ATTENDED, but T3 Code (Agent SDK) sets
it to 0 even while Shaunak is watching, and there an ask reaches him as an approval, so
that rule would deny every approval. In the other modes an ask still prompts a person
(confirmed in T3, bypass mode, 2026-12-07) or is refused outright.
"""
import json
import os
import shutil
import subprocess
import sys

AUTO_MODES = {"auto"}


def dcg_command():
    """dcg writes its own absolute path into settings.json; a hook's PATH may lack it."""
    cfg = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude")
    try:
        with open(os.path.join(cfg, "settings.json")) as f:
            settings = json.load(f)
        for entry in settings.get("hooks", {}).get("PreToolUse", []):
            for hook in entry.get("hooks", []):
                cmd = hook.get("command", "")
                if os.path.basename(cmd) in ("dcg", "dcg.exe"):
                    return cmd
    except Exception:
        pass
    return shutil.which("dcg")


def deny(reason):
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "deny",
        "permissionDecisionReason": reason}}))
    sys.exit(0)


def main():
    raw = sys.stdin.read()
    try:
        data = json.loads(raw)
    except Exception:
        return
    if data.get("permission_mode") not in AUTO_MODES:
        return
    dcg = dcg_command()
    if not dcg:
        deny("dcg-auto-mode-ask: can't find dcg to check this command; denied because "
             "auto mode could approve it without a person.")
    try:
        res = subprocess.run([dcg], input=raw, capture_output=True, text=True, timeout=5)
    except Exception as e:
        deny(f"dcg-auto-mode-ask: dcg didn't run ({e}); denied in auto mode.")
    if res.returncode != 0:
        deny(f"dcg-auto-mode-ask: dcg exited {res.returncode}; denied in auto mode.")
    out = res.stdout.strip()
    if not out:
        return
    try:
        decision = json.loads(out).get("hookSpecificOutput", {})
    except Exception:
        deny("dcg-auto-mode-ask: dcg output wasn't JSON; denied in auto mode.")
    if decision.get("permissionDecision") == "ask":
        deny("dcg wants a person to approve this, and in auto mode nobody would see it, "
             "so it's denied. Run it from a session in another permission mode.\n\n"
             + decision.get("permissionDecisionReason", ""))


if __name__ == "__main__":
    main()
