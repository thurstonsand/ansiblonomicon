# Bunker

Adds the SSH machines Pi Roam works on, which Roam doesn't take from `pi.json`. [Pi Roam's capability](../README.md) says how to change them.

It keeps the model of every project directly under Pi on the global one from `pi.json`. Roam copies the global model into a project when it is made, and a project can't inherit it. A model picked in a project's Session defaults is replaced at the next global change or server start.

It starts compaction where Claude Code and Codex start theirs. The summary is written in the background while the run goes on; a run waits for it only at 400K on Claude, or 16K short of the window on ChatGPT models. Roam's catalog lists some ChatGPT models with a smaller window than Codex does, so when the server starts and daily after that, Bunker copies the windows from pod042's `~/.codex/models_cache.json`, the list Codex last fetched, into the provider's model overrides. A window changed by hand there is replaced.

Its `renew-sign-in` server command sends a request on each ChatGPT sign-in, in a private session it then removes, and fails with Roam's reason if no answer comes. Roam renews a sign-in only when a request uses it. Since Bunker sets model overrides on ChatGPT, that request must name its model's revision, which Roam gives only to a session's worker. The daily reconcile runs the command for [ChatGPT's sign-in](../README.md#chatgpts-sign-in).
