#!/bin/bash
# SUDO_ASKPASS helper: prints the sudo password granted to the running task, or resolves it for a command that has none.
if [[ -n ${HOMEBREW_SUDO_ASKPASS_PASS:-} ]]; then
  printf '%s\n' "$HOMEBREW_SUDO_ASKPASS_PASS"
else
  exec "$(dirname "${BASH_SOURCE[0]}")/fnox-host" get HOMEBREW_SUDO_ASKPASS_PASS
fi
