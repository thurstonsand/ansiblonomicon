import {
  agentKind,
  bool,
  type Context,
  type JsonObject,
  obj,
  opt,
  str,
} from "@earendil-works/pi-roam/v1";
import type { ExecutionEnv, PromptSection } from "@earendil-works/pi-roam/v1/worker";
import { answered, defineTool } from "@earendil-works/pi-roam/v1/worker/harness";
import { type AgentProfile, parseProfile } from "./profile.ts";

const PROFILES = "~/.pi/agent/agents";

type Provider = { provider: string; models: { model: string }[] };
type Thing = { thing: string; kind: string };

function getOrThrow<T>(result: { ok: true; value: T } | { ok: false; error: Error }): T {
  if (!result.ok) throw result.error;
  return result.value;
}

async function profileFiles(env: ExecutionEnv, ctx: Context) {
  const dir = getOrThrow(await env.absolutePath(PROFILES, ctx));
  if (!getOrThrow(await env.exists(dir, ctx))) return [];
  return getOrThrow(await env.listDir(dir, ctx))
    .filter((file) => file.name.endsWith(".md"))
    .map((file) => ({ name: file.name.slice(0, -".md".length), path: file.path }))
    .sort((a, b) => a.name.localeCompare(b.name));
}

async function readProfile(
  env: ExecutionEnv,
  file: { name: string; path: string },
  ctx: Context,
): Promise<AgentProfile> {
  return parseProfile(file.name, getOrThrow(await env.readTextFile(file.path, ctx)));
}

export function agentsSection(): PromptSection {
  return {
    key: "agent_profiles",
    async render({ env }, ctx) {
      if (!env) return undefined;
      const lines = await Promise.all(
        (await profileFiles(env, ctx)).map(async (file) => {
          try {
            const { name, description } = await readProfile(env, file, ctx);
            return `- ${name}: ${description}`;
          } catch (error) {
            return `- ${file.name}: unusable, ${(error as Error).message}`;
          }
        }),
      );
      if (lines.length === 0) return undefined;
      return `Named agents the main agent can start from a script with agents__start, each with its own instructions and model:\n\n${lines.join("\n")}`;
    },
  };
}

export const startAgent = defineTool({
  name: "agents__start",
  scope: "main",
  description:
    "Starts a named agent (`agent` from the agent_profiles section) as a subagent on `task`, with that agent's instructions, model and thinking level. `task` is all it knows of this conversation. Its report comes back later as a message; with `wait` the call resolves with it as `text` instead.",
  parameters: obj({
    agent: str({ min: 1 }),
    name: str({ min: 1 }),
    task: str({ min: 1 }),
    wait: opt(bool()),
  }),
  structuredOutputSchema: obj({ name: str(), text: opt(str()) }),
  async execute({ agent, name, task, wait }, api, ctx) {
    if (!api.env)
      throw new Error("Choose a working folder: agent profiles are read on its machine.");
    const files = await profileFiles(api.env, ctx);
    const file = files.find((candidate) => candidate.name === agent);
    if (!file) {
      throw new Error(
        `No agent ${agent}; there are ${files.map((f) => f.name).join(", ") || "none"}.`,
      );
    }
    const profile = await readProfile(api.env, file, ctx);

    async function call<T>(tool: string, args: JsonObject): Promise<T> {
      const reply = await api.executeTool(tool, args, ctx);
      if (reply.isError) throw new Error(reply.diagnostics.map((d) => d.message).join("\n"));
      return reply.structuredOutput as T;
    }
    const [providers, things] = await Promise.all([
      call<Provider[]>("pi__providers__model_provider__models", {}),
      call<Thing[]>("pi__things__workspace__things", {}),
    ]);
    // Pi's provider ids are a part of the matching Roam kind: `openai` in `pi__providers__openai`.
    const offering = new Set(
      things
        .filter(({ kind }) => kind.split("__").includes(agentKind(profile.provider)))
        .map(({ thing }) => thing),
    );
    const provider = providers.find(
      (row) =>
        offering.has(row.provider) && row.models.some(({ model }) => model === profile.model),
    );
    if (!provider) {
      throw new Error(
        `${agent} runs on ${profile.provider}/${profile.model}, which isn't offered here.`,
      );
    }

    const spawned = await call<{ text?: string; error?: string; note?: string }>(
      "pi__subagents__tools__spawn",
      {
        name,
        task: `${profile.instructions}\n\n## Task\n\n${task}`,
        model: { provider: provider.provider, model: profile.model, thinking: profile.thinking },
        ...(wait ? { once: true } : {}),
      },
    );
    // Without a fork, a note only ever says that the task was not sent.
    const failure = spawned.error ?? spawned.note;
    if (failure !== undefined) throw new Error(failure);
    const { text } = spawned;
    return text === undefined ? answered({ name }) : answered({ name, text });
  },
});
