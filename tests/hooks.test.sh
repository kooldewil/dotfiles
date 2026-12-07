#!/usr/bin/env bash
# Runs each Claude Code hook script in home/dot_claude/hooks the way Claude Code does
# (event JSON on stdin) and checks what it does. The push guard has its own suite.
# Run: bash tests/hooks.test.sh
set -uo pipefail
# shellcheck source=lib.sh
. "$(dirname "$0")/lib.sh"
hooks="$repo/home/dot_claude/hooks"
export GIT_CONFIG_GLOBAL="$tmp/gitconfig" GIT_CONFIG_NOSYSTEM=1
printf '[user]\n\tname = CI\n\temail = ci@example.com\n[init]\n\tdefaultBranch = main\n' >"$GIT_CONFIG_GLOBAL"

event() { jq -cn --arg t "$1" --arg p "$2" '{tool_name: $t, tool_input: {file_path: $p}}'; }
export -f event # used inside `bash -c` checks

# --- guard-sensitive-files.py: exit 2 blocks the tool call.
sensitive() { event Read "$1" | python3 "$hooks/executable_guard-sensitive-files.py"; }
for p in /x/.env /x/.ENV /x/.Env.Production /x/.env.production /x/.env.local.bak /x/.env.d/app.conf \
  /x/app.env.production /x/config/prod-env.local /x/ID_ED25519 /x/.ssh/id_ed25519 /x/certs/server.pem /x/config/secrets.yaml /x/.aws/credentials; do
  refuse "guard-sensitive-files blocks $p" sensitive "$p"
done
for p in /x/README.md /x/src/app.py /x/dot_config/homebrew/brew.env.tmpl /x/src/environment.ts; do
  check "guard-sensitive-files allows $p" sensitive "$p"
done
check "guard-sensitive-files fails open on bad JSON" bash -c "echo nope | python3 '$hooks/executable_guard-sensitive-files.py'"

# --- after-edit.sh: formatting only, never blocks.
check "after-edit allows an event with no file" bash -c "echo '{}' | bash '$hooks/executable_after-edit.sh'"
check "after-edit allows a missing file" bash -c "event Write /nonexistent/x.py | bash '$hooks/executable_after-edit.sh'"

# --- session-start-git-status.sh: warnings on stdout, never blocks.
git init -q "$tmp/r" && git -C "$tmp/r" commit -q --allow-empty -m "chore: init" --no-verify
echo x >"$tmp/r/new.txt"
(cd "$tmp/r" && bash "$hooks/executable_session-start-git-status.sh") >"$tmp/ss.out" 2>&1
check "session-start reports a dirty tree" grep -q 'Working tree has 1 uncommitted change' "$tmp/ss.out"
check "session-start is silent outside a repo" bash -c "cd / && [ -z \"\$(bash '$hooks/executable_session-start-git-status.sh')\" ]"

# --- jj hooks: only act inside a jj repo.
if command -v jj >/dev/null 2>&1; then
  (cd "$tmp" && jj git init -q jjr 2>/dev/null || jj git init jjr >/dev/null 2>&1)
  export JJ_USER=CI JJ_EMAIL=ci@example.com
  (cd "$tmp/jjr" && event Edit "$tmp/jjr/notes.txt" | bash "$hooks/executable_jj-describe-claude.sh")
  desc=$(cd "$tmp/jjr" && jj log -r @ --no-graph -T description 2>/dev/null)
  check "jj-describe-claude describes @ with the edited file" test "$desc" = "claude: notes.txt"
  (cd "$tmp/jjr" && event Edit "$tmp/jjr/other.md" | bash "$hooks/executable_jj-describe-claude.sh")
  desc=$(cd "$tmp/jjr" && jj log -r @ --no-graph -T description 2>/dev/null)
  check "jj-describe-claude appends a second file" test "$desc" = "claude: notes.txt, other.md"
  check "jj-block-trunk allows a fresh change" bash -c "cd '$tmp/jjr' && bash '$hooks/executable_jj-block-trunk.sh'"
else
  echo "skip - jj hooks (jj not installed)"
fi
check "jj hooks do nothing outside jj" bash -c "cd '$tmp/r' && event Edit x | bash '$hooks/executable_jj-describe-claude.sh' && bash '$hooks/executable_jj-block-trunk.sh'"

# --- notify.sh: must not fail whatever the platform.
check "notify exits 0" bash -c "echo '{\"content\":\"test\"}' | OSTYPE=none PATH=/usr/bin:/bin bash '$hooks/executable_notify.sh'"

finish
