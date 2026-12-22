export type AgentProfile = {
  name: string;
  description: string;
  provider: string;
  model: string;
  thinking: string;
  instructions: string;
};

/** Reads an agent profile as agent-harness renders it for Pi: one `key: value` per line, plain or JSON-quoted. */
export function parseProfile(name: string, text: string): AgentProfile {
  const [, head, body] = /^---\n(.*?)\n---\n(.*)$/s.exec(text) ?? [];
  if (head === undefined || body === undefined) throw new Error("it has no frontmatter");
  const fields = new Map(
    head.split("\n").map((line) => {
      const [, key, value] = /^([A-Za-z]+): +(.+)$/.exec(line) ?? [];
      if (key === undefined || value === undefined) throw new Error(`cannot read "${line}"`);
      return [key, value.startsWith('"') ? (JSON.parse(value) as string) : value];
    }),
  );
  const field = (key: string) => {
    const value = fields.get(key);
    if (value === undefined) throw new Error(`it has no ${key}`);
    return value;
  };
  const [, provider, model] = /^([^/]+)\/(.+)$/.exec(field("model")) ?? [];
  if (provider === undefined || model === undefined) throw new Error("its model names no provider");
  return {
    name,
    description: field("description"),
    provider,
    model,
    thinking: field("thinkingLevel"),
    instructions: body.trim(),
  };
}
