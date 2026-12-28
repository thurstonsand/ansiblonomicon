import {
  ProviderError,
  accountRouter,
  array,
  bearer,
  boolean,
  decodeJson,
  defineApp,
  defineProvider,
  header,
  json,
  jsonSchema,
  number,
  object,
  plain,
  query,
  renameTools,
  router,
  secrets,
  string,
  withApprovals,
  type QueryContext,
  type Schema,
} from "apps";
import { mcpHealth, mcpRouter } from "apps/mcp";
import { always, never, type Approval } from "apps/operations/approval";

const ORIGIN = "https://trmnl.com";
const HOST = new URL(ORIGIN).host;
const MCP_URL = `${ORIGIN}/mcp`;

const plugin = defineProvider({
  name: "TRMNL plugin",
  hosts: [HOST],
  auth: {
    mcpKey: secrets({
      label: "Plugin MCP API key",
      fields: object({
        key: string({
          minLength: 1,
          title: "MCP API key",
          description:
            "Open the private plugin's settings on TRMNL ([Parcel's](https://trmnl.com/plugin_settings/257488/edit), for example), then **Advanced → MCP API Key**. Starts with `ps_mcp_`. Each plugin has its own key; name the account after the plugin.",
        }),
      }),
      request: ({ key }) => bearer(key),
    }),
  },
  health: (check) => mcpHealth(check, { url: MCP_URL, headers: check.account.headers() }),
});

const trmnlAccount = defineProvider({
  name: "TRMNL account",
  hosts: [HOST],
  auth: {
    apiKey: secrets({
      label: "Account API key",
      fields: object({
        key: string({
          minLength: 1,
          title: "Account API key",
          description:
            "Create one under [Account API keys](https://trmnl.com/account) with at least **Read** ticked. Starts with `trmnl_`. The legacy `user_` key and device API keys do not belong here.",
        }),
      }),
      request: ({ key }) => bearer(key),
    }),
  },
  async health({ account, fetch, signal }) {
    await decodeJson(
      await fetch(`${ORIGIN}/api/devices`, { headers: account.headers(), signal }),
      object({ data: array(object({ id: number() })) }),
    );
  },
});

const Screen = object({
  status: number(),
  error: json().optional(),
  image_url: json().optional(),
});

const trmnlDevice = defineProvider({
  name: "TRMNL device",
  hosts: [HOST],
  auth: {
    deviceKey: secrets({
      label: "Device API key",
      fields: object({
        name: plain(
          string({ minLength: 1, title: "Device name", description: "What agents call this device, such as `x` or `og`. Use each name once." }),
        ),
        key: string({
          minLength: 1,
          title: "Device API key",
          description: "On [Devices](https://trmnl.com/devices), edit the device and copy the key under **Developer perks**.",
        }),
      }),
      request: ({ key }) => header("Access-Token", key),
    }),
  },
  async health({ account, fetch, signal }) {
    const screen = await decodeJson(await fetch(`${ORIGIN}/api/display/current`, { headers: account.headers(), signal }), Screen);
    // TRMNL answers an unknown key with HTTP 200 and this body.
    if (screen.error === "Device not found") throw new ProviderError({ reason: "unauthorized" });
  },
});

const requirements = { user: { accounts: { plugin: plugin.many(), device: trmnlDevice.many(), trmnlAccount } } };
type Context = QueryContext<typeof requirements>;

const PLUGIN_TOOLS = {
  DesignSystemTemplateGuideTool: "query",
  DesignSystemReferenceTool: "query",
  RecipesSearchTool: "query",
  RecipesPullMarkupTool: "query",
  MergeVariablesShowTool: "query",
  MarkupsListSizesTool: "query",
  MarkupsReadTool: "query",
  MarkupsVersionsTool: "query",
  MarkupsScreenshotTool: "query",
  IntegrationsLogsTool: "query",
  IntegrationsRefreshDataTool: "mutation",
  AsyncStartTool: "mutation",
  AsyncResultTool: "query",
} as const;

// AsyncStartTool runs another tool by name, so its approval depends on which one.
const asyncApproval: Approval = ({ toolInput }) =>
  toolInput !== null && typeof toolInput === "object" && "tool_name" in toolInput && toolInput.tool_name === "MarkupsScreenshotTool"
    ? "approved"
    : "user-approval";

const pluginApproval = (name: string) => {
  if (name === "IntegrationsRefreshDataTool") return always();
  return name === "AsyncStartTool" ? asyncApproval : never();
};

// TRMNL's device object also carries Bluetooth pairing credentials (`ble_pairing`) and the ID that
// claims a device (`friendly_id`). These schemas are the allowlist that keeps them out of results.
const device = object({
  id: number(),
  name: string(),
  model: string(),
  model_name: string(),
  firmware_version: json(),
  orientation: number(),
  refresh_interval: number(),
  battery_voltage: json(),
  percent_charged: json(),
  rssi: json(),
  sleep_mode_enabled: boolean(),
  sleep_start_time: json(),
  sleep_end_time: json(),
  last_ping_at: json(),
  hardware_last_ping_at: json(),
  current_playlist_item_id: json(),
  current_playlist_item_served_at: json(),
});

const playlistItem = object({
  id: number(),
  device_id: number(),
  plugin_setting_id: json(),
  mashup_id: json(),
  row_order: number(),
  visible: boolean(),
  duration: json(),
  rendered_at: json(),
  presentation: object({
    title: string(),
    status: object({ kind: string(), label: string() }),
    schedule: json(),
  }),
});

const pluginSetting = object({
  id: number(),
  name: string(),
  plugin_id: number(),
  strategy: json(),
  state: string(),
  error_message: json(),
  error_retry_count: number(),
  refresh_interval: json(),
});

const logs = object({
  logs: array(
    object({
      event_id: string(),
      ts: string(),
      source: string(),
      level: string(),
      plugin_setting_id: json(),
      mashup_id: json(),
      dump: json(),
    }),
  ),
  more: boolean(),
});

const timeline = object({
  date: string(),
  zone: string(),
  available: boolean(),
  truncated: boolean(),
  recorded: array(
    object({
      at: string(),
      name: json(),
      outcome: json(),
      leading: object({
        event_type: string(),
        source_type: string(),
        source_id: json(),
        playlist_item_id: json(),
        status: string(),
        skip_reason: string(),
        failure_reason: string(),
        error: string(),
        duration_ms: json(),
      }),
    }),
  ),
  expected: array(
    object({ at: string(), name: json(), playlist_item_id: json(), reason: json(), refresh_seconds: json(), render_at: json() }),
  ),
});

const forecast = object({
  steps: array(
    object({ at: string(), name: json(), playlist_item_id: json(), reason: json(), refresh_seconds: json(), render_at: json() }),
  ),
});

const deviceId = number({ description: "Device id from list_devices." });

const accountGet = async <T>(ctx: Context, path: string, data: Schema<T>, params: Record<string, string | number | undefined> = {}) => {
  const search = new URLSearchParams(
    Object.entries(params).flatMap(([name, value]) => (value === undefined ? [] : [[name, String(value)]])),
  );
  const response = await ctx.fetch(`${ORIGIN}/api${path}?${search}`, {
    headers: ctx.user.accounts.trmnlAccount.headers(),
    signal: ctx.signal,
  });
  return (await decodeJson(response, object({ data }))).data;
};

const accountTools = router(
  {
    list_devices: query(
      { description: "List the account's TRMNL devices with their model, battery, check-in and current playlist item.", input: object({}) },
      (ctx: Context) => accountGet(ctx, "/devices", array(device)),
    ),
    get_device: query(
      { description: "Read one TRMNL device.", input: object({ device_id: deviceId }) },
      (ctx: Context, { device_id }) => accountGet(ctx, `/devices/${device_id}`, device),
    ),
    get_device_logs: query(
      {
        description: "Read what a device reported and what rendering for it logged, newest first.",
        input: object({
          device_id: deviceId,
          level: string({ description: "debug, info, warn or error." }).optional(),
          source: string({ description: "device, plugin, custom_plugin, private_plugin, mashup or support." }).optional(),
          limit: number({ description: "1 to 100, default 20." }).optional(),
          before_ts: string({ description: "ts of the last log you have, to read older ones. Send before_event_id too." }).optional(),
          before_event_id: string().optional(),
        }),
      },
      (ctx: Context, { device_id, ...params }) => accountGet(ctx, `/devices/${device_id}/logs`, logs, params),
    ),
    get_device_timeline: query(
      {
        description: "Read one day of a device: the renders and check-ins it recorded and, for today, the check-ins expected.",
        input: object({
          device_id: deviceId,
          date: string({ description: "ISO 8601 date in the account's time zone, default today." }).optional(),
          source: string({ description: "Only one source, such as PluginSetting:257488 or Mashup:12." }).optional(),
        }),
      },
      (ctx: Context, { device_id, ...params }) => accountGet(ctx, `/devices/${device_id}/timeline`, timeline, params),
    ),
    get_device_forecast: query(
      {
        description: "Simulate a device's coming check-ins and what each will show.",
        input: object({ device_id: deviceId, hours: number({ description: "1 to 48, default 24." }).optional() }),
      },
      (ctx: Context, { device_id, ...params }) => accountGet(ctx, `/devices/${device_id}/forecast`, forecast, params),
    ),
    get_playlist_coverage: query(
      { description: "Find the times of the week when a device's playlist shows nothing.", input: object({ device_id: deviceId }) },
      (ctx: Context, { device_id }) => accountGet(ctx, `/devices/${device_id}/coverage`, json()),
    ),
    list_playlist: query(
      {
        description: "List one device's playlist items: what each shows, whether it is visible, and when it last rendered.",
        input: object({ device_id: deviceId }),
      },
      (ctx: Context, { device_id }) => accountGet(ctx, `/devices/${device_id}/playlist_items`, array(playlistItem)),
    ),
    get_playlist_item_schedule: query(
      {
        description: "Read when one playlist item is allowed to display.",
        input: object({ playlist_item_id: number({ description: "Item id from list_playlist." }) }),
      },
      (ctx: Context, { playlist_item_id }) => accountGet(ctx, `/playlists/items/${playlist_item_id}/schedule`, json()),
    ),
    list_plugins: query(
      {
        description: "List every plugin instance on the account with its id, health and last error, including ones without a key in this app.",
        input: object({}),
      },
      (ctx: Context) => accountGet(ctx, "/plugin_settings", array(pluginSetting)),
    ),
    list_firmware: query(
      { description: "List the latest stable firmware version for each device model.", input: object({}) },
      (ctx: Context) => accountGet(ctx, "/firmware", array(object({ model: string(), label: string(), latest: string() }))),
    ),
  },
  { title: "TRMNL account", description: "Read the account's devices, playlists, schedules and plugin health." },
);

const currentScreen = (devices: readonly string[]) =>
  query(
    {
      description: "See the exact image a device is showing now. It does not advance the playlist. Limited to 6 calls a minute per device.",
      input: object({ device: jsonSchema({ type: "string", enum: devices }) }),
    },
    async (ctx: Context, input) => {
      const account = ctx.user.accounts.device.find(({ fields }) => fields.name === input.device)!;
      const screen = await decodeJson(
        await ctx.fetch(`${ORIGIN}/api/display/current`, { headers: account.headers(), signal: ctx.signal }),
        Screen,
      );
      if (typeof screen.image_url !== "string") throw new Error(`TRMNL has no current screen for ${account.fields.name} (status ${screen.status}).`);
      const image = await ctx.fetch(screen.image_url, { signal: ctx.signal });
      if (!image.ok) throw new Error(`Downloading the screen failed with HTTP ${image.status}.`);
      const bytes = new Uint8Array(await image.arrayBuffer());
      return {
        type: "image",
        mimeType: image.headers.get("content-type") ?? "image/png",
        data: btoa(Array.from(bytes, (byte) => String.fromCharCode(byte)).join("")),
      };
    },
  );

export default defineApp(requirements, async ({ user, cache, signal }) => {
  if (!user) return { tools: router({}) };
  const devices = user.accounts.device.map(({ fields }) => fields.name);
  return {
    tools: router({
      ...(devices.length > 0 ? { current_screen: currentScreen(devices) } : {}),
      account: accountTools,
      // Replacing the metadata also drops TRMNL's own instructions, which direct agents to write hosted markup.
      plugin: router(
        await accountRouter(
          user.accounts.plugin,
          async (account) =>
            withApprovals(
              renameTools(
                await mcpRouter({ url: MCP_URL, account, headers: account.headers(), cache, signal }, PLUGIN_TOOLS),
                (name) => (Object.hasOwn(PLUGIN_TOOLS, name) ? name : undefined),
              ),
              (_, name) => pluginApproval(name),
            ),
          { signal },
        ),
        {
          title: "TRMNL plugins",
          description: "TRMNL design references and recipes, and each private plugin's live data, markup, logs, screenshots and refresh.",
          instructions:
            "Each linked account is one private plugin; pick the plugin with accountId. Design references and recipes answer the same for any of them. Markup and settings live in the grand-trmnl repository, so this app cannot write them. Read MergeVariablesShowTool before relying on a variable name. MarkupsScreenshotTool renders the markup hosted on TRMNL, not local edits, and spends the account's hourly render allowance. A screenshot or refresh answers a job_id: poll AsyncResultTool with it until the job completes. Start a refresh through AsyncStartTool only when its source needs more than 15 seconds. Refreshes ask for approval and are limited to 12 an hour for each plugin.",
        },
      ),
    }),
  };
});
