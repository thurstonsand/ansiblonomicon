import { existsSync, readFileSync, realpathSync, statSync } from "node:fs";
import { dirname, join, sep } from "node:path";
import { DEFAULT_MAX_DEPTH } from "./load.js";
import { collectContextFiles } from "./local.js";
import { renderBlocks } from "./render.js";

function projectDirectories(cwd: string): string[] {
  const directories = [];
  for (let dir = cwd; ; dir = dirname(dir)) {
    directories.unshift(dir);
    if (existsSync(join(dir, ".git"))) return directories;
    if (dirname(dir) === dir) return [cwd];
  }
}

async function context(cwd: string, codex: boolean): Promise<string> {
  const directories = projectDirectories(realpathSync(cwd));
  const scope = directories[0];
  const names = codex ? ["AGENTS.override.md", "AGENTS.md"] : ["AGENTS.md"];
  const roots = [];
  for (const dir of directories) {
    for (const name of names) {
      const path = join(dir, name);
      if (!existsSync(path) || !realpathSync(path).startsWith(scope + sep)) continue;
      if (!statSync(path).isFile()) continue;
      const content = readFileSync(path, "utf8");
      if (!content.trim()) continue;
      roots.push({ path, content });
      break;
    }
  }
  return renderBlocks(
    await collectContextFiles(roots, roots, DEFAULT_MAX_DEPTH, { notify: console.error }, scope),
  );
}

const input = JSON.parse(readFileSync(0, "utf8"));
const codex = input.hook_event_name === "SessionStart";
if (!codex && input.hookEventName !== "SessionStart") throw new Error("Expected SessionStart");
if (input.cwd) {
  const text = await context(input.cwd, codex);
  if (text) {
    const output = codex
      ? { hookSpecificOutput: { hookEventName: "SessionStart", additionalContext: text } }
      : { injectSteps: [{ systemMessage: { systemMessage: text } }] };
    console.log(JSON.stringify(output));
  }
}
