#!/usr/bin/env bash
# Runs every test suite and fails if any does; all suites run even after a failure.
# Entry point for `mise run check` locally and in CI (.github/workflows/checks.yml).
set -uo pipefail
cd "$(dirname "$0")/.." || exit 1
failed=()
run() {
  echo "=== $*"
  "$@" || failed+=("$*")
}
run python3 tests/guard-remote-writes.test.py
for t in tests/*.test.sh; do run bash "$t"; done
echo
if [ ${#failed[@]} -gt 0 ]; then
  printf 'FAILED: %s\n' "${failed[@]}"
  exit 1
fi
echo "All suites passed."
