import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";
import { timingWarning } from "../roam/timing.js";

export default function commandTiming(pi: ExtensionAPI): void {
  pi.on("tool_result", (event) => {
    if (event.toolName !== "bash") return;
    // Pi's bash tool starts this clock at spawn, after permission prompts resolve.
    const seconds = (event.structuredContent as { wall_time_seconds?: number } | undefined)
      ?.wall_time_seconds;
    const message = seconds === undefined ? undefined : timingWarning(seconds);
    if (!message) return;
    pi.sendMessage(
      { customType: "command-timing", content: message, display: false },
      { deliverAs: "steer" },
    );
  });
}
