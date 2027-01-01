import {
  BACKGROUND_CONTEXT,
  type Ctx,
  checkValue,
  idOf,
  obj,
  type PiRoamPrincipal,
  sessionOf,
  sleep,
  ThingsList,
  until,
  Workspace,
  withAbortSignal,
  withTicks,
} from "@earendil-works/pi-roam/v1";
import { builtInKindOf, ModelId } from "@earendil-works/pi-roam/v1/providers";
import { makeWorkspace, type ServerRuntime, Things } from "@earendil-works/pi-roam/v1/server";
import { AgentKind, SessionControl, SessionWorkspace } from "@earendil-works/pi-roam/v1/sessions";
import { bunker } from "./plugin.ts";

export const OpenAI = builtInKindOf("openai")!;
const Args = obj({ model: ModelId });
const ANSWER_MS = 3 * 60 * 1000;
const REMOVE_MS = 30 * 1000;

/** Waits for the session's first answer; throws the reason its run failed. */
async function answered(session: ReturnType<typeof sessionOf>, ctx: Ctx<PiRoamPrincipal>) {
  const control = await ctx.get(SessionControl, { session });
  const things = await ctx.get(ThingsList, { workspace: session, kind: AgentKind.name, from: "" });
  const { rows } = await until(things.list, (list) => list.rows.length > 0, ctx);
  const agent = await ctx.get(AgentKind.contract, { workspace: session, thing: idOf(AgentKind, rows[0]!)! });
  await control.send(
    {
      author: { kind: "plugin", plugin: bunker.name, name: "Sign-in check" },
      text: "Reply with the word ok. Use no tools.",
      requestId: `sign-in:${session}`,
    },
    ctx,
  );
  for (;;) {
    if ((await control.answer({ entries: 5 }, ctx)).answers.length > 0) return;
    const conversations = await until(agent.conversations, () => true, ctx);
    for (const { run } of conversations.rows) {
      if (run.kind === "failed") throw new Error(run.detail ?? run.reason);
      if (run.kind === "stopped") throw new Error(`the run was stopped: ${run.reason ?? "no reason given"}`);
    }
    await sleep(1000, ctx);
  }
}

/**
 * Sends one request to `model` on every ChatGPT sign-in, in a private session it then removes. Roam renews a sign-in
 * only for a request, and with model overrides, as `codex-windows` sets, the request must name its model's revision,
 * which Roam gives only to a session's worker.
 */
export async function renewSignIns(args: unknown, runtime: ServerRuntime, ctx: Ctx<PiRoamPrincipal>) {
  const issue = checkValue(Args, args);
  if (issue) throw new Error(`renew-sign-in: ${issue}`);
  const { model } = args as { model: ModelId };
  const things = await ctx.get(Things, {});
  const workspace = await things.pi({}, ctx);
  const by = { kind: "person", person: await things.owner({}, ctx) } as const;
  const listed = await ctx.get(ThingsList, { workspace, kind: OpenAI.name, from: "" });
  const { rows } = await until(listed.list, () => true, ctx);
  const renewed: string[] = [];
  for (const row of rows) {
    const { name } = row;
    const provider = idOf(OpenAI, row)!;
    const ref = await ctx.get(OpenAI.contract, { workspace, thing: provider });
    const { method } = ref.info.value;
    ref.release();
    if (method !== "oauth") continue;
    const made = await makeWorkspace(
      things,
      SessionWorkspace,
      {
        workspace,
        by,
        name: `Sign-in check · ${name}`,
        input: {
          model: { provider, model, thinking: "low" },
          shared: false,
          nameFromFirstMessage: false,
        },
      },
      ctx,
    );
    try {
      await runtime.host.root(
        (root) => answered(sessionOf(made.workspace), root),
        withAbortSignal(AbortSignal.timeout(ANSWER_MS), ctx),
      );
    } catch (error) {
      throw new Error(`${name}: ${error instanceof Error ? error.message : error}`, { cause: error });
    } finally {
      await runtime.host.root(
        async (root) => {
          const place = withTicks(await root.get(Workspace, { workspace }), "move")!;
          await place.removeWorkspace({ workspace: made.workspace }, root);
        },
        withAbortSignal(AbortSignal.timeout(REMOVE_MS), BACKGROUND_CONTEXT),
      );
    }
    renewed.push(name);
  }
  if (renewed.length === 0) throw new Error("Roam has no ChatGPT sign-in");
  return renewed;
}
