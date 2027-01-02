# Tesla

Exposes selected scripts from Home Assistant's native MCP server at `https://ha.thurstons.house/api/mcp/assist`. Each caller connects their own long-lived HA access token through Executor's account forms, restricted to that host. `send_destination` runs without Executor approval; any other exported command requires approval by default. The HA account check validates the token through its authenticated REST API without generating failed-login alerts from unauthenticated health probes.

The MCP integration enables only the Assist API, requires an administrator, and permits writes. The broader third-party HA administration MCP is not used. The HA token itself has broader permissions than this app: `EXPORTED_TOOLS` restricts both discovery and invocation through Executor, not direct use of the token.

Destinations need a Google Place ID, which [Google Maps](../google-maps/) supplies. Include both apps in a scoped connection for an agent that navigates the car.

## Publishing a command

1. Create or edit a script in HA with a description, typed fields, and a response where useful. Keep device selection and action sequencing in HA.
2. Add the **Executor** label and expose the script to **Assist**. Labels only organize scripts; they do not grant access. Use **Dashboard** for scripts called by dashboard controls, both labels for shared scripts, and neither for internal helpers.
3. Add its native `script__<entity_suffix>` name and public tool name to `EXPORTED_TOOLS`. Push to main to deploy through the Deploy Executor Apps workflow. MCP metadata is fresh for five minutes and can be served stale while refreshing; allow it to refresh after editing HA fields or descriptions. Keep unrelated household commands in a separate app rather than adding them here.
4. Verify the published tool's inputs, an accepted call, and that unlisted tools cannot be called. Never export a general service-call or script-dispatch tool as a substitute for individual commands.

## Tesla navigation

`send_destination` invokes `script.send_destination`, labeled **Executor**, on the sole car, **Nausea**. It requires `place_id`, a bare Google Place ID returned by Maps, not an address, URL, or `refId:` value. The live HA script rejects missing or malformed IDs, trims input, refreshes `binary_sensor.nausea_status`, then calls `tesla_fleet.navigate_to_waypoints` with that single ID. HA encodes it for Tesla and wakes the car if needed. The script resolves the required device ID from the status entity. Queued execution keeps concurrent destination changes ordered. The refresh works around [core#182023](https://github.com/home-assistant/core/issues/182023), where a car sleeping since its last poll can fail to wake for a command.

Its MCP response contains `result.status: command_accepted`; this is not proof of what the car's screen displays. Invalid input returns `result.status: rejected` without contacting Tesla. HA's `stop` with `error: true` aborts but does not propagate an MCP error, so the script returns an explicit rejection instead. Tesla action errors propagate normally. Tesla's destination and route sensors may remain unknown after a successful command. Clarify ambiguous places before sending. Navigation does not unlock, start, or drive the car.

Tesla Fleet's application credentials and vehicle key are in the Agent vault's **Tesla Fleet API Key** item. HA holds the private key at `/config/tesla_fleet.key`; `tesla.thurstons.house` publishes the corresponding public key. Pair that key to the vehicle before using commands.

The existing `living_room_evening_lights`, `living_room_late_night`, and `living_room_tokyo` scripts carry **Dashboard** and are not exposed to Assist. HA owns script configuration and labels as live appliance state; this directory owns only the Executor adapter.
