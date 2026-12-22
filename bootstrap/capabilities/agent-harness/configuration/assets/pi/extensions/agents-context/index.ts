import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";
import { contextFileKind } from "./detect.js";
import { collectContextFiles } from "./local.js";
import { renderBlocks } from "./render.js";
import { type AgentsContextSettings, loadSettings } from "./settings.js";

export default function agentsContext(pi: ExtensionAPI): void {
  let settings: AgentsContextSettings | undefined;

  pi.on("before_agent_start", async (event, ctx) => {
    settings ??= loadSettings(ctx.cwd);

    const contextFiles = event.systemPromptOptions.contextFiles ?? [];
    const rootContextFiles = contextFiles.filter((file) => contextFileKind(file.path));
    if (rootContextFiles.length === 0) return;

    const loaded = await collectContextFiles(
      rootContextFiles,
      contextFiles,
      settings.maxDepth,
      ctx.ui,
    );
    if (loaded.length === 0) return;

    event.systemPromptOptions.sections.agents_context = renderBlocks(loaded).trim();
  });
}
