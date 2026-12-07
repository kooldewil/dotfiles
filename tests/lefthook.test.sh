#!/usr/bin/env bash
# Runs the global lefthook hooks end to end: a fake $HOME gets the rendered gitconfig
# (hook.personal-* entries), lefthook-personal.yml and cchk.toml, then real commits and
# pushes go to a local bare remote. Also runs memory-push.sh against it, since its
# automatic commits must pass the same message policy.
# Run: bash tests/lefthook.test.sh  (needs lefthook, gitleaks, commit-check)
set -uo pipefail
# shellcheck source=lib.sh
. "$(dirname "$0")/lib.sh"

for t in lefthook gitleaks commit-check; do
  command -v "$t" >/dev/null 2>&1 || { fail "$t not installed"; finish; exit; }
done
# hook.<name>.event config hooks arrived in git 2.54; older git silently ignores them.
v=$(git version | grep -oE '[0-9]+\.[0-9]+' | head -1)
if [ "$(printf '%s\n2.54\n' "$v" | sort -V | head -1)" != 2.54 ]; then
  fail "git $v is older than 2.54, so config hooks don't run"; finish; exit
fi

# Render the gitconfig with this test's paths, as a non-personal machine (no signing key).
render home/dot_gitconfig.tmpl '.personal = false' >"$tmp/gitconfig" || fail "render gitconfig"
mkdir -p "$tmp/home/.config/lefthook" "$tmp/home/.config/commit-check" "$tmp/home/.claude/hooks"
cp "$repo/home/dot_config/lefthook/lefthook-personal.yml" "$tmp/home/.config/lefthook/"
cp "$repo/home/dot_config/commit-check/cchk.toml" "$tmp/home/.config/commit-check/"
printf '[user]\n\tname = CI\n\temail = ci@example.com\n[include]\n\tpath = %s\n' "$tmp/gitconfig" >"$tmp/home/.gitconfig"
export HOME="$tmp/home" GIT_CONFIG_NOSYSTEM=1
unset GIT_CONFIG_GLOBAL

check "gitconfig has the three personal hooks" bash -c "[ \$(git config --global --includes --get-regexp '^hook\\.personal-.*\\.event' | wc -l) -eq 3 ]"

git init -q --bare "$tmp/remote.git"
git init -q -b main "$tmp/repo"
cd "$tmp/repo" || exit 1
git remote add origin "$tmp/remote.git"
# Bounded input: `tr </dev/urandom | head` only ends if tr dies of SIGPIPE, and a parent
# that ignores SIGPIPE (some agent harnesses do) leaves tr reading forever.
token() { printf 'GITHUB_TOKEN=ghp_%s\n' "$(head -c 1024 /dev/urandom | LC_ALL=C tr -dc 'A-Za-z0-9' | cut -c1-36)"; }

echo a >a.txt && git add a.txt
check "allows a Conventional commit" git commit -q -m "feat: add a"
echo b >>a.txt && git add a.txt
refuse "refuses a non-Conventional message" git commit -q -m "added stuff"
refuse "refuses AI attribution" git commit -q -m "$(printf 'feat: b\n\nCo-Authored-By: Claude <noreply@anthropic.com>')"
token >env.sh && git add env.sh
refuse "refuses a staged secret" git commit -q -m "chore: add env"
git reset -q env.sh && rm env.sh
git commit -q --no-verify -m "bad unchecked message"
refuse "refuses pushing a --no-verify commit with a bad message" git push -q origin HEAD:refs/heads/main
git reset -q --soft HEAD~1 && git commit -q -m "fix: more a"
check "allows a clean push" git push -q origin HEAD:refs/heads/main
token >env.sh && git add env.sh && git commit -q --no-verify -m "chore: add env"
refuse "refuses pushing a --no-verify commit with a secret" git push -q origin HEAD:refs/heads/main
git reset -q --hard HEAD~1

# A repo tracking a lefthook-local config could run its own code inside our hooks.
echo 'pre-commit: {}' >lefthook-local.yml && git add lefthook-local.yml
refuse "refuses a repo that tracks lefthook-local" git commit -q -m "chore: local"
git rm -q --cached lefthook-local.yml && rm lefthook-local.yml

# memory-push.sh: commits and pushes ~/.claude/memory on Stop.
git clone -q "$tmp/remote.git" "$HOME/.claude/memory" 2>/dev/null
echo note >"$HOME/.claude/memory/note.md"
bash "$repo/home/dot_claude/hooks/executable_memory-push.sh"
check "memory sync commits a new file, past the message policy" test -z "$(git -C "$HOME/.claude/memory" status --porcelain)"
check "memory sync reached the remote" bash -c "git -C '$tmp/remote.git' log --format=%s -1 main | grep -q '^chore(memory): sync '"

finish
