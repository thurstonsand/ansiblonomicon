import { bearer, decodeJson, defineApp, defineProvider, object, renameTools, router, secrets, string, withApprovals } from "apps";
import { mcpRouter } from "apps/mcp";
import { always, never } from "apps/operations/approval";

const URL = "https://ha.thurstons.house/api/mcp/assist";

const homeAssistant = defineProvider({
  name: "Home Assistant",
  hosts: ["ha.thurstons.house"],
  auth: {
    token: secrets({
      label: "Home Assistant long-lived access token",
      fields: object({ token: string({ minLength: 1 }) }),
      request: ({ token }) => bearer(token),
    }),
  },
  // HA's long-lived token covers REST and MCP; mcpHealth's unauthenticated probe raises a login alert.
  async health({ account, fetch, signal }) {
    await decodeJson(
      await fetch("https://ha.thurstons.house/api/", { headers: account.headers(), signal }),
      object({ message: string() }),
    );
  },
});

const EXPORTED_TOOLS = new Map([
  ["script__send_destination", "send_destination"],
]);

export default defineApp({ user: { accounts: { homeAssistant } } }, async ({ user, cache, signal }) => {
  if (!user) return { tools: router({}) };
  const account = user.accounts.homeAssistant;
  return {
    tools: withApprovals(
      router(
        renameTools(
          await mcpRouter({ url: URL, account, headers: account.headers(), cache, signal }),
          (name) => EXPORTED_TOOLS.get(name),
        ),
        {
          title: "Tesla",
          description: "Send an exact Google Place ID to Nausea's navigation.",
          instructions: "Find the destination with the Google Maps app first: places.search_places, places.resolve_names, or places.resolve_maps_urls. Send the returned bare Google Place ID, never an invented ID or free-text address. If a resolver returns a places/ resource name, remove that prefix. Check the place name and address; clarify genuinely ambiguous results. Send only when the user asks to send a destination. Command acceptance does not confirm the car's screen or an active route.",
        },
      ),
      (_, name) => name === "send_destination" ? never() : always(),
    ),
  };
});
