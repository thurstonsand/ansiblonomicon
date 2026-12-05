import { hostname } from "node:os";
import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";

export default function (pi: ExtensionAPI) {
  if (process.platform === "darwin") {
    pi.registerMcpServer("btt", { url: "http://127.0.0.1:64832/mcp" });
  }
  if (hostname() !== "ML-DFC6YK6VJQ") {
    pi.registerMcpServer("cloudflare-api", {
      url: "https://mcp.cloudflare.com/mcp",
      headers: {
        Authorization: '!echo Bearer $("$HOME/.local/bin/fnox-host" get CLOUDFLARE_API_TOKEN)',
      },
      exposure: "direct",
    });
  }
}
