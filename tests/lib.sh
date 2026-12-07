# Shared helpers for tests/*.test.sh. Source it: . "$(dirname "$0")/lib.sh"
repo=$(cd "$(dirname "$0")/.." && pwd)
tmp=$(mktemp -d "${TMPDIR:-/tmp}/dotfiles-test.XXXXXX")
trap 'rm -rf "$tmp"' EXIT
: >"$tmp/empty.toml"
fails=0
name=$(basename "$0" .test.sh)

pass() { echo "ok   - $1"; }
fail() { echo "FAIL - $1"; fails=$((fails + 1)); }
check() { # check <description> <command...>: pass when the command succeeds
  local d=$1; shift
  if "$@" >"$tmp/out" 2>&1; then pass "$d"; else fail "$d: $(head -c 400 "$tmp/out" | tr '\n' ' ')"; fi
}
refuse() { # refuse <description> <command...>: pass when the command fails
  local d=$1; shift
  if "$@" >"$tmp/out" 2>&1; then fail "$d (was allowed)"; else pass "$d"; fi
}

# render <source template> [jq filter on ci-data]: print the template rendered with the
# CI fixture data, never this machine's chezmoi config (no 1Password, no prompts).
render() {
  local data
  data=$(jq -c "${2:-.}" "$repo/tests/fixtures/ci-data.json") || return 1
  chezmoi --config "$tmp/empty.toml" --source "$repo" execute-template --override-data "$data" <"$repo/$1"
}

finish() {
  echo "$name: failed $fails"
  [ "$fails" -eq 0 ]
}
