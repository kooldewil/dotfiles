# Brewfile for Shaunak's Mac Setup
# Install with: brew bundle
#
# Philosophy: brew handles bootstrap tools, GUI apps, and system-level tools.
# CLI dev tools (bat, fd, rg, eza, fzf, gh, neovim, jq, etc.) are managed
# by mise — see ~/.config/mise/config.toml.

# Taps
tap "nikitabobko/tap"
tap "ognistik/formulae"
tap "mfkrause/tap"
tap "FelixKratz/formulae"

# Bootstrap — must be in brew so they're available before mise runs
brew "mise"              # Runtime version manager — installs all CLI dev tools
brew "chezmoi"           # Dotfile manager — installs and manages this config

# macOS system tools (no mise equivalent)
brew "mas"               # Mac App Store CLI
brew "wget"              # Download tool
brew "tree"              # Directory tree viewer
brew "htop"              # Interactive process viewer
brew "kanata"            # Keyboard remapping (needs system permissions)
brew "tmux"              # Terminal multiplexer
brew "mole"              # Deep clean and optimize Mac
brew "ognistik/formulae/macrowhisper" # Keyboard macro triggered transcription
brew "switchaudio-osx"   # SwitchAudioSource — Stream Deck meeting keys set mic to RØDE

# Note: zsh-autosuggestions and zsh-syntax-highlighting
# are now managed by Zinit plugin manager

# Terminal & Window Management
cask "ghostty"                # GPU-accelerated terminal emulator
cask "aerospace"              # Tiling window manager (i3-inspired)
brew "FelixKratz/formulae/borders" # Window border highlights (used by aerospace)
cask "hammerspoon"            # Lua automation (cursor-jump hotkey)

# Fonts (for Powerlevel10k)
cask "font-meslo-lg-nerd-font"

# Productivity & Automation
cask "raycast"            # Launcher and productivity
cask "bettertouchtool"    # Gesture and automation tool
cask "elgato-stream-deck" # Stream Deck software
cask "betterdisplay"      # Display management
cask "1password"          # Password manager
cask "1password-cli"      # 1Password CLI
cask "alt-tab"            # Window switcher
cask "rectangle-pro"      # Window management
cask "linearmouse"        # Mouse customization
cask "keyclu"             # Keyboard shortcut viewer
cask "homerow"            # Keyboard shortcuts for every button on screen
cask "airbuddy"           # AirPods companion
cask "lunar"              # Display brightness control
cask "rcmd"               # Right-Command app switcher

# Utilities
cask "altserver"          # AltStore server for iOS sideloading
cask "daisydisk"          # Disk space analyzer
cask "the-unarchiver"     # Archive extraction
cask "appcleaner"         # App uninstaller
cask "tailscale-app"      # Tailnet VPN (login server: https://hs.tavind.com)
cask "jump-desktop-connect" # Remote desktop host (lets you log in remotely after a restart)
cask "setapp"             # App subscription service
cask "keka"               # File archiver
cask "macwhisper"         # Transcription tool
cask "mouseless@preview"  # Keyboard-driven mouse
cask "mfkrause/tap/consul" # Consul app
cask "dockdoor"           # Window previews on Dock hover

# Notes & Knowledge
cask "obsidian"           # Note-taking
cask "evernote"           # Note-taking
cask "feedflow"           # RSS reader (syncs with FreshRSS on the homeserver)

# Browsers
cask "arc"                # Arc browser
cask "google-chrome"      # Chrome
cask "firefox@esr"        # Firefox ESR
cask "zen"                # Zen browser

# Communication
cask "discord"
cask "slack"
cask "telegram"
cask "whatsapp"

# Cloud Storage
cask "dropbox"
cask "homebrew/cask/onedrive"

# AI Tools
cask "chatgpt"
cask "claude"
cask "ollama-app"
cask "t3-code@nightly"    # GUI for coding agents (Claude Code, Codex); nightly channel, self-updates

# Media
cask "vlc"
cask "spotify"
cask "stremio"
cask "bloom"              # Music player
cask "calibre"            # Ebook manager

# Productivity
cask "xmind"              # Mind mapping
cask "raindropio"         # Bookmarks manager
cask "fmail3"             # Gmail client
cask "todoist-app"        # Task manager
cask "logitech-g-hub"     # Logitech peripherals
cask "spacewalker"        # Space companion
cask "background-music"   # Per-app audio control
cask "fliqlo"             # Flip clock screensaver

# Mac App Store Apps
mas "Keka",                    id: 470158793
mas "World Clock",             id: 956377119
mas "CotEditor",               id: 1024640650
mas "Bear",                    id: 1091189122
mas "CloudMounter",            id: 1130254674
mas "Power Node",              id: 1195518228
mas "Dark Reader for Safari",  id: 1438243180
mas "Evernote Web Clipper",    id: 1481669779
mas "Hand Mirror",             id: 1502839586
mas "Save to Raindrop.io",     id: 1549370672
mas "1Password for Safari",    id: 1569813296
mas "SponsorBlock",            id: 1573461917
mas "xSearch",                 id: 1579902068
mas "Dynamic wallpaper",       id: 1582358382
mas "Vinegar",                 id: 1591303229
mas "Noir",                    id: 1592917505
mas "Baking Soda",             id: 1601151613
mas "Velja",                   id: 1607635845
mas "Kagi for Safari",         id: 1622835804
mas "Wipr",                    id: 1662217862
mas "Hyperduck",               id: 6444667067
mas "FiveNotes",               id: 6466815474
mas "UltraNotes",              id: 6468902627
mas "StopTheMadness Pro",      id: 6471380298
mas "Acidity",                 id: 6472630023
mas "keymapp",                 id: 6472865291
mas "LaunchPalette",           id: 6474854386
mas "Scratchpad",              id: 6504040051
mas "Raycast Companion",       id: 6738274497
mas "Spokenly",                id: 6740315592
