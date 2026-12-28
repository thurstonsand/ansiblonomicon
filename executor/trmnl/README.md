# TRMNL

Gives [grand-trmnl](https://github.com/thurstonsand/grand-trmnl) one connection for its three kinds of TRMNL access:

- **`plugin`** — tools from TRMNL's hosted MCP server at `https://trmnl.com/mcp`: design guide and examples, recipes, and one private plugin's merge variables, markup, logs, screenshots and refresh. TRMNL issues one key per plugin, so each plugin is its own linked account and every call names one with `accountId`. The tools keep TRMNL's names because its guide and descriptions refer to them.
- **`account`** — reads of devices, playlists, schedules, plugin health and firmware versions, from the [account REST API](https://trmnl.com/api-docs).
- **`current_screen`** — the exact image a device is showing, without advancing its playlist. Its `device` input accepts only the names of the linked device accounts, and the tool is absent until one is linked.

`PLUGIN_TOOLS` restricts both discovery and direct calls. Markup and settings writes stay out because grand-trmnl owns those files.

The account tools return only the fields in their schemas. TRMNL's device object can also carry Bluetooth pairing credentials and the ID that claims a device, so add fields one at a time rather than passing the response through.

`IntegrationsRefreshDataTool` always requests approval. `AsyncStartTool` runs another tool by name, so it requests approval for anything but a screenshot; approving one that names a write tool would let it write. Nothing else asks. The client's approval mode decides who answers. grand-trmnl connects in **Automatic**, where Executor approves every request itself; use **In your browser** for a client that should wait for a person.

TRMNL refuses account keys on its playlist image endpoint, so `current_screen` uses each device's own key. A device key can also fetch the next screen, which advances the playlist; the app never calls that endpoint.

## Setup

Before the first deploy, register the hosted app with slug `trmnl`. The deploy workflow updates existing apps; it does not create them.

Connect the accounts from the app's **Accounts** tab. The plugin and account keys are in the **TRMNL** item in 1Password's Agent vault. Executor sends each only to `trmnl.com`, as a bearer token.

- **TRMNL plugin**: one account per private plugin, named after it. The `ps_mcp_` key comes from the plugin's settings, under **Advanced → MCP API Key**.
- **TRMNL device** (optional): one account per device, with the short name agents use for it and the key from [Devices](https://trmnl.com/devices) → Edit → **Developer perks**.
- **TRMNL account**: an [account API key](https://trmnl.com/account) with at least **Read** ticked. The app only reads, whatever else the key allows. TRMNL's OAuth would also work, but it signs out a connection that goes unused for 30 days.

A connect link can save a key without checking it, so run the account check afterwards. A rejected plugin key fails only that plugin's calls.
