import { defineApp, defineProvider, header, object, router, secrets, string, withApprovals } from "apps";
import { mcpHealth, mcpRouter } from "apps/mcp";
import { always } from "apps/operations/approval";

const HOST = "eight-sleep.thurstons.house";
const url = `https://${HOST}/mcp`;

const eightSleep = defineProvider({
  name: "Eight Sleep on pod042",
  hosts: [HOST],
  auth: {
    serviceToken: secrets({
      label: "Cloudflare Access and Eight Sleep bridge tokens",
      fields: object({
        cf_access_client_id: string({ minLength: 1 }),
        cf_access_client_secret: string({ minLength: 1 }),
        proxy_token: string({ minLength: 1 }),
      }),
      request: ({ cf_access_client_id, cf_access_client_secret, proxy_token }) => [
        header("CF-Access-Client-Id", cf_access_client_id),
        header("CF-Access-Client-Secret", cf_access_client_secret),
        header("Authorization", `Bearer ${proxy_token}`),
      ],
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
