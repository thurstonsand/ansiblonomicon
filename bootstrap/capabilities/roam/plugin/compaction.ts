import type { CompactionSettings } from "@earendil-works/pi-roam/v1/worker";

export type CompactionOverride = NonNullable<CompactionSettings["modelOverrides"]>[string];
export type ModelWindow = { model: string; contextWindow: number };

const CLAUDE_AUTO_WINDOW = 400_000;
// Durable's default `reserveTokens`: the room it keeps for the answer.
const RESERVE = 16_384;

/**
 * Compaction that starts where the model's own harness starts it. Durable compacts in the background from
 * `backgroundTokens` below `contextWindow - reserveTokens`, and makes the run wait at that limit.
 */
export function compactionOf(
  kind: string,
  { model, contextWindow }: ModelWindow,
): CompactionOverride | undefined {
  // Claude Code's `auto` starts about 33K below 400K, as Durable's default background margin does.
  if (model.startsWith("claude-") && contextWindow > CLAUDE_AUTO_WINDOW) {
    return { reserveTokens: contextWindow - CLAUDE_AUTO_WINDOW };
  }
  // Codex starts at nine tenths of the window.
  if (kind === "pi.providers.openai") {
    const start = Math.floor((contextWindow * 9) / 10);
    return { reserveTokens: RESERVE, backgroundTokens: Math.max(0, contextWindow - RESERVE - start) };
  }
  return undefined;
}
