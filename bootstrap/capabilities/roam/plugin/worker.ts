import {
  BACKGROUND_CONTEXT,
  contribute,
  defineFacet,
  reportError,
  withCancel,
} from "@earendil-works/pi-roam/v1";
import { ModelProvider } from "@earendil-works/pi-roam/v1/providers";
import { HarnessSettings, type RunSettings, thingHarness } from "@earendil-works/pi-roam/v1/worker/harness";
import { type CompactionOverride, compactionOf, type ModelWindow } from "./compaction.ts";
import { bunker } from "./plugin.ts";

export default defineFacet((host) => {
  contribute(host, bunker.id("compaction"), (self) => {
    const settings = self.writable<RunSettings>({});
    self.contribute(HarnessSettings, settings);
    thingHarness(self, ModelProvider, (providers) => ({
      // An `effect` runs once per session; `again` follows each new list of providers.
      again: () => {
        const { context, cancel } = withCancel(BACKGROUND_CONTEXT);
        const byProvider = new Map<string, [string, CompactionOverride][]>();
        const publish = () =>
          settings.set({ compaction: { modelOverrides: Object.fromEntries([...byProvider.values()].flat()) } });
        if (providers.length === 0) publish();
        for (const { thing, kind, ref } of providers) {
          const take = (rows: readonly ModelWindow[]) => {
            byProvider.set(
              thing,
              rows.flatMap((row): [string, CompactionOverride][] => {
                const policy = compactionOf(kind, row);
                return policy === undefined ? [] : [[`${thing}/${row.model}`, policy]];
              }),
            );
            publish();
          };
          const follow = async () => {
            const watch = await ref.models.watch(context);
            if (context.abortSignal?.aborted) return;
            take(watch.value.rows);
            watch.start(async (call) => {
              if (call.kind === "value") take(call.value.rows);
            });
          };
          follow().catch((error: unknown) => {
            if (!context.abortSignal?.aborted) reportError(`bunker: reading ${thing}'s models`, error, context);
          });
        }
        return cancel;
      },
    }));
  });
});
