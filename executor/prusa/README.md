# Prusa

Exposes Prusa Research's official hosted MCP server at `https://mcp.prusa3d.com/mcp`: Prusa Connect printer and filament spool status, Printables model search, EasyPrint cloud slicing, camera snapshots, and print queue control.

Before the first deploy through the workflow, register the hosted app with slug `prusa`. The deploy workflow updates existing apps; it does not create them.

Connect a Prusa account from the app's **Accounts** tab. The server supports standard OAuth discovery and automatic client registration, so sign-in needs only a Prusa account login. Executor sends the bearer token only to `mcp.prusa3d.com`. The health check verifies that the server lists tools with the token and refuses unauthenticated requests.

The app requests approval for every tool Prusa does not mark read-only (such as starting, pausing, or canceling prints). Executor's **Automatic** mode approves them on the client's behalf; use **Browser** mode to confirm each write.
