import {
  type Context,
  isFullPath,
  parentPath,
  type Reference,
  withTicks,
} from "@earendil-works/pi-roam/v1";
import type { AgentsFilesKind } from "@earendil-works/pi-roam/v1/prompt";
import {
  type ExecutionEnv,
  NodeExecutionEnv,
  type PromptSection,
} from "@earendil-works/pi-roam/v1/worker";
import type { Holding } from "@earendil-works/pi-roam/v1/worker/harness";
import { DEFAULT_MAX_DEPTH, type LoadedContextFile, walkContext } from "./load.ts";
import { renderBlocks } from "./render.ts";

const names = ["AGENTS.override.md", "AGENTS.md", "AGENTS.MD", "CLAUDE.md", "CLAUDE.MD"];

// Roam owns the roots. Add only their companions and imports, respecting the same per-place switches.
export function contextSection(holding: () => Holding | undefined | null): PromptSection {
  const server = new NodeExecutionEnv({ cwd: "/" });
  return {
    key: "agents_context",
    async render({ env }, ctx) {
      const held = holding()?.things.get("pi.prompt.agents-files")?.at(-1);
      if (!held) return;
      const read = withTicks(
        held.ref as unknown as Reference<typeof AgentsFilesKind.contract>,
        "read",
      );
      if (!read) return;
      const local = !env || env.id === server.id;
      const sections: LoadedContextFile[] = [];
      if (!local && read.serverGlobal.value)
        sections.push(...(await imports(server, true, false, ctx)));
      sections.push(
        ...(await imports(
          env ?? server,
          local ? read.serverGlobal.value : read.machineGlobal.value,
          !!env && read.workingFolder.value,
          ctx,
        )),
      );
      return renderBlocks(sections).trim() || undefined;
    },
  };
}

async function imports(env: ExecutionEnv, global: boolean, working: boolean, ctx: Context) {
  const folders: string[] = [];
  if (working) {
    const cwd = await env.absolutePath(".", ctx);
    if (cwd.ok) {
      let dir: string | undefined = cwd.value;
      while (dir && dir !== folders[0]) {
        folders.unshift(dir);
        dir = parentPath(dir);
      }
    }
  }
  if (global) {
    const home = await env.absolutePath("~/.config/pi", ctx);
    if (home.ok) folders.unshift(home.value);
  }
  const seen = new Set<string>();
  async function load(dir: string, ref: string) {
    const path = await (isFullPath(ref) || ref.startsWith("~/")
      ? env.absolutePath(ref, ctx)
      : env.joinPath([dir, ref], ctx));
    if (!path.ok) return;
    const real = await env.canonicalPath(path.value, ctx);
    if (!real.ok || seen.has(real.value)) return;
    seen.add(real.value);
    const file = await env.readTextFile(path.value, ctx);
    if (file.ok) return { path: path.value, content: file.value };
  }
  const roots = await Promise.all(
    folders.map(async (dir) => {
      for (const name of names) {
        const root = await load(dir, name);
        if (root) return root;
      }
    }),
  );
  const sections = await walkContext(
    roots.filter((root) => root !== undefined),
    DEFAULT_MAX_DEPTH,
    ({ from, ref }) => {
      const dir = parentPath(from);
      return dir === undefined ? undefined : load(dir, ref);
    },
  );
  ctx.abortSignal?.throwIfAborted();
  return sections;
}
