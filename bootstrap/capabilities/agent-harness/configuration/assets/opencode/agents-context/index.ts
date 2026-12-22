import { realpathSync } from "node:fs";
import { isAbsolute, sep } from "node:path";
import { Plugin } from "@opencode/plugin";
import { contextFileKind } from "./shared/detect.js";
import { DEFAULT_MAX_DEPTH } from "./shared/load.js";
import { collectContextFiles } from "./shared/local.js";
import { renderBlocks } from "./shared/render.js";

export default Plugin.define({
  id: "agents-context",
  async setup(ctx) {
    const scope = realpathSync(ctx.location.project.directory);
    await ctx.session.hook("context", async (event) => {
      // OpenCode groups the ambient files in a single core/instructions entry.
      const files = event.system
        .flatMap((part) => part.metadata?.experimental?.instructions ?? [])
        .filter(({ key }) => key === "core/instructions")
        .flatMap(({ text }) => text.split(/^Instructions from: (?=\/|[A-Za-z]:\\)/m).slice(1))
        .map((block) => {
          const [path, ...lines] = block.split("\n");
          return { path, content: lines.join("\n") };
        })
        .filter((file) => isAbsolute(file.path));
      const roots = files.filter(
        (file) => file.path.startsWith(scope + sep) && contextFileKind(file.path),
      );
      const loaded = await collectContextFiles(
        roots,
        files,
        DEFAULT_MAX_DEPTH,
        { notify: (message) => console.warn(message) },
        scope,
      );
      if (loaded.length) event.system.push({ type: "text", text: renderBlocks(loaded) });
    });
  },
});
