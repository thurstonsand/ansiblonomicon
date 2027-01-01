import { readFileSync } from "node:fs";
import { homedir } from "node:os";
import { join } from "node:path";
import {
  type Ctx,
  contribute,
  defineFacet,
  idOf,
  type PiRoamPrincipal,
  PluginError,
  reportError,
  sleep,
  ThingsList,
  until,
  Workspace,
  type WorkspaceId,
  withTicks,
} from "@earendil-works/pi-roam/v1";
import { Project } from "@earendil-works/pi-roam/v1/coding";
import { builtInKindOf, ModelProvider, SessionModels } from "@earendil-works/pi-roam/v1/providers";
import { makeThing, thingAs, Things } from "@earendil-works/pi-roam/v1/server";
import { SessionDefaultsKind } from "@earendil-works/pi-roam/v1/sessions";
import { SshHost } from "@earendil-works/pi-roam/v1/ssh";
import { bunker } from "./plugin.ts";

const SSH_MACHINES = ["pod153"];
const DAY = 24 * 60 * 60 * 1000;
const OpenAI = builtInKindOf("openai")!;

/** The context window Codex gives each model on the ChatGPT plan, from the list it last fetched. */
function codexWindows(): Map<string, number> {
  const { models } = JSON.parse(readFileSync(join(homedir(), ".codex/models_cache.json"), "utf8")) as {
    models: { slug: string; context_window: number }[];
  };
  return new Map(
    models.map(({ slug, context_window }) => {
      if (!Number.isInteger(context_window) || context_window <= 0)
        throw new Error(`Codex's model list gives ${slug} the context window ${context_window}`);
      return [slug, context_window];
    }),
  );
}

function pinnedKeys(machine: string): string[] {
  const keys = readFileSync(join(homedir(), ".ssh", `${machine}.known_hosts`), "utf8")
    .split("\n")
    .filter((line) => line.startsWith(`${machine} `))
    .map((line) => line.slice(machine.length + 1));
  if (keys.length === 0) throw new Error(`~/.ssh/${machine}.known_hosts has no key for ${machine}`);
  return keys;
}

/** The Session defaults made in `workspace` itself. */
async function ownDefaults(workspace: WorkspaceId, ctx: Ctx<PiRoamPrincipal>) {
  const things = await ctx.get(ThingsList, { workspace, kind: SessionDefaultsKind.name, from: "" });
  // A new server is live before it has made its own.
  const { rows } = await until(things.list, (list) => list.rows.some(({ from }) => from === null), ctx);
  const thing = idOf(SessionDefaultsKind, rows.find(({ from }) => from === null)!)!;
  const held = withTicks(await ctx.get(SessionDefaultsKind.contract, { workspace, thing }), "edit");
  if (held === undefined) throw new Error(`no Edit on workspace ${workspace}'s Session defaults`);
  return held;
}

export default defineFacet((host) => {
  contribute(host, bunker.id("machines"), (self) => {
    self.onLive(async (ctx) => {
      const things = await ctx.get(Things, {});
      const workspace = await things.pi({}, ctx);
      // Only an owner may hand out this machine's own SSH setup.
      const by = { kind: "person", person: await things.owner({}, ctx) } as const;
      for (const name of SSH_MACHINES) {
        const input = { address: { host: name }, hostKeys: pinnedKeys(name), signIn: { kind: "system" } } as const;
        // The key makes a rerun answer the machine it made before.
        await makeThing(things, SshHost, { workspace, name, input, by, key: name }, ctx);
      }
    });
  });

  // A project copies the global model when it is made and cannot inherit it, so a later global change would miss it.
  contribute(host, bunker.id("project-models"), (self) => {
    self.onLive(async (ctx) => {
      const things = await ctx.get(Things, {});
      const root = await things.pi({}, ctx);
      const pi = await ctx.get(Workspace, { workspace: root });
      const global = await ownDefaults(root, ctx);
      for (;;) {
        const { model } = global.defaults.value;
        const wanted = JSON.stringify(model);
        const { rows } = await until(pi.children, () => true, ctx);
        for (const { kind, workspace } of rows) {
          if (kind !== Project.name) continue;
          const project = await ownDefaults(workspace, ctx);
          if (JSON.stringify(project.defaults.value.model) !== wanted) await project.setFields({ model }, ctx);
        }
        await until(global.defaults, (defaults) => JSON.stringify(defaults.model) !== wanted, ctx);
      }
    });
  });

  // Roam renews a sign-in only when a request uses it, and OpenAI ends one left 30 days without a renewal.
  contribute(host, bunker.id("sign-ins"), (self) => {
    const asProvider = thingAs(self, ModelProvider);
    self.onLive(async (ctx) => {
      const things = await ctx.get(Things, {});
      const workspace = await things.pi({}, ctx);
      const models = await ctx.get(SessionModels, { workspace, agents: "new" });
      await until(models.complete, (complete) => complete, ctx);
      for (;;) {
        for (const thing of models.providers.value) {
          const provider = await asProvider({ workspace, thing }, ctx);
          try {
            if (provider.info.value.method === "oauth") await provider.authorize!({}, ctx);
          } catch (error) {
            ctx.abortSignal?.throwIfAborted();
            // Roam renews a provider with model overrides, as `codex-windows` gives ChatGPT, only for a model request.
            if (error instanceof PluginError && error.code === "pi.providers.needs-model") continue;
            reportError(`bunker: ${provider.info.value.providerName}'s sign-in was not renewed`, error, ctx);
          } finally {
            provider.release();
          }
        }
        await sleep(DAY, ctx);
      }
    });
  });

  // Roam's catalog gives some ChatGPT models a smaller window than Codex does, and compaction follows the window.
  contribute(host, bunker.id("codex-windows"), (self) => {
    self.onLive(async (ctx) => {
      const things = await ctx.get(Things, {});
      const workspace = await things.pi({}, ctx);
      const listed = await ctx.get(ThingsList, { workspace, kind: OpenAI.name, from: "" });
      for (;;) {
        const windows = codexWindows();
        const { rows } = await until(listed.list, () => true, ctx);
        for (const row of rows) {
          const thing = idOf(OpenAI, row)!;
          const ref = await ctx.get(OpenAI.contract, { workspace, thing });
          try {
            const provider = withTicks(ref, "configure");
            if (provider === undefined) throw new Error(`no Configure on ${row.name}`);
            if (provider.info.value.method !== "oauth") continue;
            const models = await until(provider.models, () => true, ctx);
            for (const { model, contextWindow } of models.rows) {
              const window = windows.get(model);
              if (window === undefined || window === contextWindow) continue;
              await provider.setOverride({ model, patch: { contextWindow: window } }, ctx);
            }
          } finally {
            ref.release();
          }
        }
        await sleep(DAY, ctx);
      }
    });
  });
});
