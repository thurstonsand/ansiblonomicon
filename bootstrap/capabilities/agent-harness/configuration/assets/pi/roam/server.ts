import { homedir } from "node:os";
import { join } from "node:path";
import { checkValue, defineFacet } from "@earendil-works/pi-roam/v1";
import { admitOwner, thingServer } from "@earendil-works/pi-roam/v1/server";
import { BudgetClient } from "./budget-client.ts";
import { Budget, Codex, CodexKind } from "./contract.ts";
import { isJsonObject, readJsonFile } from "./json-file.ts";
import { pilot } from "./plugin.ts";
import { type CodexSettings, DEFAULT_CODEX_SETTINGS } from "./request.ts";

const value = pilot.thingValue(CodexKind, "settings", {
  version: 1,
  schema: Codex,
  empty: DEFAULT_CODEX_SETTINGS,
});

export default defineFacet((host) => {
  const agentDir = join(homedir(), ".pi/agent");
  const settings = readJsonFile(join(agentDir, "settings.json"));
  thingServer(host, CodexKind, {
    values: [value],
    implement: ({ thing, self }) => {
      const current = value.at(self, thing);
      return { codex: () => current.value, save: (next, ctx) => current.update(() => next, ctx) };
    },
    making: async ({ thing, input }, ctx) => {
      const initial = input.codex ?? settings?.codex ?? DEFAULT_CODEX_SETTINGS;
      const issue = checkValue(Codex, initial);
      if (issue) throw new Error(`settings.codex: ${issue}`);
      await value.start(thing, initial as CodexSettings, ctx);
    },
  });
  const custom = settings?.powerlineCustom;
  const budget = isJsonObject(custom) ? custom.budget : undefined;
  const client =
    isJsonObject(budget) && typeof budget.url === "string"
      ? new BudgetClient(agentDir, budget.url, undefined)
      : undefined;
  host.serve(
    Budget,
    () => {
      return {
        async budget() {
          if (!client) return { label: "", detail: "" };
          const status = await client.getBudgetStatus();
          if (!status) return { label: "–", detail: "Budget unavailable" };
          return {
            label: `${Math.round(status.percentUsed)}%`,
            detail: `Budget: $${status.spentUsd.toFixed(2)} / $${status.budgetUsd} · ${status.windowDays}d`,
          };
        },
      };
    },
    { admit: admitOwner },
  );
});
