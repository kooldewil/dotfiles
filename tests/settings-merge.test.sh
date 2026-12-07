#!/usr/bin/env bash
# Runs the rendered Claude settings merge (home/dot_claude/modify_settings.json.tmpl)
# over a sample live settings file, the way chezmoi does on apply, and checks the result:
# the user's own keys survive, retired hooks and rules are stripped, and the managed
# guards are present. Rendering alone misses a broken jq program.
# Run: bash tests/settings-merge.test.sh
set -uo pipefail
# shellcheck source=lib.sh
. "$(dirname "$0")/lib.sh"

live='{
  "enabledPlugins": {"example@example": true},
  "env": {"KEEP": "1"},
  "permissions": {"deny": ["Bash(git push:*)", "Read(./secret)"]},
  "hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [
    {"type": "command", "command": "bash -c ~/.claude/hooks/git-commit-check.sh pre"},
    {"type": "command", "command": "python3 ~/.claude/hooks/git-push-guard.py"},
    {"type": "command", "command": "python \"${CLAUDE_CONFIG_DIR:-$HOME/.claude}\"/hooks/guard-sensitive-files.py"},
    {"type": "command", "command": "echo mine"}]}]}
}'

check "renders" bash -c "$(declare -f render); repo='$repo' tmp='$tmp' render home/dot_claude/modify_settings.json.tmpl >'$tmp/merge.sh'"
check "runs on sample settings" bash -c "printf '%s' '$live' | bash '$tmp/merge.sh' >'$tmp/out.json'"
check "runs on empty settings" bash -c "printf '' | bash '$tmp/merge.sh' | jq -e .hooks"

q() { jq -e "$1" "$tmp/out.json"; }
check "output is JSON" q .
check "keeps the user's plugin" q '.enabledPlugins["example@example"] == true'
check "keeps the user's env" q '.env.KEEP == "1"'
check "keeps the user's own deny rule" q '.permissions.deny | index("Read(./secret)")'
check "keeps the user's own hook" q '[.. | .command? // empty] | index("echo mine")'
refuse "drops the old blanket push deny" q '.permissions.deny | index("Bash(git push:*)")'
refuse "strips retired git-commit-check.sh" q '[.. | .command? // empty | select(contains("git-commit-check.sh"))] | length > 0'
refuse "strips retired git-push-guard.py" q '[.. | .command? // empty | select(contains("git-push-guard.py"))] | length > 0'
check "has the push guard on Bash" q '[.hooks.PreToolUse[] | .hooks[].command | select(contains("guard-remote-writes.py"))] | length == 1'
check "runs guard-sensitive-files with python3" q '[.. | .command? // empty | select(contains("python3 \"${CLAUDE_CONFIG_DIR:-$HOME/.claude}\"/hooks/guard-sensitive-files.py"))] | length == 1'
refuse "strips guard-sensitive-files run via python" q '[.. | .command? // empty | select(contains("python \"${CLAUDE_CONFIG_DIR"))] | length > 0'
check "has the dcg auto-mode hook" q '[.hooks.PreToolUse[] | select(.matcher == "Bash|PowerShell|Monitor") | .hooks[].command | select(contains("dcg-auto-mode-ask.py"))] | length == 1'
check "merging twice changes nothing" bash -c "bash '$tmp/merge.sh' <'$tmp/out.json' | cmp -s - '$tmp/out.json'"

finish
