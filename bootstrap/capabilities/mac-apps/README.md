# Mac apps capability helper

`reconcile.py --brewfile PATH [--check]` delegates the exact file path to Homebrew Bundle. It does not rewrite the Brewfile, so arbitrary Ruby, options, sorted local includes, and tap trust semantics remain intact. The caller supplies any already-scoped `SUDO_ASKPASS` value; the helper does not resolve credentials.

Scoped fnox launches carry profile, selected-key, and pinned-Python metadata in `HOMEBREW_ANSIBLONOMICON_EXEC_{PROFILE,KEYS,PYTHON}`. This is the canonical transport through Homebrew's `env -i` cask boundary, which retains `HOMEBREW_*`; askpass can therefore reuse the validated credential scope without depending on sanitized `PATH` or fetching the password again. Consumers remove all three metadata fields before starting an unscoped child.

Check mode retains Homebrew tap trust enforcement. Untrusted definitions are reported as errors rather than bypassed while checking drift. It combines `brew bundle check` for declared entries with `brew outdated --formula --json=v2` for installed formulae. Any outdated unpinned formula reports drift, including an undeclared transitive dependency; pinned formulae and casks do not. Exit 0 means the Brewfile and eligible installed formulae are current; exit 1 reports drift. Operational errors also exit nonzero with diagnostics.

The helper keeps its daily-maintenance stamp at `~/.cache/ansiblonomicon/homebrew-upgrade.stamp`. A missing stamp or one at least 24 hours old makes upgrades and cleanup due. After Bundle installation and bounded cleanup, due maintenance runs `brew upgrade --formula`; without formula names, Homebrew upgrades all outdated unpinned installed formulae, including transitive dependencies, while excluding casks. A newer stamp adds `--no-upgrade`, skips MAS upgrades, cleanup, and this formula upgrade, and remains untouched. The stamp is replaced only after the complete due reconciliation succeeds.

Homebrew's public `bundle list --mas` prints app names rather than IDs. The helper therefore loads `bundle/brewfile` and uses Bundle's private `Homebrew::Bundle::Brewfile.read(file: PATH)` API through `brew ruby`. Parsing happens before `bundle check`, because Bundle uses status 1 for both malformed Brewfiles and ordinary drift. This private API is the compatibility point to revisit if Homebrew provides an ID-bearing public listing format.

Due cleanup is deliberately bounded with the positive `--formula`, `--cask`, and `--tap` selectors. Homebrew combines those selectors, so formulae, casks, and taps are cleaned while Bundle extensions such as MAS, npm, uv, and Go stay outside this capability's cleanup ownership.

When the Brewfile declares `ca-certificates`, every apply reruns `brew postinstall ca-certificates` after Bundle installation. The formula builds its bundle from the System keychain only at install time, so the rerun is what carries a root IT adds between Mozilla releases to OpenSSL clients.

## pod153 and the desktop record

pod153 reconciles `Brewfile.pod153`. `Brewfile` is the personal desktop loadout it ran before becoming a server, kept so a desktop Mac can be restored from it. Bundle cleanup removed that loadout's casks without `--zap`, so application data in `~/Library` survived. Bundle does not own App Store cleanup, so the dropped `mas` entries were uninstalled once with `mas uninstall`.

Apps no Brewfile declared were moved to the Trash on 2026-10-25, their data left in place: the Setapp suite (AirBuddy, Bartender, BetterTouchTool, CleanMyMac, CleanShot X, Craft, Dato, DisplayBuddy, Godspeed, GoodTask, Hand Mirror, Marked QL, Paste, Proxyman, Soulver, Spark Mail, Supercharge, TextSniper, Tripsy), Beeper Desktop, Cider, 2FHey, Minis, Polymath, Rangefinder, Sequel, supaterm, TurboTax 2025, and the Shure drivers. MiniWhisper is built from its own source checkout instead of the nightly cask.
