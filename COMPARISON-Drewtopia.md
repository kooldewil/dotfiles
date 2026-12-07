# Dotfiles comparison: kooldewil vs Drewtopia

Fetched fresh from `Drewtopia/dotfiles` (`main`, last push 2026-12-07) on 2026-12-07 and compared with the local chezmoi source. Replaces the 2026-10-21 version.

The two repos still share a lot of DNA: zinit + p10k, the numbered `shell/` modules, tmux with sessionx/floax, LazyVim, jj with the same revsets, kanata home-row mods, television, dcg and a jq `modify_` script for Claude settings. The differences are mostly in how far each side has taken automation, testing and agent guardrails.

## 1. Things Drew has that you don't

### Dev tooling
- **lefthook global git hooks** — Git 2.54 `hook.personal-*` runs `~/.config/lefthook/lefthook-personal.yml` in every repo: no commits/pushes to main/master/develop, betterleaks secret scan on staged and pushed commits, commit-check on messages, branch-name and author-email checks. (`dot_config/lefthook/`, `dot_config/git/config.tmpl`)
- **Dedicated SSH signing key** — commits are signed with `~/.ssh/git_signing` (rendered from 1Password) plus an `allowed_signers` file, not the auth key. (`dot_config/git/config.tmpl`, `dot_ssh/`)
- **worktrunk (`wt`)** — worktree workflow: worktrees under `~/repos/worktrees/{repo}/{branch}`, `ship` runs a Claude code review that blocks the push on Important findings, then opens the PR; post-start copies Claude rules into the worktree; `wt-attic` saves untracked files before removal. (`dot_config/worktrunk/`, `050-common-aliases`)
- **git-cliff** changelog with a house template. (`dot_config/git-cliff/drew.toml`, repo `cliff.toml`)
- **More git hardening**: `push.useForceIfIncludes`, `transfer/receive.fsckObjects`, `tag.sort=version:refname`, `trim.bases`. (`dot_config/git/config.tmpl`)
- **Extra mise tools**: betterleaks (instead of gitleaks), lefthook, shellcheck, shfmt, ruff, oxlint/oxfmt, moon, gk-cli, git-cliff, Drewtopia/redact, forgejo-cli, navi, yazi, herdr, plus npm defuddle, @playwright/cli, ctx7, codex, qmd. (`dot_config/mise/config.toml`)

### Terminal & shell
- **WezTerm config** with a `Ctrl+Space` leader (cross-platform terminal). (`dot_wezterm.lua`)
- **Agent-aware zshenv** — when `CLAUDECODE` is set: `no_equals`, `unsetopt nomatch`, so agent shell commands don't trip over globbing. (`dot_zshenv`)
- **navi, yazi, herdr** configs; **iTerm2 shell integration**; `055-kanata` helpers (`kanata-start/stop/restart/status/logs`); `claude-fresh` alias for a clean Claude config dir.
- **Wider XDG relocation** (ansible, dotnet, ipython, jupyter, android, wget). (`dot_zshenv`)

### Editor
- LazyVim extras **copilot**, **vscode**, **formatting.black**, **typescript biome/tsc**; `stylua.toml`; a `lazy-lock.json` kept in the repo (ignored on deploy).

### Window management
- **dockutil script** that strips the default Dock apps. (`.chezmoiscripts/darwin/run_onchange_after_60-configure-dock`)
- **AeroSpace** window manager (you dropped AeroSpace and borders on 2026-12-07).

### Claude Code / AI tooling
- **Shared agent hub** — `Drewtopia/hub` cloned as an external; `~/.claude/{agents,memory,mods,rules}` and `~/.agents/AGENTS.md` are symlinks into it, shared by Claude and Codex.
- **Tested hook suite** (each with tests, run in CI): `block-dangerous-git` (no force-push on protected or open-PR branches), `gate-commit-not-protected`, `gate-push-convention`, `gate-pr-body`, `gate-blocked-issue-close`, `gate-governance-writes`, `post-edit-format.js` (repo's own formatter/linter, errors block), `stop-verify.js` (typecheck before stopping), `dcg-unattended-ask` (turns dcg "ask" into deny when nobody's watching).
- **`/review-open-prs`** command.
- **dcg packs**: `homelab` (ask; Proxmox/ZFS destroys denied), `git_policy`, `agent_temp`.
- **Codex** config managed too (`dot_codex/modify_private_config.toml`).
- **Plugins/marketplaces** you don't use: superpowers-extended-cc, i-have-adhd, remember, pr-review-toolkit, mattpocock-skills (as a plugin), worktrunk, pstack, redact, impeccable, 1password.
- **ccstatusline** shows session cost and worktree status.

### Apps (GUI)
Arc, Orion, Zen, Firefox Developer Edition, iTerm2, WezTerm, Hazel, Home Assistant, IINA, Plex, SoundSource, Bruno, Muzzle, Unclack, KeyClu, Autodesk Fusion, Bambu Studio, LocalSend, ExcalidrawZ, Visual Studio Code, claude-usage-tracker.

### Secrets & auth
- **fnox** — secrets as 1Password references, served by a daemon with a 30-minute cache; on his Mac a read-only service account (token in Keychain) means no unlock prompts; an `agent` profile for Claude/Codex. (`dot_config/fnox/`)
- **age encryption** for work-only files.
- `mise` GitHub credential via `fnox get GITHUB_TOKEN`.

### Automation (chezmoi scripts)
- **Packages applied by chezmoi**: `mise bootstrap packages apply` installs brew formulae, casks and MAS apps from `.chezmoitemplates/mise-bootstrap.toml` on every change (your Brewfile only runs from `install.sh`).
- Scripts to install Claude Code, register MCP servers, sync marketplaces, install and reconcile skills, link hub skills, set git origin, set `core.hooksPath`, install tmux plugins, back up Claude memory before apply, and remind about topgrade.
- **Linux/WSL and fuller Windows support** (apt, 1Password, op-wsl-shim, winget, scoop admin, fonts, pwsh modules, env vars).
- **Repo hygiene**: tests (`tests/*.test.sh`, dcg policy tests, settings-merge tests), GitHub Actions CI on Ubuntu and macOS, `AGENTS.md`, `CODING_STANDARDS.md`, `GLOSSARY.md`, `CHANGELOG.md`.

## 2. Things you have that Drew doesn't

### Dev tooling
- **gitleaks** instead of betterleaks in the global lefthook hooks (adopted 2026-12-07, no protected-branch rule).
- **jj-aware Claude hooks**: `jj-block-trunk.sh`, `jj-describe-claude.sh`, `jj diff --stat` / `jj st` after edits and on stop.

### Terminal & shell
- `010-history`, `020-completion` and `070-functions` modules (`mkcd`, `tmpd`, `up`, `extract`, LAN-bound `serve`, `repos`); chezmoi aliases (`cm`, `cma`, `cme`…) and macOS aliases (`flushdns`, `afk`, `emptytrash`…).
- **atuin output capture** with a `command_filter` that keeps secret-printing commands (`op read`, `security find-*-password`, `gh auth token`) out of history; atuin registered as an MCP server for Claude and Codex.

### Window management & input
- **Hammerspoon**: move cursor and focus to the next display (Hyper+M or Cmd+middle-click); detects the Dygma Sonsei and switches kanata to an "off" layer over TCP.
- **BetterTouchTool EdgeBar** preset imported by a chezmoi script.
- Brewfile apps for input: Raycast, BetterTouchTool, Homerow, LinearMouse, Mouseless, DockDoor, Elgato Stream Deck, rcmd.

### Claude Code / AI tooling
- **Remote-write guard** (`guard-remote-writes.py`): only a plain `git push` to HomeRepo or dotfiles, with pinned remotes; dotfiles pushes ask for approval. Backed by **per-repo deploy keys** on the Mac mini and no full-access GitHub credentials there.
- **guard-sensitive-files.py** for Read/Edit/Write.
- **Memory sync hooks** (`memory-pull.sh` / `memory-push.sh`) with `kooldewil/claude-memory` cloned by a chezmoi script; HomeRepo cloned as an external with its skills symlinked into Claude and Codex.
- `notify.sh` (macOS notification) and `session-start-git-status.sh` (stale branches, dirty tree, behind upstream, stale worktrees).
- sequential-thinking MCP; superwhisper marketplace.

### Apps & machines
- Mac mini LaunchAgents: **workday-caffeinate** and **learn-server**.
- Windows scoop list with ollama, calibre, flow-launcher.
- Tailscale pointed at your own **Headscale** login server; **AdGuard Home config** tracked in the repo (`homeserver/adguardhome.yaml`).
- Notes and media apps: Evernote, Bear, FeedFlow, Todoist, Xmind, Stremio, MacWhisper, DaisyDisk, Dropbox, OneDrive.

## 3. Structural differences

| Area | You | Drew |
|------|-----|------|
| Shell framework | OMZ (empty plugins) + zinit + p10k | Same |
| Terminal | Ghostty | Ghostty, WezTerm, iTerm2 |
| Primary VCS | git + jj (Claude hooks are jj-aware) | git + jj, worktrunk for worktrees |
| Git config location | `~/.gitconfig` (`dot_gitconfig.tmpl`) | `~/.config/git/config` (XDG), old `.gitconfig` removed |
| Global git hooks | None (gitleaks only via Claude hook) | lefthook `hook.personal-*` in every repo |
| Cross-platform | macOS + partial Windows (scoop) | macOS, Windows, WSL/Ubuntu, with CI on Ubuntu and macOS |
| Package install | `Brewfile`, `brew bundle --no-upgrade` on every change via chezmoi | `mise bootstrap packages` applied by chezmoi on change |
| Secret management | 1Password `onepasswordRead` at apply; Dev vault service account for homelab scripts | fnox (1Password refs, daemon cache, service account, agent profile) + age |
| Commit signing | SSH; signing-only key on the Mac mini, main auth key elsewhere | SSH, dedicated `git_signing` key + `allowed_signers` |
| GitHub access on the always-on Mac | Per-repo deploy keys, read-only token, push guard | Main key via 1Password agent |
| Claude settings merge | Managed wins (except plugins) | Live wins, with some keys forced |
| Agent config sharing | HomeRepo skills + claude-memory repo | `Drewtopia/hub` symlinked into Claude and Codex |
| Hook testing | Python/bash suites, CI on Ubuntu | Tests per hook (Node), CI on Ubuntu + macOS |
| Chezmoi scripts | 12 | ~40 (common, darwin, linux, windows) |
| Leaderkey / launcher | Leader Key removed; Raycast + rcmd | No Leader Key; Raycast Companion only |

## 4. Suggested adoptions

1. ~~**A dedicated SSH signing key**~~ — done 2026-12-07 on the Mac mini (`~/.ssh/id_ed25519_signing`, GitHub Signing Key); other machines still sign with the main key.
2. ~~**lefthook global git hooks**~~ — done 2026-12-07 (gitleaks + commit-check on every commit and push; no protected-branch rule); the Claude-only `git-commit-check.sh` was retired.
3. ~~**Tests and CI for your hooks**~~ — done 2026-12-07: `tests/` (push guard, hook scripts, lefthook end to end, template rendering, settings merge), `mise run check`, GitHub Actions on Ubuntu. Fixed the bugs they found (jj-describe-claude env var, `python` → `python3`, memory sync commit message and new files).
4. ~~**Apply packages from chezmoi**~~ — done 2026-12-07 (`run_onchange_after_20-brew-bundle`, install-only, no upgrades). Was: (mise bootstrap or a `run_onchange` `brew bundle`) — your Brewfile only runs at install, so new apps on one Mac never reach the other.
Also adopted 2026-12-07: the dcg **homelab** pack (destroys denied, other homelab ops ask, with policy tests), an auto-mode version of **dcg-unattended-ask** (`dcg-auto-mode-ask.py`; keyed on auto mode, since T3 sets `CLAUDE_CODE_SESSION_ATTENDED=0` even when attended), the **CLAUDECODE zshenv** glob settings, and `push.useForceIfIncludes` + `transfer.fsckObjects`.

5. **fnox for shell secrets** — deferred 2026-12-07: the only shell secret (`GITHUB_TOKEN`) now comes from the Keychain on both Macs instead of plain text in `.zshrc`; revisit when more API keys arrive. Was: — generalises the Dev-vault service account you set up today to `GITHUB_TOKEN`, API keys and an agent profile, with a cache so nothing prompts.
