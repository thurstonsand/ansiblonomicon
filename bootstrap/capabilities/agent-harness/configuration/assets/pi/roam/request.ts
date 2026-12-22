export const VERBOSITY_VALUES = ["low", "medium", "high"] as const;
export const REASONING_SUMMARY_VALUES = ["auto", "concise", "detailed", "off"] as const;

export type CodexSettings = {
  fast: boolean;
  verbosity: (typeof VERBOSITY_VALUES)[number];
  reasoningSummary: (typeof REASONING_SUMMARY_VALUES)[number];
};

export const DEFAULT_CODEX_SETTINGS: CodexSettings = {
  fast: false,
  verbosity: "low",
  reasoningSummary: "auto",
};

export function isObject(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

type ResponsesPayload = Record<string, unknown> & {
  reasoning?: unknown;
  service_tier?: unknown;
  text?: unknown;
};

/**
 * Verbosity, reasoning summaries and priority service are Responses-API knobs,
 * not Codex-provider knobs: any model reached over that wire takes them.
 */
const CODEX_SETTINGS_APIS: ReadonlySet<string> = new Set([
  "openai-responses",
  "openai-codex-responses",
]);

export function shouldApplyCodexSettings(model: { api: string } | undefined): boolean {
  return model !== undefined && CODEX_SETTINGS_APIS.has(model.api);
}

export function applyCodexRequestSettings(payload: unknown, settings: CodexSettings): unknown {
  if (!isObject(payload)) return payload;

  const text = isObject(payload.text) ? payload.text : {};
  const next: ResponsesPayload = {
    ...payload,
    ...(settings.fast ? { service_tier: "priority" } : {}),
    text: { ...text, verbosity: settings.verbosity },
  };

  if (isObject(payload.reasoning)) {
    next.reasoning = { ...payload.reasoning, summary: settings.reasoningSummary };
  }

  return next;
}
