import { readFileSync } from "node:fs";
import { homedir } from "node:os";
import { join } from "node:path";
import { contribute, defineFacet } from "@earendil-works/pi-roam/v1";
import { Http, makeThing, PublicAddresses, Things } from "@earendil-works/pi-roam/v1/server";
import { SshHost } from "@earendil-works/pi-roam/v1/ssh";
import { bunker } from "./plugin.ts";

const PUBLIC_HOST = "roam.thurstons.house";
const SSH_MACHINES = ["pod153"];

function pinnedKeys(machine: string): string[] {
  const keys = readFileSync(join(homedir(), ".ssh", `${machine}.known_hosts`), "utf8")
    .split("\n")
    .filter((line) => line.startsWith(`${machine} `))
    .map((line) => line.slice(machine.length + 1));
  if (keys.length === 0) throw new Error(`~/.ssh/${machine}.known_hosts has no key for ${machine}`);
  return keys;
}

export default defineFacet((host) => {
  contribute(host, bunker.id("address"), (self) => {
    self.contribute(Http, { hosts: [PUBLIC_HOST] });
    self.contribute(PublicAddresses, { kind: "host", origin: `https://${PUBLIC_HOST}` });
  });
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
});
