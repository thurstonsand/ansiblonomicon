# Prusa

Combines three 3D printing capabilities under one app:

- **`prusa3d`** — Prusa Research's official hosted MCP server at `https://mcp.prusa3d.com/mcp`: Prusa Connect printer and filament spool status, Printables model search, EasyPrint cloud slicing, camera snapshots, and print queue control.
- **`nurb`** — the headless `nurb` parametric CAD workbench on `pod153`, reached at `https://nurb.thurstons.house/mcp` through pod153's Cloudflare tunnel.
- **`upload_gcode`** — issues a single-use 10-minute presigned `PUT /transfers/<token>` command on `pod153-mcp.thurstons.house` (`server/pod153_files.py`) that streams locally sliced `.bgcode`/`.gcode` files to PrusaLink (`10.10.40.102/api/v1/files/usb/<filename>`) with `Print-After-Upload` disabled.

Before the first deploy through the workflow, register the hosted app with slug `prusa`. The deploy workflow updates existing apps; it does not create them.

Connect all three accounts from the app's **Accounts** tab:

- **Prusa** (per-user OAuth): standard OAuth discovery and automatic client registration, so sign-in needs only a Prusa account login. Executor sends the bearer token only to `mcp.prusa3d.com`.
- **nurb** (shared app service token): `cf_access_client_id`, `cf_access_client_secret` (the Executor Cloudflare Access service token), and `nurb_token` from the **pod153 MCP** item in 1Password's Agent vault. Executor sends those credentials only to `nurb.thurstons.house`.
- **PrusaLink on pod153** (shared app account): the **pod153 MCP** Cloudflare Access service token plus the PrusaLink username/password from the **Prusa3D (Printables)** item (`PrusaLink` section) in 1Password's Agent vault. Executor sends those credentials only to `pod153-mcp.thurstons.house`.

Prusa's health check uses `mcpHealth` to verify that the server lists tools with the token and refuses unauthenticated requests. `nurb`'s health check sends an MCP `initialize` request with `redirect: "manual"` because Cloudflare Access answers unauthenticated probes with a `302` login redirect rather than `401`/`403`. `prusaLink`'s health check posts to `/prusa/health` on `pod153_files.py`, which verifies the credentials against PrusaLink's `/api/v1/info`.

`prusa3d` requests approval for every tool Prusa does not mark read-only (such as starting, pausing, or canceling prints), and `upload_gcode` always requests approval. Executor's **Automatic** mode approves them on the client's behalf; use **Browser** mode to confirm each write. `nurb` tools run without per-call approval because CAD iteration edits and rebuilds parts repeatedly.
