import { contribute, defineFacet, withTicks } from "@earendil-works/pi-roam/v1";
import { defineExtension, GenerationTask, hook, ToolTask } from "@earendil-works/pi-roam/v1/worker";
import {
  HarnessPlugins,
  type HeldThing,
  HeldThings,
  thingHarness,
} from "@earendil-works/pi-roam/v1/worker/harness";
import { agentsSection, startAgent } from "./agents.ts";
import { contextSection } from "./context.ts";
import { CodexKind } from "./contract.ts";
import { pilot } from "./plugin.ts";
import { applyCodexRequestSettings, shouldApplyCodexSettings } from "./request.ts";
import { timingWarning } from "./timing.ts";

const start = pilot.id("started");
export default defineFacet((host) => {
  contribute(host, pilot.id("worker"), (self) => {
    const held = self.registry(HeldThings);
    thingHarness(self, CodexKind, () => ({}));
    self.contribute(HarnessPlugins, [
      defineExtension({
        name: pilot.id("agent"),
        sections: [contextSection(), agentsSection()],
        tools: [startAgent],
        hooks: [
          hook(GenerationTask, {
            beforeProviderRequest({ model, payload }) {
              if (!shouldApplyCodexSettings(model)) return;
              const nearest = held.value?.things.get(CodexKind.name)?.at(-1) as
                | HeldThing<typeof CodexKind>
                | undefined;
              const codex = nearest && withTicks(nearest.ref, "read")?.codex.value;
              if (codex) return { payload: applyCodexRequestSettings(payload, codex) };
            },
          }),
          hook(ToolTask, {
            async beforeTool(call, api, ctx) {
              if (call.name === "bash") await api.memo(start, api.now(), ctx);
              return undefined;
            },
            async afterTool(call, result, api, ctx) {
              if (call.name !== "bash") return;
              const began = await api.memo<number>(start, ctx);
              if (began === undefined) return;
              const warning = timingWarning((api.now() - began) / 1000);
              if (warning)
                return {
                  ...result,
                  output: [...(result.output ?? []), { type: "text", text: `\n${warning}` }],
                };
            },
          }),
        ],
      }),
    ]);
  });
});
