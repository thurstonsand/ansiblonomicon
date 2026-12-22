import { readFileSync } from "node:fs";
import { homedir } from "node:os";
import { join } from "node:path";
import { contribute, defineFacet, reportError, sleep, until } from "@earendil-works/pi-roam/v1";
import { ModelProvider, SessionModels } from "@earendil-works/pi-roam/v1/providers";
import { makeThing, thingAs, Things } from "@earendil-works/pi-roam/v1/server";
import { SshHost } from "@earendil-works/pi-roam/v1/ssh";
import { bunker } from "./plugin.ts";

const SSH_MACHINES = ["pod153"];
const DAY = 24 * 60 * 60 * 1000;

function pinnedKeys(machine: string): string[] {
  const keys = readFileSync(join(homedir(), ".ssh", `${machine}.known_hosts`), "utf8")
    .split("\n")
    .filter((line) => line.startsWith(`${machine} `))
    .map((line) => line.slice(machine.length + 1));
  if (keys.length === 0) throw new Error(`~/.ssh/${machine}.known_hosts has no key for ${machine}`);
  return keys;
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
            reportError(`bunker: ${provider.info.value.providerName}'s sign-in was not renewed`, error, ctx);
          } finally {
            provider.release();
          }
        }
        await sleep(DAY, ctx);
      }
    });
  });
});
