#!/usr/bin/env bash
# Renders every chezmoi template with the CI fixture data, so a template syntax error
# fails here instead of on the next `chezmoi apply`. Templates that read 1Password or
# prompt (the chezmoi config template) can't render without this machine's secrets and
# are skipped; each skip is printed.
# Run: bash tests/render-templates.test.sh
set -uo pipefail
# shellcheck source=lib.sh
. "$(dirname "$0")/lib.sh"

while IFS= read -r f; do
  rel=${f#"$repo/"}
  case "$rel" in
    home/.chezmoi.toml.tmpl) echo "skip - $rel (machine config, prompts)"; continue ;;
  esac
  if grep -q 'onepassword' "$f"; then
    echo "skip - $rel (reads 1Password)"
    continue
  fi
  check "renders $rel" render "$rel"
done < <({ find "$repo/home" -name '*.tmpl' -type f; ls "$repo"/home/.chezmoiignore "$repo"/home/.chezmoiremove; } | sort)

finish
