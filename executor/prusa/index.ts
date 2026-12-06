import { ProviderError, bearer, decodeJson, defineApp, defineProvider, oauth2, object, router, secrets, string, toolAnnotations, withApprovals } from "apps";
import { mcpHealth, mcpRouter } from "apps/mcp";
import { always } from "apps/operations/approval";

const PRUSA_HOST = "mcp.prusa3d.com";
const PRUSA_ENDPOINT = `https://${PRUSA_HOST}/mcp`;
const NURB_HOST = "nurb.thurstons.house";
const NURB_ENDPOINT = `https://${NURB_HOST}/mcp`;

const nurbHeaders = (fields: {
  cf_access_client_id: string;
  cf_access_client_secret: string;
  nurb_token: string;
}) => ({
  "CF-Access-Client-Id": fields.cf_access_client_id,
  "CF-Access-Client-Secret": fields.cf_access_client_secret,
  Authorization: `Bearer ${fields.nurb_token}`,
});

const prusa = defineProvider({
  name: "Prusa",
  hosts: [PRUSA_HOST],
  auth: {
    oauth: oauth2({
      discover: PRUSA_ENDPOINT,
      request: ({ access_token }) => bearer(access_token),
    }),
  },
  health: (check) => mcpHealth(check, {
    url: PRUSA_ENDPOINT,
    headers: check.account.headers(),
  }),
});

const nurb = defineProvider({
  name: "nurb",
  hosts: [NURB_HOST],
  auth: {
    serviceToken: secrets({
      label: "Cloudflare Access service token and nurb MCP token",
      fields: object({
        cf_access_client_id: string({ minLength: 1 }),
        cf_access_client_secret: string({ minLength: 1 }),
        nurb_token: string({ minLength: 1 }),
      }),
    }),
  },
  // Cloudflare Access answers unauthenticated probes with a 302 login redirect, which mcpHealth
  // treats as inconclusive. Probe /mcp initialize directly with redirect: "manual" instead.
  async health({ account, fetch, signal }) {
    const response = await fetch(NURB_ENDPOINT, {
      method: "POST",
      headers: {
        ...nurbHeaders(account.fields),
        "Content-Type": "application/json",
        Accept: "application/json, text/event-stream",
      },
      body: JSON.stringify({
        jsonrpc: "2.0",
        id: 1,
        method: "initialize",
        params: {
          protocolVersion: "2025-03-26",
          capabilities: {},
          clientInfo: { name: "executor-health", version: "1" },
        },
      }),
      redirect: "manual",
      signal,
    });
    if (response.status === 401) {
      throw new ProviderError({ reason: "unauthorized", status: response.status });
    }
    if (response.status === 302 || response.status === 403) {
      throw new ProviderError({ reason: "rejected", status: response.status });
    }
    await decodeJson(response, object({ result: object({ capabilities: object({}) }) }));
  },
});

export default defineApp(
  { app: { accounts: { nurb } }, user: { accounts: { prusa } } },
  async ({ app, user, cache, signal }) => {
    const nurbAccount = app.accounts.nurb;
    const nurbPromise = mcpRouter({
      url: NURB_ENDPOINT,
      account: nurbAccount,
      headers: nurbHeaders(nurbAccount.fields),
      cache,
      signal,
    }).then((tools) =>
      router(tools, {
        title: "nurb",
        description:
          "Parametric CAD workbench on pod153: design guide, parts, builds, composite renders, geometry checks, and STL/STEP export.",
        instructions:
          "Call read_guide before writing any part: it carries the design rules and the vocabulary a part file gets, and a part written without it will be wrong. Every build result carries one composite picture of the part, so look at the picture before you report. The user watches the workbench at https://nurb.thurstons.house/?project=<id>&part=<name> (not http://127.0.0.1:7373), so link that URL and say what changed rather than describing the geometry.",
      }),
    );

    if (!user) return { tools: router({ nurb: await nurbPromise }) };

    const prusaAccount = user.accounts.prusa;
    const [prusa3d, nurbTools] = await Promise.all([
      mcpRouter({
        url: PRUSA_ENDPOINT,
        account: prusaAccount,
        headers: prusaAccount.headers(),
        cache,
        signal,
      }).then((tools) =>
        withApprovals(
          tools,
          (tool) => (toolAnnotations(tool)?.readOnlyHint === true ? undefined : always()),
        ),
      ),
      nurbPromise,
    ]);

    return {
      tools: router({
        prusa3d,
        nurb: nurbTools,
      }),
    };
  },
);
