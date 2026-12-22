# Pilot

Pilot loads the instruction files: the global one in `~/.config/pi`, those from `/` down to the working folder, and their local companions and recursive imports. It reads all of them on the session's machine and none from the server, unless they are the same machine. Turn off all three of Roam's AGENTS.md switches (`pi.prompt.agents-files` in `pi.json`), or each file arrives twice. Roam's own loader leaves an SSH machine's files out of a session's first answer. Only use this plugin with trusted projects: as in Pi, imports may name absolute paths or files in your home directory.

Pilot offers the agent profiles agent-harness deploys to `~/.pi/agent/agents`, such as `code-review` and `oracle`. It lists them in the prompt, and `agents__start` starts one as a Roam subagent with its instructions, model and thinking level. Like the instruction files, profiles come from the session's machine. A profile's `provider/model` matches a Roam model provider by the provider's kind (`openai` is `pi.providers.openai`), and a model Roam doesn't offer fails the start.

The bash timer measures elapsed time between Durable hooks, including any intervening approvals. Commands over a minute get feedback in the tool result.

Global → Codex starts with the service tier, verbosity and reasoning summary that agent-harness writes to `codex` in `~/.pi/agent/settings.json`. Roam stores subsequent edits. In a project's or session's Settings, choose Codex → Override here to start with the inherited choices. Disable here leaves Responses API requests untouched.

The composer footer shows the Git branch (or folder), Codex (⚡ for priority) and the percentage of the owner's budget spent. Hover for the full values. Narrow composers drop the branch first, then show only the budget percentage, then leave the row to Roam.

Roam names a new session from its first message. The separate pi-sessions plugin owns retitling and `/title`.

Roam bundles imports only from inside the plugin. The TUI extensions link here for their shared instruction parser, traversal and rendering, request settings, timing thresholds and budget client. Roam reads files through the session machine's execution environment; the TUI uses the local filesystem.
