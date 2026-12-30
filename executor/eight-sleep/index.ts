import { bearer, defineApp, defineProvider, oauth2, router, withApprovals } from "apps";
import { mcpHealth, mcpRouter } from "apps/mcp";
import { always } from "apps/operations/approval";

const HOST = "public-api.8slp.net";
const url = `https://${HOST}/mcp`;

const eightSleep = defineProvider({
  name: "Eight Sleep",
  hosts: [HOST],
  auth: {
    oauth: oauth2({
      discover: url,
      scopes: ["read_sleep", "read_device", "write_device"],
      request: ({ access_token }) => bearer(access_token),
    }),
  },
  health: (check) => mcpHealth(check, { url, headers: check.account.headers() }),
});

const reads = {
  get_sleep_days: "query",
  get_sleep_sessions: "query",
  get_sleep_session: "query",
  get_device_status: "query",
  get_temperature_settings: "query",
  list_alarms: "query",
} as const;

export default defineApp({ user: { accounts: { eightSleep } } }, async ({ user, cache, signal }) => {
  if (!user) return { tools: router({}) };
  const account = user.accounts.eightSleep;
  return {
    tools: withApprovals(
      await mcpRouter({ url, account, headers: account.headers(), cache, signal }, reads),
      (_, name) => Object.hasOwn(reads, name) ? undefined : always(),
    ),
  };
});
