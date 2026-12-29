interface Env {
  API_KEY?: string;
  API_KEYS?: string;
  CF_ACCESS_CLIENT_ID: string;
  CF_ACCESS_CLIENT_SECRET: string;
}

const ORIGIN = "https://doppelclaude-origin.thurstons.house";

function allowedKeys(env: Env): Set<string> {
  const keys = new Set<string>();
  if (env.API_KEY) keys.add(env.API_KEY);
  if (env.API_KEYS) {
    try {
      const parsed: unknown = JSON.parse(env.API_KEYS);
      if (Array.isArray(parsed)) {
        for (const item of parsed) {
          if (typeof item === "string" && item.trim()) keys.add(item.trim());
        }
      }
    } catch {
      return new Set();
    }
  }
  return keys;
}

function matchedKey(headers: Headers, valid: Set<string>): string | null {
  const xApiKey = headers.get("x-api-key");
  if (xApiKey && valid.has(xApiKey)) return xApiKey;
  const auth = headers.get("Authorization");
  if (auth?.startsWith("Bearer ")) {
    const token = auth.slice(7);
    if (valid.has(token)) return token;
  }
  return null;
}

export default {
  async fetch(request: Request, env: Env): Promise<Response> {
    const valid = allowedKeys(env);
    if (
      valid.size === 0 ||
      !env.CF_ACCESS_CLIENT_ID ||
      !env.CF_ACCESS_CLIENT_SECRET
    ) {
      return new Response("Service unavailable", { status: 503 });
    }

    const callerKey = matchedKey(request.headers, valid);
    if (!callerKey) {
      return new Response("Unauthorized", { status: 401 });
    }

    const url = new URL(request.url);
    if (
      !(request.method === "POST" && url.pathname === "/v1/messages") &&
      !(request.method === "GET" && url.pathname === "/v1/models") &&
      !(request.method === "GET" && url.pathname === "/v1/sdk-models")
    ) {
      return new Response("Not found", { status: 404 });
    }

    const headers = new Headers(request.headers);
    headers.set("Authorization", `Bearer ${callerKey}`);
    headers.delete("x-api-key");
    headers.delete("cookie");
    headers.set("CF-Access-Client-Id", env.CF_ACCESS_CLIENT_ID);
    headers.set("CF-Access-Client-Secret", env.CF_ACCESS_CLIENT_SECRET);
    const response = await fetch(`${ORIGIN}${url.pathname}`, {
      method: request.method,
      headers,
      body: request.body,
      redirect: "manual",
      signal: request.signal,
    });
    const responseHeaders = new Headers(response.headers);
    responseHeaders.set("Cache-Control", "no-store");
    return new Response(response.body, {
      status: response.status,
      statusText: response.statusText,
      headers: responseHeaders,
    });
  },
};
