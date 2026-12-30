# Eight Sleep

[Eight Sleep](https://public-api.8slp.net/connectors) accepts a local OAuth callback but rejects Executor’s hosted callback. On pod042, `mcpc` holds the grant and serves the upstream tools over HTTP. The Cloudflare tunnel sends only `/mcp` to the Docker ingress gateway at `10.42.0.1:17362`. Executor authenticates with its Cloudflare Access service token and the bridge’s bearer token. Every caller uses the same Eight Sleep account.

## Connect or renew on pod042

On a new host, run `mise pod042 operator` from the repo to install `mcpc`. Run this in the desktop session and finish in the same browser:

```sh
export MCPC_HOME_DIR="$HOME/.local/state/eight-sleep"
umask 077
mkdir -p "$MCPC_HOME_DIR"
mcpc login https://public-api.8slp.net/mcp --no-client-metadata-url --client-name 'Eight Sleep on pod042' --scope 'read_sleep read_device write_device'
```

On first setup only, generate `openssl rand -hex 32 > "$MCPC_HOME_DIR/proxy-token"` with that umask. Run `mise pod042 eight-sleep` from the repo. After renewing a grant or rotating the token, restart `dev.mise.eight-sleep.service` with `systemctl --user restart`. Revoking “Tools on your computer” in [Connected apps](https://auth-api.8slp.net/v1/ui/connections) disconnects all local clients.

In Executor’s Accounts tab, use the `cf_access_client_id` and `cf_access_client_secret` fields from the Agent vault’s **pod153 MCP** item and `proxy-token` from pod042. Only the six documented reads skip approval. The `bots` clients use Automatic approval, so they can change alarms, power and temperatures without a separate Executor prompt.
