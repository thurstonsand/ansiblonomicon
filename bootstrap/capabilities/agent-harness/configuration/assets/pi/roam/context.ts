import { type Context, isFullPath, parentPath } from "@earendil-works/pi-roam/v1";
import {
  type ExecutionEnv,
  NodeExecutionEnv,
  type PromptSection,
} from "@earendil-works/pi-roam/v1/worker";
import { DEFAULT_MAX_DEPTH, walkContext } from "./load.ts";
import { renderBlocks } from "./render.ts";

const names = ["AGENTS.override.md", "AGENTS.md", "AGENTS.MD", "CLAUDE.md", "CLAUDE.MD"];

// Replaces Roam's own loader, whose switches must be off. Roam fixes its list of files before a session's first request,
// when it cannot read an SSH machine yet, and so leaves that machine's files out of the first answer.
export function contextSection(): PromptSection {
  const server = new NodeExecutionEnv({ cwd: "/" });
  return {
    key: "agents_context",
    async render({ env }, ctx) {
      return renderBlocks(await contextFiles(env ?? server, !!env, ctx)).trim() || undefined;
    },
  };
}

async function contextFiles(env: ExecutionEnv, working: boolean, ctx: Context) {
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
  const global = await env.absolutePath("~/.config/pi", ctx);
  if (global.ok) folders.unshift(global.value);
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
  const found = await Promise.all(
    folders.map(async (dir) => {
      for (const name of names) {
        const root = await load(dir, name);
        if (root) return root;
      }
    }),
  );
  const roots = found.filter((root) => root !== undefined);
  const imports = await walkContext(roots, DEFAULT_MAX_DEPTH, ({ from, ref }) => {
    const dir = parentPath(from);
    return dir === undefined ? undefined : load(dir, ref);
  });
  ctx.abortSignal?.throwIfAborted();
  return [
    ...roots.map(({ path, content }) => ({
      resolvedPath: path,
      content,
      source: { type: "local" as const, ref: path, from: path },
    })),
    ...imports,
  ];
}
