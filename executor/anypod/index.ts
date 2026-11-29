import { defineApp, defineProvider, header, object, router, secrets, string, toolAnnotations, withApprovals } from "apps";
import { mcpHealth, mcpRouter } from "apps/mcp";
import { always } from "apps/operations/approval";

const HOST = "anypod.thurstons.house";
const ENDPOINT = `https://${HOST}/admin/mcp`;

const anypod = defineProvider({
  name: "anypod on pod042",
  hosts: [HOST],
  auth: {
    serviceToken: secrets({
      label: "Cloudflare Access service token",
      fields: object({
        cf_access_client_id: string({ minLength: 1 }),
        cf_access_client_secret: string({ minLength: 1 }),
      }),
      request: ({ cf_access_client_id, cf_access_client_secret }) => [
        header("CF-Access-Client-Id", cf_access_client_id),
        header("CF-Access-Client-Secret", cf_access_client_secret),
      ],
    }),
  },
  health: (check) => mcpHealth(check, { url: ENDPOINT, headers: check.account.headers() }),
});

export default defineApp({ user: { accounts: { anypod } } }, async ({ user, cache, signal }) => {
  if (!user) return { tools: router({}) };
  const account = user.accounts.anypod;
  return {
    tools: withApprovals(
      await mcpRouter({ url: ENDPOINT, account, headers: account.headers(), cache, signal }),
      (tool) => (toolAnnotations(tool)?.readOnlyHint === true ? undefined : always()),
    ),
  };
});
