# anypod

Exposes the MCP server of [anypod](https://github.com/thurstonsand/anypod) on pod042, at `https://anypod.thurstons.house/admin/mcp`: feeds, their config in `feeds.yaml`, downloads, runs, and the history of what each sync saw and did. anypod's own `read_guide` tool explains how the tools combine.

Before the first deploy, register the hosted app with slug `anypod`. The deploy workflow updates existing apps; it does not create them.

anypod has no authentication of its own. Cloudflare Access guards `/admin/*`, and the **anypod MCP** application in `terraform/cloudflare/zero_trust.tf` admits the Executor service token to `/admin/mcp` only. In the app's **Accounts** tab, enter that token's client ID and secret, from the **pod153 MCP** item in 1Password's Agent vault. Executor sends them only to `anypod.thurstons.house`, and only as the two Access headers.

The app requests approval for every tool anypod does not mark read-only. Executor's **Automatic** mode approves them on the client's behalf; use **Browser** mode to confirm each write.
