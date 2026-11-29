import { ProviderError, decodeJson, defineApp, defineProvider, header, object, router, secrets, string, toolAnnotations, withApprovals } from "apps";
import { mcpRouter } from "apps/mcp";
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
  // mcpHealth also probes without credentials and expects a refusal it can read. Cloudflare Access
  // answers that probe with a redirect to its login page, so the check pings the server instead.
  async health({ account, fetch, signal }) {
    const response = await fetch(ENDPOINT, {
      method: "POST",
      redirect: "manual",
      signal,
      headers: { ...account.headers(), "content-type": "application/json", accept: "application/json, text/event-stream" },
      body: JSON.stringify({ jsonrpc: "2.0", id: 1, method: "ping" }),
    });
    if (response.status === 403 || (response.status >= 300 && response.status < 400))
      throw new ProviderError({ reason: "unauthorized", status: response.status });
    await decodeJson(response, object({ jsonrpc: string() }));
  },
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
