import { bearer, defineApp, defineProvider, oauth2, router, toolAnnotations, withApprovals } from "apps";
import { mcpHealth, mcpRouter } from "apps/mcp";
import { always } from "apps/operations/approval";

const HOST = "mcp.prusa3d.com";
const ENDPOINT = `https://${HOST}/mcp`;

const prusa = defineProvider({
  name: "Prusa",
  hosts: [HOST],
  auth: {
    oauth: oauth2({
      discover: ENDPOINT,
      request: ({ access_token }) => bearer(access_token),
    }),
  },
  health: (check) => mcpHealth(check, {
    url: ENDPOINT,
    headers: check.account.headers(),
  }),
});

export default defineApp({ user: { accounts: { prusa } } }, async ({ user, cache, signal }) => {
  if (!user) return { tools: router({}) };
  const account = user.accounts.prusa;
  return {
    tools: withApprovals(
      await mcpRouter({ url: ENDPOINT, account, headers: account.headers(), cache, signal }),
      (tool) => (toolAnnotations(tool)?.readOnlyHint === true ? undefined : always()),
    ),
  };
});
