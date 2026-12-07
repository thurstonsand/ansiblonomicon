import {
  ProviderError,
  basic,
  bearer,
  boolean,
  decodeJson,
  defineApp,
  defineProvider,
  header,
  mutation,
  oauth2,
  object,
  plain,
  router,
  secrets,
  string,
  toolAnnotations,
  withApprovals,
  type MutationContext,
} from "apps";
import { mcpHealth, mcpRouter } from "apps/mcp";
import { always } from "apps/operations/approval";

const PRUSA_HOST = "mcp.prusa3d.com";
const PRUSA_ENDPOINT = `https://${PRUSA_HOST}/mcp`;
const NURB_HOST = "nurb.thurstons.house";
const NURB_ENDPOINT = `https://${NURB_HOST}/mcp`;
const BRIDGE_HOST = "pod153-mcp.thurstons.house";
const BRIDGE_BASE = `https://${BRIDGE_HOST}`;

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
  health: (check) =>
    mcpHealth(check, {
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

const prusaLink = defineProvider({
  name: "PrusaLink on pod153",
  hosts: [BRIDGE_HOST],
  auth: {
    credentials: secrets({
      label: "Cloudflare Access service token and PrusaLink credentials",
      fields: object({
        cf_access_client_id: string({ minLength: 1 }),
        cf_access_client_secret: string({ minLength: 1 }),
        username: plain(string({ minLength: 1, title: "PrusaLink username", description: "Usually `maker`." })),
        password: string({ minLength: 1, title: "PrusaLink password" }),
      }),
      request: ({ cf_access_client_id, cf_access_client_secret, username, password }) => [
        header("CF-Access-Client-Id", cf_access_client_id),
        header("CF-Access-Client-Secret", cf_access_client_secret),
        basic(username, password),
      ],
    }),
  },
  async health({ account, fetch, signal }) {
    const response = await fetch(`${BRIDGE_BASE}/prusa/health`, {
      method: "POST",
      redirect: "manual",
      signal,
      headers: { ...account.headers(), "content-type": "application/json" },
      body: "{}",
    });
    if (response.status === 403 || (response.status >= 300 && response.status < 400)) {
      throw new ProviderError({ reason: "unauthorized", status: response.status });
    }
    await decodeJson(response, object({ serial: string() }));
  },
});

const requirements = {
  app: { accounts: { nurb, prusaLink } },
  user: { accounts: { prusa } },
};
type Context = MutationContext<typeof requirements>;

const uploadGcode = mutation(
  {
    description:
      "Returns a one-use curl command to upload a locally sliced .bgcode or .gcode file to the printer's /usb/ drive without starting the print. " +
      "Expires in ten minutes, up to 100 MiB. Pass the returned `path` (e.g. `/usb/FILE~1.BGC`) to `prusa3d.printer_print_file` to start printing.",
    input: object({
      filename: string({
        minLength: 1,
        description: "Bare .bgcode or .gcode filename using letters, digits, '.', '_' or '-'.",
      }),
      overwrite: boolean({
        description: "Overwrite an existing file of the same name on /usb/. Defaults to true.",
      }).optional(),
    }),
    approval: always(),
  },
  async (ctx: Context, input) => {
    const response = await ctx.fetch(`${BRIDGE_BASE}/prusa/upload-links`, {
      method: "POST",
      redirect: "manual",
      signal: ctx.signal,
      headers: { ...ctx.app.accounts.prusaLink.headers(), "content-type": "application/json" },
      body: JSON.stringify({ filename: input.filename, overwrite: input.overwrite ?? true }),
    });
    if (response.status === 403 || (response.status >= 300 && response.status < 400)) {
      throw new ProviderError({ reason: "unauthorized", status: response.status });
    }
    const link = await decodeJson(response, object({ token: string() }));
    return `curl -sS --fail-with-body -T <path to ${input.filename}> '${BRIDGE_BASE}/transfers/${link.token}'`;
  },
);

export default defineApp(requirements, async ({ app, user, cache, signal }) => {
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

  if (!user) return { tools: router({ nurb: await nurbPromise, upload_gcode: uploadGcode }) };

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
      upload_gcode: uploadGcode,
    }),
  };
});
