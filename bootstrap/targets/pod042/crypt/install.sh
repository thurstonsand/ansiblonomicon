#!/bin/bash
set -euo pipefail

if [[ ! -s ~/.config/crypt/login.cred ]]; then
  echo 'Enroll Gmail on pod042 first. See bootstrap/targets/pod042/crypt/README.md.' >&2
  exit 1
fi

mkdir -p ~/.local/bin
install -d -m 700 ~/.local/share/ly.anoma.inbox/web
mise exec go@latest -- go build -o ~/.local/bin/crypt-bridge.new crypt/bridge.go
if cmp -s ~/.local/bin/crypt-bridge{,.new}; then
  rm ~/.local/bin/crypt-bridge.new
else
  mv ~/.local/bin/crypt-bridge{.new,}
  if systemctl --user is-active --quiet dev.mise.crypt-bridge.service; then
    systemctl --user restart dev.mise.crypt-bridge.service
  fi
fi

image=~/.local/share/crypt/Inbox.AppImage
before=''
if [[ -f $image ]]; then before=$(sha256sum "$image"); fi
export CRYPT_CHANNEL=dev
installer=$(curl -fsSL "https://anoma.ly/release/crypt/desktop/$CRYPT_CHANNEL/linux-install")
bash -c "$installer"
after=$(sha256sum "$image")
if [[ $before != "$after" ]] && systemctl --user is-active --quiet dev.mise.crypt.service; then
  systemctl --user restart dev.mise.crypt.service
fi
