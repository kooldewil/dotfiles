#!/usr/bin/env bash
# Runs dcg with this repo's config and custom packs (home/dot_config/dcg) on each command
# in fixtures/dcg-policy-cases.tsv and checks its decision (deny / ask / allow).
# Run: bash tests/dcg-policy.test.sh  (needs dcg)
set -uo pipefail
# shellcheck source=lib.sh
. "$(dirname "$0")/lib.sh"

command -v dcg >/dev/null 2>&1 || { fail "dcg not installed"; finish; exit; }
mkdir -p "$tmp/home/.config/dcg"
cp -R "$repo/home/dot_config/dcg/." "$tmp/home/.config/dcg/"
export HOME="$tmp/home" DCG_CONFIG="$tmp/home/.config/dcg/config.toml"

decide() { # dcg prints nothing when it allows a command
  local out
  out=$(jq -cn --arg c "$1" '{tool_name: "Bash", tool_input: {command: $c}, hook_event_name: "PreToolUse"}' | dcg 2>/dev/null)
  [ -z "$out" ] && { echo allow; return; }
  printf '%s' "$out" | jq -r '.hookSpecificOutput.permissionDecision // "allow"'
}

while IFS=$'\t' read -r want cmd; do
  case "$want" in ''|'#'*) continue ;; esac
  got=$(decide "$cmd")
  if [ "$got" = "$want" ]; then pass "$want: $cmd"; else fail "$cmd: want $want, got $got"; fi
done <"$repo/tests/fixtures/dcg-policy-cases.tsv"

# dcg-auto-mode-ask.py: denies what dcg would ask, but only in auto permission mode.
export CLAUDE_CONFIG_DIR="$tmp/home/.claude" # no settings.json: the hook finds dcg on PATH
auto_hook() { # auto_hook <mode> <command>: print the hook's decision
  local out
  out=$(jq -cn --arg c "$2" --arg m "$1" '{tool_name: "Bash", tool_input: {command: $c}, hook_event_name: "PreToolUse", permission_mode: $m}' \
    | python3 "$repo/home/dot_claude/hooks/executable_dcg-auto-mode-ask.py")
  [ -z "$out" ] && { echo none; return; }
  printf '%s' "$out" | jq -r '.hookSpecificOutput.permissionDecision'
}
stop100="ssh root@192.168.50.2 'pct stop 100'"
check "auto mode: an ask becomes deny" test "$(auto_hook auto "$stop100")" = deny
check "bypass mode: an ask is left to dcg's prompt" test "$(auto_hook bypassPermissions "$stop100")" = none
check "default mode: an ask is left to dcg's prompt" test "$(auto_hook default "$stop100")" = none
check "auto mode: an allowed command passes" test "$(auto_hook auto "ls -la")" = none
check "auto mode: dcg's own deny is left to dcg" test "$(auto_hook auto "chmod 777 /tmp/x")" = none

finish
