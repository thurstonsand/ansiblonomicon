# Crypt on pod042

`mise pod042 crypt` installs the stable AppImage and builds the browser bridge with Go. `dev.mise.crypt.service` syncs Gmail's inbox and serves the web client on loopback. `dev.mise.crypt-bridge.service` listens on a Unix socket in a directory mounted read-only into Caddy. Neither the database nor the service key is mounted in Docker.

For a new installation, pipe Crypt's `--online` login JSON into `systemd-creds encrypt --user --name=login.cred - ~/.config/crypt/login.cred` as the service user. Keep the directory private. With the mailbox service stopped, run `systemd-creds decrypt --user ~/.config/crypt/login.cred - | ~/.local/bin/inbox --profile ~/.local/share/ly.anoma.inbox/profile --pull` once before starting it. Crypt 0.2.7's background sync can repeat the first 32 messages without completing its initial checkpoint. Check the running mailbox with `~/.local/bin/inbox --ctl stats`.

## Who can read mail

Every client on YoRHa that connects directly to pod042 over HTTPS with the mail hostname can open the mailbox. Caddy checks the peer address, not forwarded headers. Only 9S gets an automatic DNS override. Other networks use Cloudflare Access with the owner's Google account. The connector validates the mail application's audience before forwarding traffic over its private Docker network to port 8273. Do not publish that port or add other containers to that network.

Crypt's browser checks `/api/info` on startup. If Crypt responds with 401, the bridge reads the current service key, exchanges it for a browser cookie, and retries that check. Commands and WebSockets still require the cookie and Crypt's origin checks. After a server restart, reload the page. Signing out of Crypt alone revokes its cookie but reopening the page issues another while the network or Access session still authorizes you. Sign out of Cloudflare Access at `/cdn-cgi/access/logout` on the public route.
