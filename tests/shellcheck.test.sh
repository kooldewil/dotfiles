#!/usr/bin/env bash
# Lints every bash script in the repo with shellcheck: Claude hooks, chezmoi scripts
# (templates rendered with the CI fixture data first), tests and the bootstrap scripts.
# Skipped: zsh files (dot_config/shell/*, shell-loader, path-management; shellcheck has
# no zsh mode) and templates that read 1Password (see render-templates.test.sh).
# Run: bash tests/shellcheck.test.sh  (needs shellcheck)
set -uo pipefail
# shellcheck source=lib.sh
. "$(dirname "$0")/lib.sh"

command -v shellcheck >/dev/null 2>&1 || { fail "shellcheck not installed"; finish; exit; }
# Warnings and errors only: the notes are mostly intended single quotes in jq programs.
# -x with SCRIPTDIR follows lib.sh, so the tests' shared variables are known.
sc() { shellcheck --shell=bash --severity=warning --source-path=SCRIPTDIR --external-sources "$@"; }

cd "$repo" || exit 1
while IFS= read -r f; do
  case "$f" in
    *.tmpl)
      if grep -q 'onepassword' "$f"; then echo "skip - $f (reads 1Password)"; continue; fi
      if ! render "$f" >"$tmp/script.sh" 2>"$tmp/err"; then fail "$f: render failed"; continue; fi
      # A script that renders empty (wrong OS) has nothing to check.
      [ -s "$tmp/script.sh" ] || { echo "skip - $f (renders empty here)"; continue; }
      check "shellcheck $f" sc "$tmp/script.sh" ;;
    *) check "shellcheck $f" sc "$f" ;;
  esac
done < <(git ls-files 'home/dot_claude/hooks/*.sh' 'home/.chezmoiscripts/*.sh.tmpl' 'tests/*.sh' install.sh GITHUB_SETUP.sh)

finish
