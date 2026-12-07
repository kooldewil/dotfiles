#!/bin/bash
# Auto-commit + push memory vault on Stop. Skip if no changes.
# The message must pass the global commit-check policy (Conventional Commits).
cd ~/.claude/memory 2>/dev/null || exit 0
[ -d .git ] || exit 0
# status --porcelain, not git diff: a new memory file is untracked, which diff ignores.
if [ -n "$(git status --porcelain)" ]; then
  git add -A
  git commit -m "chore(memory): sync $(date -u +%Y-%m-%dT%H:%M) via $(hostname -s)" --quiet
  git push --quiet 2>/dev/null || true
fi
exit 0
